"""Tests for Praja AI RAG pipeline, duplicate prevention, citations, and FastAPI endpoints."""

from pathlib import Path
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.rag.embeddings import EmbeddingService
from app.rag.generator import INSUFFICIENT_INFO_ANSWER, LegalAnswerGenerator
from app.rag.vector_store import LegalVectorStore, make_document_id

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
CLEANED_JSONL = PROJECT_ROOT / "chunks" / "kerala_police_act_chunks_cleaned.jsonl"


@pytest.fixture(scope="module")
def embedding_service() -> EmbeddingService:
    return EmbeddingService("sentence-transformers/all-MiniLM-L6-v2")


@pytest.fixture()
def temp_vector_store(tmp_path: Path, embedding_service: EmbeddingService) -> LegalVectorStore:
    return LegalVectorStore(
        persist_dir=tmp_path / "chroma_test",
        collection_name="test_legal_sections",
        embedding_service=embedding_service,
    )


def test_embedding_generation(embedding_service: EmbeddingService) -> None:
    vec = embedding_service.embed_query("What are the general duties of police?")
    assert isinstance(vec, list)
    assert len(vec) == 384
    assert all(isinstance(x, float) for x in vec)


def test_jsonl_ingestion_and_duplicate_prevention(temp_vector_store: LegalVectorStore) -> None:
    assert CLEANED_JSONL.exists(), f"Missing dataset: {CLEANED_JSONL}"

    first_stats = temp_vector_store.ingest_jsonl(CLEANED_JSONL)
    assert first_stats["total_records"] == 131
    assert first_stats["inserted"] == 131
    assert first_stats["collection_total"] == 131

    # Re-running ingestion must skip all 131 records and prevent duplicates
    second_stats = temp_vector_store.ingest_jsonl(CLEANED_JSONL)
    assert second_stats["inserted"] == 0
    assert second_stats["skipped"] == 131
    assert second_stats["collection_total"] == 131


def test_relevant_retrieval_general_duties_section_3(temp_vector_store: LegalVectorStore) -> None:
    temp_vector_store.ingest_jsonl(CLEANED_JSONL)

    results = temp_vector_store.search(
        query="What are the general duties of the Kerala Police?",
        top_k=5,
        similarity_threshold=0.35,
    )
    assert len(results) > 0

    section_numbers = [r["metadata"].get("section_number") for r in results]
    assert 3 in section_numbers, f"Expected Section 3 in results, got {section_numbers}"

    sec3 = next(r for r in results if r["metadata"].get("section_number") == 3)
    meta = sec3["metadata"]
    assert meta["act_name"] == "Kerala Police Act, 2011"
    assert meta["translation_status"] == "unofficial_working_transcription"
    assert meta["verification_status"] == "requires_legal_verification"
    assert "pdf_start_page" in meta
    assert "source_file" in meta


def test_irrelevant_question_returns_no_results_above_threshold(
    temp_vector_store: LegalVectorStore,
) -> None:
    temp_vector_store.ingest_jsonl(CLEANED_JSONL)

    results = temp_vector_store.search(
        query="How do I bake a chocolate sourdough cake in an air fryer?",
        top_k=5,
        similarity_threshold=0.45,
    )
    assert results == []


def test_missing_knowledge_handling_in_generator() -> None:
    generator = LegalAnswerGenerator(api_key="", model_name="gemini-2.5-flash")
    response = generator.generate(
        question="How do I bake a chocolate cake?",
        retrieved=[],
        threshold_used=0.45,
    )
    assert response.answer == INSUFFICIENT_INFO_ANSWER
    assert response.sources == []
    assert response.retrieval_info.sufficient_evidence is False


def test_citation_metadata_and_verification_warnings(
    temp_vector_store: LegalVectorStore,
) -> None:
    temp_vector_store.ingest_jsonl(CLEANED_JSONL)
    results = temp_vector_store.search(
        query="What are the general duties of the Kerala Police?",
        top_k=3,
        similarity_threshold=0.35,
    )

    generator = LegalAnswerGenerator(api_key="fake-key-for-mock", model_name="gemini-2.5-flash")
    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = MagicMock(
        text="Under Section 3 of the Kerala Police Act, 2011, the police must uphold peace, order, and human rights."
    )
    generator._client = mock_client

    response = generator.generate(
        question="What are the general duties of the Kerala Police?",
        retrieved=results,
        threshold_used=0.35,
    )

    assert response.retrieval_info.sufficient_evidence is True
    assert len(response.sources) > 0
    assert any("Unofficial working transcription" in w for w in response.verification_warnings)
    assert any("Requires legal verification" in w for w in response.verification_warnings)
    assert any("Section 3" in ref or "3." in ref for ref in response.section_references)


def test_make_document_id_is_deterministic() -> None:
    chunk = {"act_name": "Kerala Police Act, 2011", "section_number": 3, "text": "Duties"}
    assert make_document_id(chunk) == "kerala_police_act_2011__sec_3"


def test_api_health_and_validation() -> None:
    client = TestClient(app)

    health = client.get("/health")
    assert health.status_code == 200
    body = health.json()
    assert body["status"] == "ok"
    assert "gemini_api_key" not in str(body).lower()

    # Too short question should fail Pydantic validation (422)
    bad_chat = client.post("/api/chat", json={"question": "hi"})
    assert bad_chat.status_code == 422

    # Feedback endpoint should accept anonymous feedback
    fb = client.post("/api/feedback", json={"helpful": True, "section_references": ["Section 3"]})
    assert fb.status_code == 200
    assert fb.json()["status"] == "received"

    # Sources endpoint should respond cleanly
    sources = client.get("/api/sources")
    assert sources.status_code == 200
    assert "acts" in sources.json()
