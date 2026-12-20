"""
Couche service : orchestration métier, indépendante du HTTP.

Pourquoi cette couche existe même si elle a l'air "fine" pour un seul
endpoint : elle rend la logique testable et réutilisable sans passer par
une requête HTTP (utile pour l'EVAL HARNESS de la Couche 5, qui pourra
appeler ce même service directement sur un batch de cas de test).
"""

import logging
import uuid

import numpy as np

from app.core.config import Settings
from app.ml.siamese_model import SiameseClassifier
from app.schemas.classification import ClassifyRequest, ClassifyResponse

logger = logging.getLogger(__name__)


class ClassifierService:
    def __init__(self, model: SiameseClassifier, settings: Settings):
        self._model = model
        self._settings = settings

    def classify(self, request: ClassifyRequest) -> ClassifyResponse:
        trace_id = f"sentineliq_{uuid.uuid4().hex[:12]}"

        logger.info(
            "Classification demandée",
            extra={"trace_id": trace_id, "signal_id": request.signal_id},
        )

        image_array = np.array(request.gasf_image, dtype=np.float32)

        result = self._model.predict(
            gasf_image=image_array,
            ambiguity_threshold=self._settings.ambiguity_threshold,
        )

        response = ClassifyResponse(
            trace_id=trace_id,
            signal_id=request.signal_id,
            model_version=self._settings.model_version,
            **result,
        )

        logger.info(
            "Classification terminée",
            extra={
                "trace_id": trace_id,
                "predicted_class": response.predicted_class,
                "ambiguous": response.ambiguous,
            },
        )

        return response
