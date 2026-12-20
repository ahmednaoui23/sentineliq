r"""
Couche 4 : agents LangGraph.

    retrieve -> diagnose -> verify --(échec & tentatives restantes)--> diagnose
                               \--(sinon)--> escalate -> FIN

- diagnose  : agent LLM (Groq) qui rédige, avec sources citées.
- verify    : contrôles déterministes + LLM critique (grounding documentaire).
- escalate  : politique déterministe (urgence, décision d'escalade humaine).

Si la vérification échoue après le nombre maximal de tentatives, le rapport
est quand même rendu, marqué verification_passed=false, et escaladé à un humain.
"""

from __future__ import annotations

import json
import time
from typing import Any, TypedDict

from langgraph.graph import END, StateGraph

from app.agents import checks, policy
from app.agents.llm import LLM
from app.agents.prompts import DIAGNOSIS_SYSTEM, VERIFIER_SYSTEM
from app.core.config import Settings
from app.observability import (
    current_trace_url,
    observe,
    score_current_trace,
    trace_context,
)
from app.rag.knowledge_base import KnowledgeBase


class PipelineState(TypedDict, total=False):
    trace_id: str
    classifier_output: dict
    history: list[dict]
    passages: list[dict]
    diagnosis: dict
    verification: dict
    escalation: dict
    attempts: int
    feedback: list[str]


def _compact_classifier(co: dict) -> dict:
    keys = ("predicted_class", "second_closest_class", "ambiguous", "ambiguity_margin", "confidence", "distances_to_classes")
    return {k: co[k] for k in keys if k in co}


class Pipeline:
    def __init__(self, kb: KnowledgeBase, llm: LLM, settings: Settings):
        self.kb = kb
        self.llm = llm
        self.settings = settings
        self.max_attempts = settings.max_verification_attempts
        self.graph = self._build()

    def _planned(self, state: PipelineState) -> dict:
        """Urgence décidée AVANT la rédaction (hypothèse : vérification réussie), pour que le texte lui soit cohérent."""
        return policy.decide(
            state["classifier_output"], state.get("history", []), True, window=self.settings.history_window
        )

    # ------------------------------------------------------------------ nodes
    def _build(self):
        def retrieve(state: PipelineState) -> dict:
            co = state["classifier_output"]
            found = self.kb.retrieve_for_classification(
                co["predicted_class"], co.get("second_closest_class"), bool(co.get("ambiguous"))
            )
            return {"passages": [p.as_dict() for p in found]}

        def diagnose(state: PipelineState) -> dict:
            co = state["classifier_output"]
            planned = self._planned(state)
            payload = {
                "classifier_output": _compact_classifier(co),
                "decided_urgency": planned["urgency_level"],
                "action_guidance": policy.ACTION_GUIDANCE[planned["urgency_level"]],
                "urgency_rationale": planned["rationale"],
                "passages": [{"id": p["id"], "text": p["text"]} for p in state["passages"]],
                "feedback_to_fix": state.get("feedback", []),
            }
            out = self.llm.complete_json(
                role="diagnosis",
                system=DIAGNOSIS_SYSTEM,
                user=json.dumps(payload, ensure_ascii=False),
                name="diagnosis_agent.generate",
            )
            diagnosis = {
                "diagnosis": str(out.get("diagnosis", "")).strip(),
                "recommended_action": str(out.get("recommended_action", "")).strip(),
                "sources_cited": [str(s) for s in out.get("sources_cited", [])],
                "confidence_passed_through": co["confidence"],
            }
            return {"diagnosis": diagnosis, "attempts": state.get("attempts", 0) + 1}

        def verify(state: PipelineState) -> dict:
            co, diag = state["classifier_output"], state["diagnosis"]
            allowed = {p["id"] for p in state["passages"]}
            rules = checks.run_rule_checks(
                diag, co, allowed, planned_urgency=self._planned(state)["urgency_level"]
            )
            issues = list(rules["issues"])
            grounded: bool | None = None  # None = non évalué (les règles ont déjà échoué)

            if not issues:
                critic = self.llm.complete_json(
                    role="verifier",
                    system=VERIFIER_SYSTEM,
                    user=json.dumps(
                        {
                            "diagnosis": diag["diagnosis"],
                            "recommended_action": diag["recommended_action"],
                            "passages": [{"id": p["id"], "text": p["text"]} for p in state["passages"]],
                        },
                        ensure_ascii=False,
                    ),
                    name="verification_agent.grounding",
                )
                grounded = bool(critic.get("supported", False))
                if not grounded:
                    claims = critic.get("unsupported_claims", [])
                    issues.append(f"Affirmations non soutenues par les sources : {claims}. Retire-les ou reformule.")

            passed = not issues
            verification = {
                "verification_passed": passed,
                "confidence_mismatch": rules["confidence_mismatch"],
                "citation_check": "passed" if rules["citation_ok"] else "failed",
                "grounding_check": "skipped" if grounded is None else ("passed" if grounded else "failed"),
                "ambiguity_check": "passed" if rules["ambiguity_ok"] else "failed",
                "consistency_check": "passed" if rules["severity_ok"] and rules["urgency_consistent"] else "failed",
                "issues": issues,
            }
            return {"verification": verification, "feedback": issues}

        def escalate(state: PipelineState) -> dict:
            decision = policy.decide(
                state["classifier_output"],
                state.get("history", []),
                state["verification"]["verification_passed"],
                window=self.settings.history_window,
            )
            return {"escalation": decision}

        def route_after_verify(state: PipelineState) -> str:
            if state["verification"]["verification_passed"] or state.get("attempts", 0) >= self.max_attempts:
                return "escalate"
            return "retry"

        graph = StateGraph(PipelineState)
        graph.add_node("retrieve", observe(name="rag.retrieve", as_type="retriever")(retrieve))
        graph.add_node("diagnose", observe(name="diagnosis_agent", as_type="agent")(diagnose))
        graph.add_node("verify", observe(name="verification_agent", as_type="agent")(verify))
        graph.add_node("escalate", observe(name="escalation_agent", as_type="agent")(escalate))
        graph.set_entry_point("retrieve")
        graph.add_edge("retrieve", "diagnose")
        graph.add_edge("diagnose", "verify")
        graph.add_conditional_edges("verify", route_after_verify, {"retry": "diagnose", "escalate": "escalate"})
        graph.add_edge("escalate", END)
        return graph.compile()

    # ------------------------------------------------------------------ run
    @observe(name="sentineliq.diagnose", as_type="chain")
    def run(
        self,
        classifier_output: dict,
        history: list[dict] | None = None,
        trace_id: str = "",
        equipment_id: str | None = None,
    ) -> dict[str, Any]:
        t0 = time.perf_counter()
        with trace_context(
            trace_name="sentineliq-diagnose",
            session_id=equipment_id,
            metadata={"sentineliq_trace_id": trace_id, "predicted_class": classifier_output["predicted_class"]},
            tags=["sentineliq", f"llm:{self.llm.provider}"],
        ):
            final = self.graph.invoke(
                {
                    "trace_id": trace_id,
                    "classifier_output": classifier_output,
                    "history": history or [],
                    "attempts": 0,
                    "feedback": [],
                }
            )
            ver = final["verification"]
            score_current_trace("verification_passed", 1.0 if ver["verification_passed"] else 0.0)
            score_current_trace("attempts", float(final.get("attempts", 1)))
            url = current_trace_url()
        result = dict(final)
        result["observability_url"] = url
        result["latency_s"] = round(time.perf_counter() - t0, 3)
        return result