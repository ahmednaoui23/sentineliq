"""Assemble tous les composants (utilisé par l'API et par les scripts)."""

from dataclasses import dataclass

from app.agents.graph import Pipeline
from app.agents.llm import LLM, build_llm
from app.core.config import Settings, get_settings
from app.ml.siamese_model import SiameseClassifier
from app.rag.knowledge_base import KnowledgeBase
from app.services.classifier_service import ClassifierService
from app.services.diagnosis_service import DiagnosisService
from app.services.history_store import HistoryStore


@dataclass
class Runtime:
    settings: Settings
    model: SiameseClassifier
    kb: KnowledgeBase
    llm: LLM
    pipeline: Pipeline
    history: HistoryStore
    classifier_service: ClassifierService
    diagnosis_service: DiagnosisService


def build_runtime(settings: Settings | None = None) -> Runtime:
    settings = settings or get_settings()
    model = SiameseClassifier(settings.model_weights_path, settings.reference_embeddings_path)
    model.load()
    kb = KnowledgeBase(settings.knowledge_base_dir)
    llm = build_llm(settings)
    pipeline = Pipeline(kb, llm, settings)
    history = HistoryStore()
    classifier_service = ClassifierService(model=model, settings=settings)
    diagnosis_service = DiagnosisService(classifier_service, pipeline, history)
    return Runtime(settings, model, kb, llm, pipeline, history, classifier_service, diagnosis_service)
