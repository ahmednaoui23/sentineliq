"""
Agent d'escalade : politique de décision déterministe et auditable.

Choix volontaire : une décision d'urgence ne doit pas dépendre de la
température d'un LLM. Les règles s'appuient sur la sortie du classifieur,
la tendance récente de l'équipement et le résultat de la vérification.
"""

from __future__ import annotations

FAULTS = {"inner_race_fault", "outer_race_fault", "ball_fault"}

# Formulation de référence de l'action recommandée, imposée à l'agent de diagnostic selon l'urgence décidée
ACTION_GUIDANCE = {
    "high": "Inspecter en priorité et préparer la décision de remplacement, sans attendre un arrêt programmé.",
    "medium": "Planifier une inspection à court terme, avant toute décision de remplacement.",
    "low": "Poursuivre la surveillance standard selon le plan de maintenance conditionnelle.",
}
_ORDER = ["low", "medium", "high"]


def _bump(level: str) -> str:
    return _ORDER[min(_ORDER.index(level) + 1, len(_ORDER) - 1)]


def decide(classifier_output: dict, history: list[dict], verification_passed: bool, window: int = 5) -> dict:
    pred = classifier_output["predicted_class"]
    second = classifier_output.get("second_closest_class")
    ambiguous = bool(classifier_output.get("ambiguous"))
    recent = history[-window:]
    nonhealthy = sum(1 for h in recent if h.get("predicted_class") != "healthy")
    rationale: list[str] = []

    if pred == "healthy":
        urgency = "low"
        rationale.append("Classe prédite saine : surveillance standard.")
        if ambiguous and second in FAULTS:
            urgency = "medium"
            rationale.append(f"Ambiguïté avec {second} : confirmer par une mesure complémentaire.")
    else:
        urgency = "medium"
        rationale.append(f"Défaut suspecté ({pred}) : inspection à planifier.")
        if pred == "inner_race_fault" and not ambiguous:
            urgency = "high"
            rationale.append("Défaut de bague intérieure non ambigu : progression rapide (cf. inner_race_fault#7).")
        if ambiguous:
            rationale.append(f"Cas ambigu avec {second} : inspection couvrant les deux hypothèses.")

    if len(recent) >= 3 and nonhealthy >= 3:
        urgency = _bump(urgency)
        rationale.append(f"Tendance : {nonhealthy} classifications non saines sur les {len(recent)} dernières.")

    escalate = urgency == "high"
    if not verification_passed:
        if urgency == "low":
            urgency = "medium"
        escalate = True
        rationale.append("Vérification non concluante : revue humaine requise (échec sûr).")

    return {"urgency_level": urgency, "escalate_to_human": escalate, "rationale": rationale}