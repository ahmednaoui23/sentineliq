"""
Wrapper autour du réseau Siamois (Couche 1) — implémentation réelle,
architecture reconstruite depuis les clés du state_dict (siamese_v1.pt),
validée avec strict=True.
"""

from __future__ import annotations

import logging
import pickle

import numpy as np
import torch
import torch.nn as nn

logger = logging.getLogger(__name__)

DEFECT_CLASSES = ["healthy", "inner_race_fault", "outer_race_fault", "ball_fault"]


class SiameseEncoder(nn.Module):
    def __init__(self):
        super().__init__()
        self.encoder = nn.Sequential(
            nn.Conv2d(1, 16, kernel_size=3, padding=1),   # 0
            nn.BatchNorm2d(16),                             # 1
            nn.ReLU(inplace=True),                          # 2
            nn.MaxPool2d(2),                                # 3
            nn.Conv2d(16, 32, kernel_size=3, padding=1),   # 4
            nn.BatchNorm2d(32),                             # 5
            nn.ReLU(inplace=True),                          # 6
            nn.MaxPool2d(2),                                # 7
            nn.Conv2d(32, 64, kernel_size=3, padding=1),   # 8
            nn.BatchNorm2d(64),                             # 9
            nn.ReLU(inplace=True),                          # 10
            nn.MaxPool2d(2),                                # 11
            nn.Flatten(),                                   # 12
            nn.Linear(1024, 256),                           # 13
            nn.ReLU(inplace=True),                          # 14
            nn.Dropout(0.3),                                # 15
            nn.Linear(256, 64),                             # 16
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.encoder(x)


class SiameseClassifier:
    def __init__(self, weights_path: str, reference_embeddings_path: str):
        self.weights_path = weights_path
        self.reference_embeddings_path = reference_embeddings_path
        self._model: SiameseEncoder | None = None
        self._reference_embeddings: dict[str, np.ndarray] | None = None

    def load(self) -> None:
        logger.info("Chargement du modèle depuis %s", self.weights_path)

        state_dict = torch.load(self.weights_path, map_location="cpu", weights_only=False)
        model = SiameseEncoder()
        model.load_state_dict(state_dict, strict=True)
        model.eval()
        self._model = model

        with open(self.reference_embeddings_path, "rb") as f:
            self._reference_embeddings = pickle.load(f)

        logger.info("Modèle chargé avec succès")

    def is_loaded(self) -> bool:
        return self._model is not None

    def predict(self, gasf_image: np.ndarray, ambiguity_threshold: float) -> dict:
        if not self.is_loaded():
            raise RuntimeError("Le modèle n'est pas chargé — appeler load() au démarrage")

        tensor = torch.from_numpy(gasf_image).float().unsqueeze(0).unsqueeze(0)
        with torch.no_grad():
            embedding = self._model(tensor).squeeze(0).numpy()

        distances = {
            cls: float(np.linalg.norm(embedding - ref))
            for cls, ref in self._reference_embeddings.items()
        }

        sorted_classes = sorted(distances.items(), key=lambda kv: kv[1])
        predicted_class, closest_distance = sorted_classes[0]
        second_class, second_distance = sorted_classes[1]

        margin = second_distance - closest_distance
        confidence = 1.0 / (1.0 + closest_distance)

        return {
            "predicted_class": predicted_class,
            "distances_to_classes": distances,
            "confidence": round(confidence, 4),
            "ambiguous": margin < ambiguity_threshold,
            "ambiguity_margin": round(margin, 4),
            "second_closest_class": second_class,
        }
