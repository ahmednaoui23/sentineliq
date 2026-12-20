"""
Expérience few-shot : combien d'exemples de support faut-il par classe ?

Pour chaque k (exemples de support par classe), on tire R supports au hasard,
puis on classe tous les autres échantillons avec :
  - prototype : distance au centroïde des k embeddings de support (méthode du système)
  - 1-NN / 3-NN : plus proches voisins parmi les 4k embeddings de support

Lancer :  python -m scripts.fewshot_experiment --data data/CWRU_48k_load_1_CNN_data.npz

Limite à citer honnêtement : l'encodeur a été entraîné sur ces 4 classes (et sur
une partie de ces images). Ce n'est donc pas du few-shot de classes inconnues :
on mesure la robustesse du *calibrage des références* quand on n'a que k exemples.
"""

from __future__ import annotations

import argparse
import json
import pickle
from pathlib import Path

import numpy as np
import torch
from sklearn.metrics import fbeta_score

from app.core.config import get_settings
from app.ml.siamese_model import SiameseClassifier
from eval.common import CLASSES, load_dataset


def embed(encoder, images: np.ndarray) -> np.ndarray:
    out = []
    with torch.no_grad():
        for i in range(0, len(images), 512):
            batch = torch.from_numpy(images[i : i + 512]).unsqueeze(1)
            out.append(encoder(batch).numpy())
    return np.concatenate(out)


def metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    or_idx = CLASSES.index("outer_race_fault")
    mask = y_true == or_idx
    return {
        "accuracy": float((y_true == y_pred).mean()),
        "f2_macro": float(fbeta_score(y_true, y_pred, beta=2, average="macro", zero_division=0)),
        "recall_outer_race": float((y_pred[mask] == or_idx).mean()),
    }


def knn_predict(q: np.ndarray, support: np.ndarray, support_y: np.ndarray, k: int) -> np.ndarray:
    d = np.linalg.norm(q[:, None, :] - support[None, :, :], axis=2)
    nn = np.argsort(d, axis=1)[:, :k]
    votes = support_y[nn]
    preds = np.empty(len(q), dtype=int)
    for i, row in enumerate(votes):
        counts = np.bincount(row, minlength=len(CLASSES))
        best = np.flatnonzero(counts == counts.max())
        preds[i] = row[0] if len(best) > 1 and row[0] in best else best[0]  # égalité -> voisin le plus proche
    return preds


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=None)
    ap.add_argument("--ks", default="1,2,3,5,10,20,50")
    ap.add_argument("--repeats", type=int, default=30)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default="eval/results")
    args = ap.parse_args()

    settings = get_settings()
    images, labels = load_dataset(args.data)
    y = np.array([CLASSES.index(c) for c in labels])

    clf = SiameseClassifier(settings.model_weights_path, settings.reference_embeddings_path)
    clf.load()
    emb = embed(clf._model, images)

    rows = []
    ref = np.stack([clf._reference_embeddings[c] for c in CLASSES])
    pred_ref = np.argmin(np.linalg.norm(emb[:, None] - ref[None], axis=2), axis=1)
    baseline = metrics(y, pred_ref)

    rng = np.random.default_rng(args.seed)
    for k in [int(x) for x in args.ks.split(",")]:
        acc = {"prototype": [], "1nn": [], "3nn": []}
        for _ in range(args.repeats):
            sup = np.concatenate([rng.choice(np.flatnonzero(y == c), k, replace=False) for c in range(len(CLASSES))])
            query = np.setdiff1d(np.arange(len(y)), sup)
            protos = np.stack([emb[sup][y[sup] == c].mean(axis=0) for c in range(len(CLASSES))])
            p_proto = np.argmin(np.linalg.norm(emb[query][:, None] - protos[None], axis=2), axis=1)
            acc["prototype"].append(metrics(y[query], p_proto))
            acc["1nn"].append(metrics(y[query], knn_predict(emb[query], emb[sup], y[sup], 1)))
            acc["3nn"].append(metrics(y[query], knn_predict(emb[query], emb[sup], y[sup], 3)))
        for method, runs in acc.items():
            rows.append(
                {
                    "k": k,
                    "method": method,
                    **{f"{m}_mean": float(np.mean([r[m] for r in runs])) for m in runs[0]},
                    **{f"{m}_std": float(np.std([r[m] for r in runs])) for m in runs[0]},
                }
            )
        print(f"k={k} terminé")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "fewshot.json").write_text(json.dumps({"baseline_reference_pkl": baseline, "rows": rows}, indent=2))

    lines = [
        f"Références du système (reference_embeddings.pkl, tout le dataset) : accuracy {baseline['accuracy']:.3f}, F2 macro {baseline['f2_macro']:.3f}",
        "",
        "| k / classe | méthode | accuracy | F2 macro | recall outer_race |",
        "|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| {r['k']} | {r['method']} | {r['accuracy_mean']:.3f} ± {r['accuracy_std']:.3f} | "
            f"{r['f2_macro_mean']:.3f} ± {r['f2_macro_std']:.3f} | {r['recall_outer_race_mean']:.3f} ± {r['recall_outer_race_std']:.3f} |"
        )
    (out / "fewshot.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
