"""Persistent ChromaDB vector store and section-based retrieval."""

import hashlib
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import chromadb
from chromadb.api.models.Collection import Collection
from chromadb.config import Settings as ChromaSettings

from app.config import get_settings
from app.rag.embeddings import EmbeddingService, get_embedding_service


def slugify_act_name(act_name: str) -> str:
    """Convert an Act name into a stable lowercase identifier."""
    slug = re.sub(r"[^a-z0-9]+", "_", act_name.lower()).strip("_")
    return slug or "unknown_act"


def make_document_id(chunk: Dict[str, Any]) -> str:
    """Create a deterministic document ID to prevent duplicate ingestion."""
    act_slug = slugify_act_name(str(chunk.get("act_name", "unknown_act")))
    section_num = chunk.get("section_number")
    if section_num is not None:
        return f"{act_slug}__sec_{section_num}"
    title = str(chunk.get("section_title", ""))
    text = str(chunk.get("text", ""))
    digest = hashlib.sha256(f"{title}::{text}".encode("utf-8")).hexdigest()[:12]
    return f"{act_slug}__chunk_{digest}"


def sanitize_metadata(chunk: Dict[str, Any]) -> Dict[str, Any]:
    """Prepare chunk metadata for ChromaDB (only str, int, float, bool allowed)."""
    allowed_keys = (
        "act_name",
        "act_number",
        "section_number",
        "section_title",
        "chapter",
        "gazette_start_page",
        "pdf_start_page",
        "pdf_end_page",
        "source_file",
        "translation_status",
        "verification_status",
    )
    meta: Dict[str, Any] = {}
    for key in allowed_keys:
        val = chunk.get(key)
        if val is not None:
            meta[key] = val
    return meta


