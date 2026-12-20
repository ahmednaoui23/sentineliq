"""
Contrat de données de la Couche 2.

Ces modèles Pydantic SONT le contrat figé et versionné mentionné dans le
cahier des charges (section 3.2, "Points d'attention"). Deux bénéfices
concrets :

1. Validation automatique : une image mal formée est rejetée par FastAPI
   avant même d'atteindre le modèle (HTTP 422), avec un message d'erreur
   clair pour l'appelant.
2. Documentation gratuite : Swagger UI (/docs) génère automatiquement
   la doc de ces schémas, exemples inclus.
"""

from datetime import datetime, timezone
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator


class DefectClass(str, Enum):
    healthy = "healthy"
    inner_race_fault = "inner_race_fault"
    outer_race_fault = "outer_race_fault"
    ball_fault = "ball_fault"


class ClassifyRequest(BaseModel):
    """Entrée de POST /classify."""

    signal_id: str = Field(..., description="Identifiant du signal pour la traçabilité")
    gasf_image: list[list[float]] = Field(
        ..., description="Image GASF 32x32, déjà normalisée (z-score), 1 canal"
    )

    @field_validator("gasf_image")
    @classmethod
    def validate_image_shape(cls, value: list[list[float]]) -> list[list[float]]:
        if len(value) != 32 or any(len(row) != 32 for row in value):
            raise ValueError("gasf_image doit être une matrice 32x32")
        return value


class DistancesToClasses(BaseModel):
    healthy: float
    inner_race_fault: float
    outer_race_fault: float
    ball_fault: float


class ClassifyResponse(BaseModel):
    """Sortie de POST /classify — contrat figé, versionné via model_version."""

    model_config = ConfigDict(protected_namespaces=())

    trace_id: str
    signal_id: str
    predicted_class: DefectClass
    distances_to_classes: DistancesToClasses
    confidence: float = Field(..., ge=0.0, le=1.0)
    ambiguous: bool
    ambiguity_margin: float
    second_closest_class: DefectClass
    model_version: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class HealthResponse(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    status: str
    model_loaded: bool
    model_version: str
    llm_provider: str | None = None
    knowledge_chunks: int | None = None
    tracing_enabled: bool | None = None
