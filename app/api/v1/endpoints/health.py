from fastapi import APIRouter, Depends

from app.api.deps import get_runtime
from app.bootstrap import Runtime
from app.observability import tracing_enabled
from app.schemas.classification import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health(runtime: Runtime = Depends(get_runtime)) -> HealthResponse:
    """Vérifie que le modèle, la base de connaissances, le LLM et le tracing sont prêts."""
    loaded = runtime.model.is_loaded()
    return HealthResponse(
        status="ok" if loaded else "degraded",
        model_loaded=loaded,
        model_version=runtime.settings.model_version,
        llm_provider=runtime.llm.provider,
        knowledge_chunks=len(runtime.kb),
        tracing_enabled=tracing_enabled(),
    )
