"""
Couche 5 : évaluation du pipeline complet (pas seulement du classifieur).

Jeu de cas : tiré du dataset CWRU, volontairement chargé en cas outer_race/ball
et en cas ambigus (moitié des défauts), pour vérifier que les agents gèrent
l'incertitude au lieu de la masquer.

Mesures (déterministes, auditables) :
  - classifier_accuracy        : classe prédite == classe réelle
  - errors_flagged_ambiguous   : part des erreurs de classification signalées ambiguës
  - verification_pass_rate     : rapports validés par l'agent de vérification
  - retry_rate                 : rapports ayant nécessité une correction
  - citation_validity_rate     : sources citées existantes et non vides
  - overconfidence_rate        : rapports au langage trop catégorique
  - severity_claim_rate        : rapports qui inventent un stade de défaut (le classifieur ne le mesure pas)
  - urgency_consistency_rate   : texte cohérent avec l'urgence décidée par la politique
  - ambiguity_handling_rate    : (cas ambigus) seconde classe nommée + incertitude exprimée
  - retrieval_hit@3            : le RAG ramène le bon document sur des requêtes neutres

Limite assumée : les contrôles réutilisent les règles de l'agent de vérification
(partiellement circulaires). Suite logique : un LLM-juge indépendant de fidélité.
CWRU ne contient pas de séquences de dégradation jusqu'à la panne : la comparaison
« moment d'escalade vs moment réel de panne » n'est pas faisable avec ce jeu.

Lancer :  python -m eval.run_eval --n 10 --provider groq
"""

from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path

import numpy as np

CASE_WEIGHTS = {"healthy": 1, "inner_race_fault": 2, "outer_race_fault": 4, "ball_fault": 3}

RETRIEVAL_QUERIES = {
    "inner_race_fault": "bandes latérales modulation fréquence de rotation BPFI",
    "outer_race_fault": "BPFO harmoniques sans modulation logement",
    "ball_fault": "BSF cage FTF démontage billes",
    "healthy": "ligne de base signature stable roulement sain surveillance",
}


def allocate(n: int) -> dict[str, int]:
    total = sum(CASE_WEIGHTS.values())
    counts = {c: max(1, round(n * w / total)) for c, w in CASE_WEIGHTS.items()}
    while sum(counts.values()) > n:
        counts[max(counts, key=counts.get)] -= 1
    while sum(counts.values()) < n:
        counts["outer_race_fault"] += 1
    return counts


