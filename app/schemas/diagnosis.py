"""Contrat de bout en bout (section 4 du cahier des charges) : le rapport de diagnostic."""

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.classification import ClassifyRequest, ClassifyResponse


class DiagnoseRequest(ClassifyRequest):
    equipment_id: Optional[str] = Field(
        default=None, description="Identifiant de l'équipement (permet de suivre la tendance)"
    )


class DiagnosisAgentOutput(BaseModel):
    diagnosis: str
    recommended_action: str
    sources_cited: list[str]
    confidence_passed_through: float
    attempts: int


class VerificationAgentOutput(BaseModel):
    verification_passed: bool
    confidence_mismatch: bool
    citation_check: Literal["passed", "failed"]
    grounding_check: Literal["passed", "failed", "skipped"]
    ambiguity_check: Literal["passed", "failed"]
    consistency_check: Literal["passed", "failed"] = "passed"
    issues: list[str]


class EscalationAgentOutput(BaseModel):
    urgency_level: Literal["low", "medium", "high"]
    escalate_to_human: bool
    rationale: list[str]


class RetrievedSource(BaseModel):
    id: str
    heading: str
    score: float


class DiagnosisReport(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    trace_id: str
    classifier_output: ClassifyResponse
    diagnosis_agent: DiagnosisAgentOutput
    verification_agent: VerificationAgentOutput
    escalation_agent: EscalationAgentOutput
    retrieved_sources: list[RetrievedSource]
    llm_provider: str
    latency_s: float
    observability_url: Optional[str] = None


class PassageOut(BaseModel):
    id: str
    doc: str
    heading: str
    score: float
    text: str