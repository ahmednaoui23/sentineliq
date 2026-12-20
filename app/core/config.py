"""
Configuration centralisée (variables d'environnement, jamais de valeur en dur).

Deux familles de variables :
- SENTINELIQ_* : lues par Settings (modèle, seuils, fournisseur LLM...).
- GROQ_API_KEY, LANGFUSE_* : lues directement par leurs SDK respectifs.
  load_dotenv() les injecte dans os.environ depuis le fichier .env.
"""

import os
from functools import lru_cache

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

load_dotenv()


class Settings(BaseSettings):
    app_name: str = "SentinelIQ API"
    api_v1_prefix: str = "/api/v1"

    # Couche 1/2 : classifieur
    model_version: str = "siamese_v1"
    model_weights_path: str = "models_store/siamese_v1.pt"
    reference_embeddings_path: str = "models_store/reference_embeddings.pkl"
    ambiguity_threshold: float = 0.5

    # Couche 3 : base de connaissances
    knowledge_base_dir: str = "knowledge-base"

    # Couche 4 : agents
    llm_provider: str = "auto"  # auto | groq | mock
    groq_model: str = "openai/gpt-oss-120b"
    groq_verifier_model: str = "openai/gpt-oss-20b"
    max_verification_attempts: int = 2
    history_window: int = 5

    log_level: str = "INFO"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="SENTINELIQ_",
        protected_namespaces=(),
        extra="ignore",
    )

    @property
    def groq_api_key(self) -> str | None:
        return os.getenv("GROQ_API_KEY") or None

    @property
    def resolved_llm_provider(self) -> str:
        if self.llm_provider != "auto":
            return self.llm_provider
        return "groq" if self.groq_api_key else "mock"


@lru_cache
def get_settings() -> Settings:
    return Settings()