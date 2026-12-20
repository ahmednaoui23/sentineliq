"""
Accès aux LLM : Groq en production, MockLLM déterministe pour les tests.

Chaque appel Groq est tracé dans Langfuse comme une 'generation' (modèle,
entrée, sortie, tokens). Les 429 (limites du plan gratuit) sont retentés
en respectant l'en-tête retry-after.
"""

from __future__ import annotations

import json
import logging
import time
from typing import Protocol

from app.core.config import Settings
from app.observability import generation

log = logging.getLogger(__name__)


class LLMError(RuntimeError):
    pass


class LLM(Protocol):
    provider: str

    def complete_json(self, *, role: str, system: str, user: str, name: str) -> dict: ...


def _parse_json(content: str) -> dict:
    text = content.strip()
    if text.startswith("```"):
        text = text.strip("`")
        text = text[4:] if text.lower().startswith("json") else text
    return json.loads(text)


class GroqLLM:
    provider = "groq"

    def __init__(self, api_key: str, diagnosis_model: str, verifier_model: str, max_retries: int = 4):
        import groq

        self._groq = groq
        self._client = groq.Groq(api_key=api_key, max_retries=0)
        self.diagnosis_model = diagnosis_model
        self.verifier_model = verifier_model
        self.max_retries = max_retries

    def _retry_after(self, exc) -> float:
        try:
            return float(exc.response.headers.get("retry-after", 0))
        except Exception:
            return 0.0

    def complete_json(self, *, role: str, system: str, user: str, name: str) -> dict:
        groq = self._groq
        model = self.verifier_model if role == "verifier" else self.diagnosis_model
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        # Les modèles gpt-oss raisonnent : les tokens de raisonnement comptent dans la limite de sortie.
        reasoning = model.startswith("openai/gpt-oss")
        params = {"temperature": 0.2, "max_completion_tokens": 2000}
        extra = {"reasoning_effort": "low"} if reasoning else {}
        last_error: Exception | None = None

        with generation(name=name, model=model, input=messages, model_parameters=params) as finish:
            for attempt in range(self.max_retries):
                try:
                    resp = self._client.chat.completions.create(
                        model=model,
                        messages=messages,
                        response_format={"type": "json_object"},
                        **params,
                        **extra,
                    )
                    content = resp.choices[0].message.content or ""
                    usage = None
                    if resp.usage:
                        usage = {"input": resp.usage.prompt_tokens, "output": resp.usage.completion_tokens}
                    finish(output=content, usage=usage)
                    return _parse_json(content)
                except groq.RateLimitError as exc:
                    last_error = exc
                    wait = self._retry_after(exc) or 2 ** (attempt + 1)
                    log.warning("Groq 429 (%s), attente %.1fs", model, wait)
                    time.sleep(min(wait, 30))
                except (groq.APIConnectionError, groq.APITimeoutError, groq.InternalServerError) as exc:
                    last_error = exc
                    time.sleep(2 ** attempt)
                except json.JSONDecodeError as exc:
                    last_error = exc
                except groq.NotFoundError as exc:
                    finish(error=str(exc))
                    raise LLMError(
                        f"Modèle Groq introuvable ({model}). Change SENTINELIQ_GROQ_MODEL / "
                        f"SENTINELIQ_GROQ_VERIFIER_MODEL selon console.groq.com/docs/models."
                    ) from exc
                except groq.BadRequestError as exc:
                    last_error = exc
                    if "decommission" in str(exc).lower() or "not supported" in str(exc).lower():
                        finish(error=str(exc))
                        raise LLMError(f"Modèle Groq indisponible ({model}) : {exc}") from exc
                except groq.AuthenticationError as exc:
                    finish(error=str(exc))
                    raise LLMError("Clé GROQ_API_KEY invalide ou absente.") from exc
            finish(error=str(last_error))
        raise LLMError(f"Échec de l'appel Groq après {self.max_retries} tentatives : {last_error}")


class MockLLM:
    """LLM factice déterministe : tests, CI et démos hors ligne. Ne prouve rien sur Groq."""

    provider = "mock"

    def complete_json(self, *, role: str, system: str, user: str, name: str) -> dict:
        payload = json.loads(user)
        if role == "verifier":
            return {"supported": True, "unsupported_claims": []}

        co = payload["classifier_output"]
        passages = payload["passages"]
        pred, second, amb = co["predicted_class"], co.get("second_closest_class"), co["ambiguous"]
        main = next(p["id"] for p in passages if p["id"].startswith(pred))
        ref = next((p["id"] for p in passages if p["id"].startswith("system-reference")), main)
        cited = [main, ref]
        text = f"Le classifieur oriente vers la classe {pred} [{main}]."
        if amb:
            text += (
                f" Le cas est ambigu : la classe {second} reste une hypothèse possible [{ref}],"
                " l'inspection doit donc couvrir les deux hypothèses."
            )
        else:
            text += " Le résultat est cohérent avec la signature attendue, sous réserve de confirmation par mesure."
        action = {
            "high": "Inspecter et décider du remplacement en priorité, avant le prochain cycle de production.",
            "medium": "Planifier une inspection de confirmation à court terme, avant toute décision de remplacement.",
            "low": "Poursuivre la surveillance standard selon le plan de maintenance.",
        }[payload.get("decided_urgency", "medium")]
        return {"diagnosis": text, "recommended_action": action, "sources_cited": cited}


def build_llm(settings: Settings) -> LLM:
    provider = settings.resolved_llm_provider
    if provider == "groq":
        if not settings.groq_api_key:
            raise LLMError("SENTINELIQ_LLM_PROVIDER=groq mais GROQ_API_KEY est absente du .env")
        return GroqLLM(settings.groq_api_key, settings.groq_model, settings.groq_verifier_model)
    if provider == "mock":
        return MockLLM()
    raise LLMError(f"Fournisseur LLM inconnu : {provider}")