from fastapi import APIRouter, Depends

from app.api.deps import get_classifier_service
from app.schemas.classification import ClassifyRequest, ClassifyResponse
from app.services.classifier_service import ClassifierService

router = APIRouter()


@router.post("/classify", response_model=ClassifyResponse)
def classify(
    request: ClassifyRequest,
    service: ClassifierService = Depends(get_classifier_service),
) -> ClassifyResponse:
    """
    Reçoit une image GASF et retourne l'évaluation riche du classifieur
    siamois : classe prédite, distances aux 4 classes, confiance,
    ambiguïté. Ne prend jamais de décision finale seule (cf. section 2
    du cahier des charges) — cette responsabilité revient aux AGENTS
    en Couche 4.
    """
    return service.classify(request)
