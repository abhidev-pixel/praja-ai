"""Pydantic request and response models for Praja AI API."""

from typing import List, Optional
from pydantic import BaseModel, Field, field_validator


class ChatRequest(BaseModel):
    """User legal question payload."""

    question: str = Field(
        ...,
        min_length=3,
        max_length=1000,
        description="Citizen's legal question in plain English.",
    )
    top_k: Optional[int] = Field(
        default=None,
        ge=1,
        le=10,
        description="Optional override for number of legal sections to retrieve.",
    )

    @field_validator("question")
    @classmethod
    def clean_question(cls, value: str) -> str:
        cleaned = " ".join(value.strip().split())
        if len(cleaned) < 3:
            raise ValueError("Question must contain at least 3 non-whitespace characters.")
        return cleaned


class SourceReference(BaseModel):
    """Traceable legal source metadata returned with every grounded answer."""

    document_id: str
    act_name: str
    act_number: Optional[str] = None
    section_number: Optional[int] = None
    section_title: str
    chapter: Optional[str] = None
    gazette_start_page: Optional[int] = None
    pdf_start_page: Optional[int] = None
    pdf_end_page: Optional[int] = None
    source_file: Optional[str] = None
    translation_status: str = "requires_verification"
    verification_status: str = "requires_legal_verification"
    similarity_score: float = Field(..., ge=0.0, le=1.0)
    excerpt: str


class RetrievalInfo(BaseModel):
    """Non-sensitive diagnostics about retrieval."""

    retrieved_count: int
    threshold_used: float
    sufficient_evidence: bool
    model_used: Optional[str] = None


class ChatResponse(BaseModel):
    """Structured legal information response."""

    answer: str
    sources: List[SourceReference] = Field(default_factory=list)
    section_references: List[str] = Field(default_factory=list)
    verification_warnings: List[str] = Field(default_factory=list)
    disclaimer: str
    retrieval_info: RetrievalInfo


class FeedbackRequest(BaseModel):
    """Anonymous feedback payload (no personal data collected)."""

    helpful: bool
    section_references: List[str] = Field(default_factory=list, max_length=10)
    comment: Optional[str] = Field(default=None, max_length=500)


class FeedbackResponse(BaseModel):
    """Confirmation of feedback submission."""

    status: str = "received"
    message: str


class ActSourceSummary(BaseModel):
    """Summary of an ingested Act in the knowledge base."""

    act_name: str
    act_number: Optional[str] = None
    section_count: int
    translation_status: str
    verification_status: str
    source_files: List[str] = Field(default_factory=list)


class SourcesListResponse(BaseModel):
    """Available legal sources in the knowledge base."""

    total_sections: int
    acts: List[ActSourceSummary] = Field(default_factory=list)


class HealthResponse(BaseModel):
    """Health check response."""

    status: str
    environment: str
    vector_store_ready: bool
    indexed_sections: int
    gemini_configured: bool
