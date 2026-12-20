"""Utilitaires partagés : chargement du dataset CWRU (GASF 32x32) et mapping des labels."""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np

CLASSES = ["healthy", "inner_race_fault", "outer_race_fault", "ball_fault"]

# 10 labels granulaires du .npz (type + sévérité) -> 4 classes du système
LABEL_MAPPING = {
    "Normal": "healthy",
    "IR_007": "inner_race_fault", "IR_014": "inner_race_fault", "IR_021": "inner_race_fault",
    "OR_007": "outer_race_fault", "OR_014": "outer_race_fault", "OR_021": "outer_race_fault",
    "Ball_007": "ball_fault", "Ball_014": "ball_fault", "Ball_021": "ball_fault",
}


def default_data_path() -> str:
    return os.getenv("SENTINELIQ_DATASET_PATH", "data/CWRU_48k_load_1_CNN_data.npz")


def load_dataset(path: str | Path | None = None) -> tuple[np.ndarray, np.ndarray]:
    path = Path(path or default_data_path())
    if not path.exists():
        raise SystemExit(
            f"Dataset introuvable : {path}\n"
            "Copie CWRU_48k_load_1_CNN_data.npz dans le dossier data/ (ou passe --data)."
        )
    raw = np.load(path, allow_pickle=True)
    images = raw["data"].astype(np.float32)
    labels = np.array([LABEL_MAPPING[str(x)] for x in raw["labels"]])
    return images, labels
