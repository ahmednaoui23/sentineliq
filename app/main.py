"""Point d'entrée : tous les composants sont construits une seule fois au démarrage (lifespan)."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.v1.router import api_router
from app.bootstrap import build_runtime
from app.core.config import get_settings
from app.core.logging_config import configure_logging
from app.observability import flush


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    runtime = build_runtime(get_settings())
    app.state.runtime = runtime
    app.state.model = runtime.model
    yield
    flush()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.model_version,
        description="Classification de défauts de roulements + diagnostic multi-agents (RAG, LangGraph, Groq, Langfuse).",
        lifespan=lifespan,
    )
    app.include_router(api_router, prefix=settings.api_v1_prefix)
    return app


app = create_app()