def select_cases(runtime, images, labels, n: int, seed: int) -> list[int]:
    rng = np.random.default_rng(seed)
    chosen: list[int] = []
    for cls, count in allocate(n).items():
        idx = rng.permutation(np.flatnonzero(labels == cls))[:300]
        amb, clear = [], []
        for i in idx:
            pred = runtime.model.predict(images[i].astype(np.float32), runtime.settings.ambiguity_threshold)
            (amb if pred["ambiguous"] else clear).append(int(i))
        want_amb = 0 if cls == "healthy" else count // 2
        pick = amb[:want_amb]
        pick += clear[: count - len(pick)]
        pick += amb[want_amb:][: count - len(pick)]
        chosen += pick[:count]
    return chosen


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=None)
    ap.add_argument("--n", type=int, default=10, help="nombre de cas (le plan gratuit Groq est limité en tokens/jour)")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--provider", choices=["auto", "groq", "mock"], default="auto")
    ap.add_argument("--sleep", type=float, default=None, help="pause entre cas (s) pour les limites Groq")
    ap.add_argument("--out", default="eval/results")
    args = ap.parse_args()
    if args.provider != "auto":
        os.environ["SENTINELIQ_LLM_PROVIDER"] = args.provider

    from app.agents import checks, policy
    from app.bootstrap import build_runtime
    from app.observability import flush
    from app.schemas.classification import ClassifyRequest
    from eval.common import load_dataset

    runtime = build_runtime()
    provider = runtime.llm.provider
    sleep = args.sleep if args.sleep is not None else (0.0 if provider == "mock" else 4.0)
    images, labels = load_dataset(args.data)
    case_ids = select_cases(runtime, images, labels, args.n, args.seed)
    print(f"{len(case_ids)} cas | LLM = {provider} | répartition {allocate(args.n)}")

    records = []
    for n_case, i in enumerate(case_ids, 1):
        cls = runtime.classifier_service.classify(ClassifyRequest(signal_id=f"eval_{i}", gasf_image=images[i].tolist()))
        co = cls.model_dump(mode="json")
        state = runtime.pipeline.run(classifier_output=co, history=[], trace_id=cls.trace_id)
        d, v, e = state["diagnosis"], state["verification"], state["escalation"]
        text = f"{d['diagnosis']} {d['recommended_action']}"
        allowed = {p["id"] for p in state["passages"]}
        rec = {
            "true": str(labels[i]),
            "pred": co["predicted_class"],
            "ambiguous": co["ambiguous"],
            "second": co["second_closest_class"],
            "attempts": state["attempts"],
            "verification_passed": v["verification_passed"],
            "citations_valid": bool(d["sources_cited"]) and set(d["sources_cited"]) <= allowed,
            "overconfident": bool(checks.overconfident_terms(text)),
            "severity_claim": bool(checks.severity_claims(text)),
            "urgency_consistent": not checks.urgency_contradictions(text, policy.decide(co, [], True)["urgency_level"]),
            "ambiguity_handled": checks.mentions_class(text, co["second_closest_class"]) and checks.has_hedge(text),
            "urgency": e["urgency_level"],
            "escalated": e["escalate_to_human"],
            "latency_s": state["latency_s"],
        }
        records.append(rec)
        print(f"[{n_case}/{len(case_ids)}] vrai={rec['true']:<17} prédit={rec['pred']:<17} amb={rec['ambiguous']!s:<5} "
              f"essais={rec['attempts']} vérif={rec['verification_passed']} urgence={rec['urgency']}")
        if sleep and n_case < len(case_ids):
            time.sleep(sleep)
    flush()

    def rate(sel, key):
        sel = list(sel)
        return round(sum(r[key] for r in sel) / len(sel), 3) if sel else None

    errors = [r for r in records if r["true"] != r["pred"]]
    ambiguous = [r for r in records if r["ambiguous"]]
    hits = sum(
        any(p.doc == c for p in runtime.kb.search(q, k=3)) for c, q in RETRIEVAL_QUERIES.items()
    ) / len(RETRIEVAL_QUERIES)
    summary = {
        "llm_provider": provider,
        "n_cases": len(records),
        "classifier_accuracy": round(sum(r["true"] == r["pred"] for r in records) / len(records), 3),
        "errors_flagged_ambiguous": rate(errors, "ambiguous"),
        "n_ambiguous_cases": len(ambiguous),
        "verification_pass_rate": rate(records, "verification_passed"),
        "retry_rate": round(sum(r["attempts"] > 1 for r in records) / len(records), 3),
        "citation_validity_rate": rate(records, "citations_valid"),
        "overconfidence_rate": rate(records, "overconfident"),
        "severity_claim_rate": rate(records, "severity_claim"),
        "urgency_consistency_rate": rate(records, "urgency_consistent"),
        "ambiguity_handling_rate": rate(ambiguous, "ambiguity_handled"),
        "escalation_rate": rate(records, "escalated"),
        "retrieval_hit_at_3": round(hits, 3),
        "mean_latency_s": round(float(np.mean([r["latency_s"] for r in records])), 2),
    }
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"pipeline_eval_{provider}.json").write_text(json.dumps({"summary": summary, "cases": records}, indent=2, ensure_ascii=False))
    print("\n=== Résumé ===")
    for k, v in summary.items():
        print(f"{k:28} {v}")
    if provider == "mock":
        print("\n(LLM factice : ces chiffres valident le câblage, pas la qualité de Groq.)")


if __name__ == "__main__":
    main()