class LegalVectorStore:
    """Manages persistent ChromaDB storage and deduplicated section retrieval."""

    def __init__(
        self,
        persist_dir: Path,
        collection_name: str,
        embedding_service: EmbeddingService,
    ) -> None:
        self.persist_dir = Path(persist_dir)
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self.collection_name = collection_name
        self.embedding_service = embedding_service
        self._client = chromadb.PersistentClient(
            path=str(self.persist_dir),
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self._collection: Collection = self._client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    @property
    def count(self) -> int:
        return self._collection.count()

    def ingest_jsonl(
        self,
        jsonl_path: Path,
        overwrite: bool = False,
        batch_size: int = 32,
    ) -> Dict[str, int]:
        """Ingest a cleaned JSONL dataset into ChromaDB without duplicates."""
        if not jsonl_path.exists():
            raise FileNotFoundError(f"JSONL file not found: {jsonl_path}")

        records: List[Dict[str, Any]] = []
        with jsonl_path.open("r", encoding="utf-8") as f:
            for line in f:
                stripped = line.strip()
                if stripped:
                    records.append(json.loads(stripped))

        existing_ids = set(self._collection.get(include=[])["ids"])

        to_insert: List[Tuple[str, str, Dict[str, Any]]] = []
        seen_in_file = set()
        skipped = 0

        for chunk in records:
            text = str(chunk.get("text", "")).strip()
            if not text:
                skipped += 1
                continue

            doc_id = make_document_id(chunk)
            if doc_id in seen_in_file:
                skipped += 1
                continue
            seen_in_file.add(doc_id)

            if not overwrite and doc_id in existing_ids:
                skipped += 1
                continue

            meta = sanitize_metadata(chunk)
            to_insert.append((doc_id, text, meta))

        inserted = 0
        for i in range(0, len(to_insert), batch_size):
            batch = to_insert[i : i + batch_size]
            ids = [item[0] for item in batch]
            docs = [item[1] for item in batch]
            metas = [item[2] for item in batch]
            embeddings = self.embedding_service.embed_texts(docs)

            if overwrite:
                self._collection.upsert(
                    ids=ids,
                    documents=docs,
                    metadatas=metas,
                    embeddings=embeddings,
                )
            else:
                self._collection.add(
                    ids=ids,
                    documents=docs,
                    metadatas=metas,
                    embeddings=embeddings,
                )
            inserted += len(batch)

        return {
            "total_records": len(records),
            "inserted": inserted,
            "skipped": skipped,
            "collection_total": self.count,
        }

    def ingest_precomputed(self, json_path: Path, batch_size: int = 64) -> Dict[str, int]:
        """Load precomputed embeddings JSON into ChromaDB with zero embedding API calls."""
        if not json_path.exists():
            raise FileNotFoundError(f"Precomputed file not found: {json_path}")

        records: List[Dict[str, Any]] = json.loads(json_path.read_text(encoding="utf-8"))
        existing_ids = set(self._collection.get(include=[])["ids"])
        pending = [r for r in records if r["id"] not in existing_ids]

        for i in range(0, len(pending), batch_size):
            batch = pending[i : i + batch_size]
            self._collection.add(
                ids=[item["id"] for item in batch],
                documents=[item["document"] for item in batch],
                metadatas=[item["metadata"] for item in batch],
                embeddings=[item["embedding"] for item in batch],
            )

        return {
            "total_records": len(records),
            "inserted": len(pending),
            "skipped": len(records) - len(pending),
            "collection_total": self.count,
        }

    def search(
        self,
        query: str,
        top_k: int = 5,
        similarity_threshold: float = 0.35,
    ) -> List[Dict[str, Any]]:
        """Retrieve relevant, deduplicated legal sections above the similarity threshold."""
        if self.count == 0:
            return []

        query_embedding = self.embedding_service.embed_query(query)
        # Fetch extra candidates so deduplication still leaves up to top_k unique sections.
        n_results = min(max(top_k * 2, top_k), self.count)

        results = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            include=["documents", "metadatas", "distances"],
        )

        ids = results.get("ids", [[]])[0]
        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]

        retrieved: List[Dict[str, Any]] = []
        seen_sections = set()

        for doc_id, doc_text, meta, distance in zip(ids, docs, metas, distances):
            # Chroma cosine distance = 1 - cosine_similarity
            similarity = max(0.0, min(1.0, 1.0 - float(distance)))
            if similarity < similarity_threshold:
                continue

            section_key = (
                meta.get("act_name", ""),
                meta.get("section_number"),
                meta.get("section_title", ""),
            )
            if section_key in seen_sections:
                continue
            seen_sections.add(section_key)

            retrieved.append(
                {
                    "document_id": doc_id,
                    "text": doc_text,
                    "metadata": meta,
                    "similarity_score": round(similarity, 4),
                }
            )
            if len(retrieved) >= top_k:
                break

        return retrieved

    def list_sources_summary(self) -> Dict[str, Any]:
        """Summarize all ingested Acts and their verification statuses."""
        if self.count == 0:
            return {"total_sections": 0, "acts": []}

        all_data = self._collection.get(include=["metadatas"])
        metadatas = all_data.get("metadatas", []) or []

        acts_map: Dict[str, Dict[str, Any]] = {}
        for meta in metadatas:
            act_name = str(meta.get("act_name", "Unknown Act"))
            if act_name not in acts_map:
                acts_map[act_name] = {
                    "act_name": act_name,
                    "act_number": meta.get("act_number"),
                    "section_count": 0,
                    "translation_status": str(
                        meta.get("translation_status", "requires_verification")
                    ),
                    "verification_status": str(
                        meta.get("verification_status", "requires_legal_verification")
                    ),
                    "source_files": set(),
                }
            acts_map[act_name]["section_count"] += 1
            if meta.get("source_file"):
                acts_map[act_name]["source_files"].add(str(meta["source_file"]))

        acts_list = []
        for item in acts_map.values():
            item["source_files"] = sorted(item["source_files"])
            acts_list.append(item)

        return {
            "total_sections": len(metadatas),
            "acts": sorted(acts_list, key=lambda x: x["act_name"]),
        }


def get_vector_store() -> LegalVectorStore:
    """Create a LegalVectorStore from application settings."""
    settings = get_settings()
    return LegalVectorStore(
        persist_dir=settings.resolved_chroma_path,
        collection_name=settings.chroma_collection_name,
        embedding_service=get_embedding_service(),
    )
