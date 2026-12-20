from app.agents import checks, policy

CO_AMBIGUOUS = {"predicted_class": "outer_race_fault", "second_closest_class": "ball_fault", "ambiguous": True, "confidence": 0.3}
CO_CLEAR = {"predicted_class": "inner_race_fault", "second_closest_class": "healthy", "ambiguous": False, "confidence": 0.4}
ALLOWED = {"outer_race_fault#3", "system-reference#3"}


def good(text, cited=("outer_race_fault#3",)):
    return {"diagnosis": text, "recommended_action": "Inspecter.", "sources_cited": list(cited)}


def test_valid_ambiguous_diagnosis_passes():
    d = good("Défaut de bague extérieure probable [outer_race_fault#3], hypothèse bille (ball_fault) à écarter.")
    assert checks.run_rule_checks(d, CO_AMBIGUOUS, ALLOWED)["issues"] == []


def test_unknown_citation_is_rejected():
    r = checks.run_rule_checks(good("outer_race_fault probable [x#9].", cited=("x#9",)), CO_CLEAR | {"predicted_class": "outer_race_fault"}, ALLOWED)
    assert not r["citation_ok"]


def test_overconfident_language_is_flagged():
    d = good("Il s'agit certainement d'un défaut de bague extérieure [outer_race_fault#3].")
    r = checks.run_rule_checks(d, CO_CLEAR | {"predicted_class": "outer_race_fault"}, ALLOWED)
    assert r["confidence_mismatch"]


def test_incertain_is_not_a_false_positive():
    assert checks.overconfident_terms("résultat incertain, un certain nombre de cas") == []


def test_ambiguous_case_must_name_second_class():
    d = good("Défaut de bague extérieure probable [outer_race_fault#3].")
    r = checks.run_rule_checks(d, CO_AMBIGUOUS, ALLOWED)
    assert not r["ambiguity_ok"]


def test_policy_inner_race_clear_is_high_and_escalated():
    out = policy.decide(CO_CLEAR, [], True)
    assert out["urgency_level"] == "high" and out["escalate_to_human"]


def test_policy_healthy_is_low():
    co = {"predicted_class": "healthy", "second_closest_class": "inner_race_fault", "ambiguous": False}
    assert policy.decide(co, [], True)["urgency_level"] == "low"


def test_policy_trend_bumps_urgency():
    hist = [{"predicted_class": "ball_fault"}] * 3
    co = {"predicted_class": "ball_fault", "second_closest_class": "outer_race_fault", "ambiguous": False}
    assert policy.decide(co, hist, True)["urgency_level"] == "high"


def test_policy_fails_safe_when_verification_fails():
    co = {"predicted_class": "healthy", "second_closest_class": "ball_fault", "ambiguous": False}
    out = policy.decide(co, [], False)
    assert out["escalate_to_human"] and out["urgency_level"] != "low"
