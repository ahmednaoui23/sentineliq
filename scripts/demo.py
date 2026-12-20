"""
Démo de bout en bout : image GASF réelle -> classification -> RAG -> agents -> rapport.

    python -m scripts.demo                       # une classe au hasard
    python -m scripts.demo --cls outer_race_fault --ambiguous
"""

from __future__ import annotations

import argparse
import json

import numpy as np

from app.bootstrap import build_runtime
from app.observability import flush
from app.schemas.diagnosis import DiagnoseRequest
from eval.common import CLASSES, load_dataset


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=None)
    ap.add_argument("--cls", choices=CLASSES, default=None)
    ap.add_argument("--ambiguous", action="store_true", help="choisit un cas signalé ambigu")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--equipment", default="demo-pump-01")
    args = ap.parse_args()

    runtime = build_runtime()
    images, labels = load_dataset(args.data)
    rng = np.random.default_rng(args.seed)
    cls = args.cls or str(rng.choice(CLASSES))
    for i in rng.permutation(np.flatnonzero(labels == cls)):
        pred = runtime.model.predict(images[i], runtime.settings.ambiguity_threshold)
        if not args.ambiguous or pred["ambiguous"]:
            break
    print(f"Échantillon #{i} | vraie classe : {cls} | LLM : {runtime.llm.provider}\n")

    report = runtime.diagnosis_service.diagnose(
        DiagnoseRequest(signal_id=f"demo_{i}", gasf_image=images[i].tolist(), equipment_id=args.equipment)
    )
    flush()
    print(json.dumps(report.model_dump(mode="json"), indent=2, ensure_ascii=False))
    print("\n--- Résumé ---")
    print(f"Classe prédite : {report.classifier_output.predicted_class.value} (ambigu : {report.classifier_output.ambiguous})")
    print(f"Diagnostic     : {report.diagnosis_agent.diagnosis}")
    print(f"Action         : {report.diagnosis_agent.recommended_action}")
    print(f"Vérification   : {'validée' if report.verification_agent.verification_passed else 'ÉCHEC'} "
          f"({report.diagnosis_agent.attempts} tentative(s))")
    print(f"Urgence        : {report.escalation_agent.urgency_level} | escalade humaine : {report.escalation_agent.escalate_to_human}")
    if report.observability_url:
        print(f"Trace Langfuse : {report.observability_url}")


if __name__ == "__main__":
    main()
