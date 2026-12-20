import json

from app.agents.graph import Pipeline
from app.agents.llm import MockLLM
from app.core.config import Settings
from app.rag.knowledge_base import KnowledgeBase

KB = KnowledgeBase("knowledge-base")
CO = {
    "predicted_class": "outer_race_fault",
    "second_closest_class": "ball_fault",
    "ambiguous": True,
    "ambiguity_margin": 0.2,
    "confidence": 0.31,
    "distances_to_classes": {"healthy": 5.0, "inner_race_fault": 4.0, "outer_race_fault": 2.1, "ball_fault": 2.3},
}


class FlakyLLM(MockLLM):
    """Première tentative : citation inventée + ton catégorique. Ensuite : réponse correcte."""

    def __init__(self):
        self.calls = 0

    def complete_json(self, *, role, system, user, name):
        if role == "diagnosis":
            self.calls += 1
            if self.calls == 1:
                return {"diagnosis": "C'est certainement la bague extérieure [fake#1].", "recommended_action": "Remplacer.", "sources_cited": ["fake#1"]}
            assert json.loads(user)["feedback_to_fix"], "le retour de vérification doit être transmis à l'agent"
        return super().complete_json(role=role, system=system, user=user, name=name)


def test_pipeline_happy_path():
    result = Pipeline(KB, MockLLM(), Settings()).run(CO, [], "t1")
    assert result["verification"]["verification_passed"]
    assert result["attempts"] == 1
    assert result["escalation"]["urgency_level"] in {"low", "medium", "high"}


def test_verification_loop_corrects_hallucinated_citation():
    llm = FlakyLLM()
    result = Pipeline(KB, llm, Settings()).run(CO, [], "t2")
    assert result["attempts"] == 2
    assert result["verification"]["verification_passed"]
    assert "fake#1" not in result["diagnosis"]["sources_cited"]


def test_pipeline_fails_safe_after_max_attempts():
    class AlwaysBad(MockLLM):
        def complete_json(self, *, role, system, user, name):
            if role == "diagnosis":
                return {"diagnosis": "Sans aucun doute la bague [fake#1].", "recommended_action": "x", "sources_cited": ["fake#1"]}
            return super().complete_json(role=role, system=system, user=user, name=name)

    result = Pipeline(KB, AlwaysBad(), Settings()).run(CO, [], "t3")
    assert not result["verification"]["verification_passed"]
    assert result["escalation"]["escalate_to_human"]
