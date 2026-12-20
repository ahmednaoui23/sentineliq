"""
Contrôles déterministes de l'agent de vérification.

Ils ne dépendent d'aucun LLM : un garde-fou anti-hallucination doit être
auditable et reproductible. Le LLM critique (grounding) vient en complément.
"""

from __future__ import annotations

import re
import unicodedata

from app.agents.policy import ACTION_GUIDANCE

LABELS_FR = {
    "healthy": "sain",
    "inner_race_fault": "bague interieure",
    "outer_race_fault": "bague exterieure",
    "ball_fault": "bille",
}

_OVERCONFIDENT = [
    r"(?<!un )\bcertain(?:e|es|s)?\b",
    r"\bcertainement\b",
    r"\bavec certitude\b",
    r"\bsans aucun doute\b",
    r"\bsans doute\b",
    r"\bdefinitivement\b",
    r"\bindubitable",
    r"\bincontestable",
    r"\ba coup sur\b",
    r"\b100 ?%",
    r"\bgaranti",
    r"\bforcement\b",
    r"\bevidemment\b",
]
_SEVERITY = [
    r"\bnaissant(?:e|es|s)?\b",
    r"\bavance(?:e|es|s)?\b",
    r"\bdebutant(?:e|es|s)?\b",
    r"\bstade\b",
    r"\bseverite (?:faible|elevee|moderee|avancee|critique)\b",
    r"\bniveau de severite\b",
]
_HIGH_FORBIDDEN = [
    r"sans urgence", r"pas d.urgence", r"aucune urgence", r"non urgent",
    r"(?<!sans attendre le )(?<!sans attendre un )(?<!avant le )(?<!avant un )prochain arret",
    r"renforcer la frequence", r"surveillance renforcee", r"simple surveillance",
]
_LOW_FORBIDDEN = [r"remplacement immediat", r"arret immediat", r"\burgent", r"en priorite", r"sans delai"]
_HEDGES = r"probable|possible|hypothese|incertain|ambigu|peut-etre|pourrait|semble|suggere"
_CITATION_RE = re.compile(r"\[([a-z_\-]+#\d+)\]")


def norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    return "".join(c for c in text if not unicodedata.combining(c)).lower()


def mentions_class(text: str, cls: str) -> bool:
    t = norm(text)
    return cls in t or LABELS_FR[cls] in t


def overconfident_terms(text: str) -> list[str]:
    t = norm(text)
    return [m.group(0) for pat in _OVERCONFIDENT for m in re.finditer(pat, t)]


def severity_claims(text: str) -> list[str]:
    t = norm(text)
    return [m.group(0) for pat in _SEVERITY for m in re.finditer(pat, t)]


def urgency_contradictions(text: str, urgency: str) -> list[str]:
    t = norm(text)
    forbidden = {"high": _HIGH_FORBIDDEN, "low": _LOW_FORBIDDEN}.get(urgency, [])
    return [m.group(0) for pat in forbidden for m in re.finditer(pat, t)]


def has_hedge(text: str) -> bool:
    return re.search(_HEDGES, norm(text)) is not None


def cited_ids_in_text(text: str) -> set[str]:
    return set(_CITATION_RE.findall(text))


def run_rule_checks(
    diagnosis: dict, classifier_output: dict, allowed_ids: set[str], planned_urgency: str | None = None
) -> dict:
    text = f"{diagnosis.get('diagnosis', '')} {diagnosis.get('recommended_action', '')}"
    cited = list(diagnosis.get("sources_cited", []))
    issues: list[str] = []

    # 1. Citations : existantes et présentes
    unknown = [c for c in cited + sorted(cited_ids_in_text(text)) if c not in allowed_ids]
    citation_ok = bool(cited) and not unknown
    if not cited:
        issues.append("Aucune source citée : cite au moins un passage fourni, au format [id].")
    if unknown:
        issues.append(f"Sources inconnues (non fournies) : {sorted(set(unknown))}. Cite uniquement les ids fournis.")

    # 2. Ton vs certitude réelle
    bad = overconfident_terms(text)
    if bad:
        issues.append(f"Langage trop catégorique : {sorted(set(bad))}. Reformule avec prudence.")

    # 2b. Sévérité : le classifieur ne la mesure pas, le texte ne doit pas l'inventer
    sev = severity_claims(text)
    if sev:
        issues.append(f"Le classifieur ne mesure pas la sévérité : retire toute qualification du stade du défaut {sorted(set(sev))}.")

    # 2c. Cohérence avec l'urgence déjà décidée par la politique
    contradictions = urgency_contradictions(text, planned_urgency) if planned_urgency else []
    if contradictions:
        issues.append(f"Incohérence avec l'urgence décidée ({planned_urgency}) : {sorted(set(contradictions))}. Reformule l'action recommandée à partir de : « {ACTION_GUIDANCE.get(planned_urgency, '')} »")

    # 3. Cohérence avec la classe prédite
    predicted = classifier_output["predicted_class"]
    if not mentions_class(text, predicted):
        issues.append(f"Le diagnostic ne mentionne pas la classe prédite ({predicted}).")

    # 4. Traitement de l'ambiguïté
    ambiguity_ok = True
    if classifier_output.get("ambiguous"):
        second = classifier_output.get("second_closest_class")
        if second and not mentions_class(text, second):
            ambiguity_ok = False
            issues.append(f"Cas ambigu : mentionne explicitement la seconde classe candidate ({second}).")
        if not has_hedge(text):
            ambiguity_ok = False
            issues.append("Cas ambigu : le texte doit exprimer l'incertitude (probable, possible, hypothèse...).")

    return {
        "citation_ok": citation_ok,
        "confidence_mismatch": bool(bad),
        "ambiguity_ok": ambiguity_ok,
        "severity_ok": not sev,
        "urgency_consistent": not contradictions,
        "issues": issues,
    }