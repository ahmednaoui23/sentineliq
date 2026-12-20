"""
Vérifie en 10 secondes que tout est branché : modèle, base de connaissances, Groq, Langfuse.

    python -m scripts.check_setup
"""

from __future__ import annotations

import sys

from app.agents.llm import GroqLLM, LLMError
from app.core.config import get_settings
from app.observability import auth_check, tracing_enabled
from app.rag.knowledge_base import KnowledgeBase


def line(ok: bool, label: str, detail: str = "") -> bool:
    print(f"[{'OK' if ok else 'KO'}] {label} {detail}")
    return ok


def main() -> int:
    s = get_settings()
    results = []

    try:
        from app.ml.siamese_model import SiameseClassifier

        SiameseClassifier(s.model_weights_path, s.reference_embeddings_path).load()
        results.append(line(True, "Classifieur siamois chargé", s.model_weights_path))
    except Exception as exc:
        results.append(line(False, "Classifieur siamois", str(exc)))

    try:
        kb = KnowledgeBase(s.knowledge_base_dir)
        results.append(line(True, "Base de connaissances", f"{len(kb)} passages, {len(kb.doc_names)} documents"))
    except Exception as exc:
        results.append(line(False, "Base de connaissances", str(exc)))

    if not s.groq_api_key:
        results.append(line(False, "Groq", "GROQ_API_KEY absente du .env"))
    else:
        for role, model in (("diagnosis", s.groq_model), ("verifier", s.groq_verifier_model)):
            try:
                llm = GroqLLM(s.groq_api_key, s.groq_model, s.groq_verifier_model)
                out = llm.complete_json(role=role, system='Réponds uniquement avec un objet JSON : {"ok": true}', user="ping", name="check_setup")
                results.append(line(bool(out.get("ok")), f"Groq ({role})", model))
            except LLMError as exc:
                results.append(line(False, f"Groq ({role})", str(exc)))
            except Exception as exc:
                results.append(line(False, f"Groq ({role})", f"{type(exc).__name__}: {exc}"))

    if not tracing_enabled():
        results.append(line(False, "Langfuse", "LANGFUSE_PUBLIC_KEY / LANGFUSE_SECRET_KEY absentes du .env"))
    else:
        results.append(line(auth_check(), "Langfuse (authentification)", "vérifie aussi LANGFUSE_BASE_URL (EU : https://cloud.langfuse.com)"))

    print("\nTout est prêt." if all(results) else "\nCorrige les lignes KO avant de lancer la démo.")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())