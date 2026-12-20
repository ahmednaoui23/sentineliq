"""
Logging structuré (JSON) plutôt que des print().

Pourquoi c'est important pour ce projet en particulier : le cahier des
charges définit un trace_id qui doit traverser tout le pipeline
(Couche 2 -> 3 -> 4 -> 5). Des logs JSON structurés avec ce trace_id
permettent de reconstituer, a posteriori, le chemin complet d'une
requête à travers les couches — exactement ce que demande la section 4
du document (Contrat de données).
"""

import logging
from pythonjsonlogger import jsonlogger

from app.core.config import get_settings


def configure_logging() -> None:
    settings = get_settings()

    handler = logging.StreamHandler()
    formatter = jsonlogger.JsonFormatter(
        fmt="%(asctime)s %(levelname)s %(name)s %(message)s %(trace_id)s"
    )
    handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.handlers = [handler]
    root_logger.setLevel(settings.log_level)
