"""Grounded answer generation using Google Gemini API with strict legal safeguards."""

from typing import Any, Dict, List, Optional

from google import genai
from google.genai import types

from app.config import get_settings
from app.models import (
    ChatResponse,
    RetrievalInfo,
    SourceReference,
)

STANDARD_DISCLAIMER = (
    "Praja AI is an educational legal information assistant, not a lawyer, police "
    "officer, or government authority. It does not provide legal advice or guarantee "
    "any legal outcome. For serious matters, consult a qualified advocate or Legal "
    "Services Authority (NALSA/KeLSA). In an emergency in India, call 112 (Emergency) "
    "or 100 (Police)."
)

INSUFFICIENT_INFO_ANSWER = (
    "I could not find sufficient relevant information in the currently indexed "
    "legal knowledge base to answer this question reliably.\n\n"
    "At present, Praja AI's indexed dataset covers the Kerala Police Act, 2011 "
    "(an unofficial working transcription). Your question may relate to other "
    "central or state laws not yet indexed, or may require a different phrasing.\n\n"
    "For specific legal guidance, please consult a qualified lawyer or your nearest "
    "Legal Services Authority. If you are facing an immediate emergency, please call "
    "112 or 100 right away."
)

SYSTEM_INSTRUCTION = """You are Praja AI, an educational Indian citizen legal information assistant.

STRICT RULES YOU MUST FOLLOW:
1. Ground every legal statement ONLY in the retrieved legal sections provided in the prompt.
2. Never invent or guess section numbers, penalties, timelines, or procedural requirements not present in the retrieved text.
3. Explicitly cite the Act name and Section number (e.g., "Kerala Police Act, 2011, Section 3") when supported by the retrieved text.
4. Explain legal terms in simple, everyday English.
5. Clearly separate:
   - **What the Retrieved Law Says** (facts/text from the provided sections)
   - **Simple Explanation** (plain-English meaning and practical context)
   - **Important Limitations & Verification** (mention if the source is an unofficial working transcription requiring legal verification, and that a 2011 Act text may not reflect later amendments)
6. Never claim a person will win a case, never give binding legal advice, and never pretend to be a lawyer, police officer, or government authority.
7. If a retrieved section references the Indian Penal Code (IPC) or Code of Criminal Procedure (CrPC), preserve the source's original wording and note that current applicability should be verified against newer enactments (such as BNS/BNSS) with a legal professional—do NOT silently replace IPC/CrPC with BNS/BNSS.
8. If the user describes an urgent threat, arrest in progress, violence, or emergency, advise them to contact Indian emergency services (112 / 100) immediately.
9. If the retrieved sections do not actually answer the question, state clearly that the knowledge base does not contain sufficient information.
"""


def build_verification_warnings(retrieved: List[Dict[str, Any]]) -> List[str]:
    """Generate transparent verification warnings from retrieved chunk metadata."""
    warnings: List[str] = []
    has_unofficial = any(
        item["metadata"].get("translation_status") == "unofficial_working_transcription"
        for item in retrieved
    )
    needs_verification = any(
        item["metadata"].get("verification_status") == "requires_legal_verification"
        for item in retrieved
    )
    has_2011_act = any(
        "2011" in str(item["metadata"].get("act_name", ""))
        for item in retrieved
    )
    has_legacy_codes = any(
        "indian penal code" in item["text"].lower()
        or "code of criminal procedure" in item["text"].lower()
        for item in retrieved
    )

    if has_unofficial:
        warnings.append(
            "Unofficial working transcription: Source text is not an authenticated official Gazette publication."
        )
    if needs_verification:
        warnings.append(
            "Requires legal verification: Always verify current wording and amendments with official sources or a qualified lawyer."
        )
    if has_2011_act:
        warnings.append(
            "Consolidation notice: The 2011 Act text in the knowledge base may not reflect subsequent amendments."
        )
    if has_legacy_codes:
        warnings.append(
            "Legacy statutory reference: Retrieved text references IPC/CrPC; verify current applicability with a legal professional."
        )

    return warnings


