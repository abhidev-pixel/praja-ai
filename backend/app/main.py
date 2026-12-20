"""FastAPI application for Praja AI — Indian Citizen Legal Assistance Platform."""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import Settings, get_settings
from app.models import (
    ChatRequest,
    ChatResponse,
    FeedbackRequest,
    FeedbackResponse,
    HealthResponse,
    SourcesListResponse,
)
from app.rag.generator import LegalAnswerGenerator, get_answer_generator
from app.rag.vector_store import LegalVectorStore, get_vector_store
from app.security import (
    InMemoryRateLimiter,
    RequestSizeLimitMiddleware,
    get_client_ip,
    sanitize_text,
)

settings = get_settings()

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("praja_ai")

rate_limiter = InMemoryRateLimiter(
    max_requests=settings.rate_limit_requests,
    window_seconds=settings.rate_limit_window_seconds,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize vector store and auto-ingest default dataset if empty."""
    store = get_vector_store()
    if store.count == 0:
        backend_dir = Path(__file__).resolve().parent.parent
        precomputed = backend_dir / "data" / "kerala_police_act_embeddings.json"
        if settings.embedding_model.startswith("gemini-embedding") and precomputed.exists():
            stats = store.ingest_precomputed(precomputed)
            logger.info(
                "Loaded %d precomputed sections from %s",
                stats["inserted"],
                precomputed.name,
            )
        else:
            candidates = [
                backend_dir.parent / "chunks" / "kerala_police_act_chunks_cleaned.jsonl",
                backend_dir / "data" / "kerala_police_act_chunks_cleaned.jsonl",
            ]
            for jsonl_path in candidates:
                if jsonl_path.exists():
                    stats = store.ingest_jsonl(jsonl_path)
                    logger.info(
                        "Auto-ingested %d sections from %s",
                        stats["inserted"],
                        jsonl_path.name,
                    )
                    break
    logger.info("Vector store initialized. Indexed sections: %d", store.count)
    yield


app = FastAPI(
    title="Praja AI API",
    description="Educational Indian Citizen Legal Information & Awareness Assistant",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs" if settings.app_env == "development" else None,
    redoc_url=None,
)

app.add_middleware(
    RequestSizeLimitMiddleware,
    max_bytes=settings.max_request_bytes,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Accept"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Prevent internal stack traces from leaking to clients."""
    logger.error("Unhandled error on %s %s: %s", request.method, request.url.path, type(exc).__name__)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected error occurred. Please try again later."},
    )


@app.get("/health", response_model=HealthResponse, tags=["System"])
async def health_check(
    cfg: Settings = Depends(get_settings),
    store: LegalVectorStore = Depends(get_vector_store),
    generator: LegalAnswerGenerator = Depends(get_answer_generator),
) -> HealthResponse:
    """Return service health and readiness without exposing secrets or paths."""
    return HealthResponse(
        status="ok",
        environment=cfg.app_env,
        vector_store_ready=store.count > 0,
        indexed_sections=store.count,
        gemini_configured=generator.is_configured,
    )


@app.post("/api/chat", response_model=ChatResponse, tags=["Legal Assistant"])
async def chat(
    payload: ChatRequest,
    request: Request,
    cfg: Settings = Depends(get_settings),
    store: LegalVectorStore = Depends(get_vector_store),
    generator: LegalAnswerGenerator = Depends(get_answer_generator),
) -> ChatResponse:
    """Answer a citizen's legal question using RAG over indexed legal sections."""
    rate_limiter.check(get_client_ip(request))

    sanitized_question = sanitize_text(
        payload.question, max_length=cfg.max_question_length
    )
    if len(sanitized_question) < 3:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please enter a valid legal question.",
        )

    top_k = payload.top_k or cfg.top_k_results
    retrieved = store.search(
        query=sanitized_question,
        top_k=top_k,
        similarity_threshold=cfg.similarity_threshold,
    )

    # Privacy-conscious logging: log only count and lengths, never the user's question text.
    logger.info(
        "Chat request processed: question_chars=%d retrieved=%d",
        len(sanitized_question),
        len(retrieved),
    )

    try:
        return generator.generate(
            question=sanitized_question,
            retrieved=retrieved,
            threshold_used=cfg.similarity_threshold,
        )
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        logger.error("Answer generation failed: %s", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to generate a response right now. Please try again shortly.",
        ) from exc


@app.post("/api/feedback", response_model=FeedbackResponse, tags=["Feedback"])
async def submit_feedback(
    payload: FeedbackRequest,
    request: Request,
) -> FeedbackResponse:
    """Accept anonymous helpfulness feedback without storing personal identifiers."""
    rate_limiter.check(get_client_ip(request))
    logger.info(
        "Anonymous feedback received: helpful=%s refs_count=%d",
        payload.helpful,
        len(payload.section_references),
    )
    return FeedbackResponse(
        status="received",
        message="Thank you for your feedback. It helps improve Praja AI.",
    )


@app.get("/api/sources", response_model=SourcesListResponse, tags=["Sources"])
async def list_sources(
    store: LegalVectorStore = Depends(get_vector_store),
) -> SourcesListResponse:
    """List all indexed legal Acts and their verification statuses."""
    summary = store.list_sources_summary()
    return SourcesListResponse(**summary)
