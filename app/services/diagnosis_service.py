"""Orchestration : classifieur -> RAG -> agents -> rapport structuré."""

from app.agents.graph import Pipeline
from app.observability import flush
from app.schemas.classification import ClassifyResponse
from app.schemas.diagnosis import (
    DiagnoseRequest,
    DiagnosisAgentOutput,
    DiagnosisReport,
    EscalationAgentOutput,
    RetrievedSource,
    VerificationAgentOutput,
)
from app.services.classifier_service import ClassifierService
from app.services.history_store import HistoryStore


class DiagnosisService:
    def __init__(self, classifier: ClassifierService, pipeline: Pipeline, history: HistoryStore):
        self._classifier = classifier
        self._pipeline = pipeline
        self._history = history

    def build_report(self, classification: ClassifyResponse, state: dict) -> DiagnosisReport:
        return DiagnosisReport(
            trace_id=classification.trace_id,
            classifier_output=classification,
            diagnosis_agent=DiagnosisAgentOutput(**state["diagnosis"], attempts=state["attempts"]),
            verification_agent=VerificationAgentOutput(**state["verification"]),
            escalation_agent=EscalationAgentOutput(**state["escalation"]),
            retrieved_sources=[
                RetrievedSource(id=p["id"], heading=p["heading"], score=p["score"]) for p in state["passages"]
            ],
            llm_provider=self._pipeline.llm.provider,
            latency_s=state["latency_s"],
            observability_url=state.get("observability_url"),
        )

    def diagnose(self, request: DiagnoseRequest) -> DiagnosisReport:
        classification = self._classifier.classify(request)
        history = self._history.get(request.equipment_id)
        state = self._pipeline.run(
            classifier_output=classification.model_dump(mode="json"),
            history=history,
            trace_id=classification.trace_id,
            equipment_id=request.equipment_id,
        )
        self._history.add(request.equipment_id, classification.predicted_class.value, classification.ambiguous)
        flush()
        return self.build_report(classification, state)