def format_sources(retrieved: List[Dict[str, Any]]) -> List[SourceReference]:
    """Convert raw vector store results into validated SourceReference models."""
    sources: List[SourceReference] = []
    for item in retrieved:
        meta = item["metadata"]
        text = item["text"]
        excerpt = text if len(text) <= 450 else text[:447].rstrip() + "..."
        sources.append(
            SourceReference(
                document_id=item["document_id"],
                act_name=str(meta.get("act_name", "Unknown Act")),
                act_number=meta.get("act_number"),
                section_number=meta.get("section_number"),
                section_title=str(meta.get("section_title", "Untitled Section")),
                chapter=meta.get("chapter"),
                gazette_start_page=meta.get("gazette_start_page"),
                pdf_start_page=meta.get("pdf_start_page"),
                pdf_end_page=meta.get("pdf_end_page"),
                source_file=meta.get("source_file"),
                translation_status=str(
                    meta.get("translation_status", "requires_verification")
                ),
                verification_status=str(
                    meta.get("verification_status", "requires_legal_verification")
                ),
                similarity_score=float(item["similarity_score"]),
                excerpt=excerpt,
            )
        )
    return sources


def build_grounded_prompt(question: str, retrieved: List[Dict[str, Any]]) -> str:
    """Construct a grounded prompt containing only retrieved sections and metadata."""
    context_blocks: List[str] = []
    for idx, item in enumerate(retrieved, start=1):
        meta = item["metadata"]
        block = (
            f"[Source {idx}]\n"
            f"Act: {meta.get('act_name', 'Unknown')} ({meta.get('act_number', 'N/A')})\n"
            f"Section: {meta.get('section_title', 'N/A')}\n"
            f"Chapter: {meta.get('chapter', 'N/A')} | "
            f"PDF Page: {meta.get('pdf_start_page', 'N/A')} | "
            f"Gazette Page: {meta.get('gazette_start_page', 'N/A')}\n"
            f"Translation Status: {meta.get('translation_status', 'unknown')}\n"
            f"Verification Status: {meta.get('verification_status', 'unknown')}\n"
            f"Text:\n{item['text']}\n"
        )
        context_blocks.append(block)

    joined_context = "\n---\n".join(context_blocks)
    return (
        f"User Question: {question}\n\n"
        f"Retrieved Legal Sources:\n{joined_context}\n\n"
        "Using ONLY the retrieved legal sources above, answer the user's question "
        "in clear, simple English following all system instructions."
    )


class LegalAnswerGenerator:
    """Generates grounded answers from retrieved legal sections using Gemini."""

    def __init__(self, api_key: str, model_name: str) -> None:
        self.api_key = api_key.strip()
        self.model_name = model_name
        self._client: Optional[genai.Client] = None

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key and self.api_key != "your_gemini_api_key_here")

    @property
    def client(self) -> genai.Client:
        if self._client is None:
            self._client = genai.Client(api_key=self.api_key)
        return self._client

    def generate(
        self,
        question: str,
        retrieved: List[Dict[str, Any]],
        threshold_used: float,
    ) -> ChatResponse:
        """Generate a structured ChatResponse from retrieved chunks."""
        if not retrieved:
            return ChatResponse(
                answer=INSUFFICIENT_INFO_ANSWER,
                sources=[],
                section_references=[],
                verification_warnings=[],
                disclaimer=STANDARD_DISCLAIMER,
                retrieval_info=RetrievalInfo(
                    retrieved_count=0,
                    threshold_used=threshold_used,
                    sufficient_evidence=False,
                    model_used=None,
                ),
            )

        sources = format_sources(retrieved)
        section_refs = [
            f"{s.act_name} — {s.section_title}" for s in sources
        ]
        warnings = build_verification_warnings(retrieved)

        if not self.is_configured:
            raise RuntimeError(
                "Gemini API key is not configured on the server. "
                "Please set GEMINI_API_KEY in the backend environment."
            )

        prompt = build_grounded_prompt(question, retrieved)
        response = self.client.models.generate_content(
            model=self.model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                temperature=0.2,
                max_output_tokens=1024,
            ),
        )

        answer_text = (response.text or "").strip()
        if not answer_text:
            answer_text = INSUFFICIENT_INFO_ANSWER

        return ChatResponse(
            answer=answer_text,
            sources=sources,
            section_references=section_refs,
            verification_warnings=warnings,
            disclaimer=STANDARD_DISCLAIMER,
            retrieval_info=RetrievalInfo(
                retrieved_count=len(sources),
                threshold_used=threshold_used,
                sufficient_evidence=True,
                model_used=self.model_name,
            ),
        )


def get_answer_generator() -> LegalAnswerGenerator:
    """Create a LegalAnswerGenerator from application settings."""
    settings = get_settings()
    return LegalAnswerGenerator(
        api_key=settings.gemini_api_key,
        model_name=settings.gemini_model,
    )
