from fastapi import Request

from app.bootstrap import Runtime
from app.core.config import Settings, get_settings
from app.ml.siamese_model import SiameseClassifier
from app.services.classifier_service import ClassifierService


def get_runtime(request: Request) -> Runtime:
    return request.app.state.runtime


def get_model(request: Request) -> SiameseClassifier:
    return request.app.state.model


def get_classifier_service(request: Request) -> ClassifierService:
    settings: Settings = get_settings()
    return ClassifierService(model=get_model(request), settings=settings)
