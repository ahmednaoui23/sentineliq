"""
Observabilité Langfuse, isolée dans un seul module.

Principes :
- Le tracing est optionnel : sans LANGFUSE_PUBLIC_KEY / LANGFUSE_SECRET_KEY,
  tout devient un no-op (tests, CI, développement hors ligne).
- Un incident de tracing ne doit JAMAIS casser le pipeline de diagnostic :
  chaque appel au SDK est protégé.
- Si l'API du SDK change, seul ce fichier est à adapter.
"""

from __future__ import annotations

import contextlib
import logging
import os
from typing import Any, Callable, Iterator

from dotenv import load_dotenv

load_dotenv()
log = logging.getLogger(__name__)

try:
    from langfuse import get_client as _get_client
    from langfuse import observe as _observe
    from langfuse import propagate_attributes as _propagate

    _SDK = True
except Exception:  # SDK absent ou incompatible
    _SDK = False


def tracing_enabled() -> bool:
    return _SDK and bool(os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY"))


def observe(name: str | None = None, as_type: str | None = None):
    """Décorateur : trace la fonction dans Langfuse si le tracing est actif."""

    def decorator(fn):
        if not tracing_enabled():
            return fn
        try:
            return _observe(name=name, as_type=as_type)(fn)
        except Exception as exc:  # pragma: no cover
            log.warning("Langfuse observe indisponible: %s", exc)
            return fn

    return decorator


@contextlib.contextmanager
def _guarded(factory: Callable[[], Any]) -> Iterator[Any]:
    try:
        cm = factory()
        obj = cm.__enter__()
    except Exception as exc:
        log.warning("Langfuse: contexte ignoré (%s)", exc)
        yield None
        return
    try:
        yield obj
    except BaseException as exc:
        try:
            cm.__exit__(type(exc), exc, exc.__traceback__)
        except Exception:
            pass
        raise
    else:
        try:
            cm.__exit__(None, None, None)
        except Exception:
            pass


def _noop(**_kwargs) -> None:
    return None


@contextlib.contextmanager
def generation(name: str, model: str, input: Any, model_parameters: dict | None = None):
    """Observation de type 'generation' (appel LLM). Yield finish(output, usage, error)."""
    if not tracing_enabled():
        yield _noop
        return
    with _guarded(
        lambda: _get_client().start_as_current_observation(
            name=name,
            as_type="generation",
            model=model,
            input=input,
            model_parameters=model_parameters,
        )
    ) as gen:

        def finish(output: Any = None, usage: dict | None = None, error: str | None = None):
            if gen is None:
                return
            try:
                kwargs: dict[str, Any] = {}
                if output is not None:
                    kwargs["output"] = output
                if usage:
                    kwargs["usage_details"] = usage
                if error:
                    kwargs.update(level="ERROR", status_message=str(error)[:500])
                gen.update(**kwargs)
            except Exception as exc:  # pragma: no cover
                log.warning("Langfuse update ignoré: %s", exc)

        yield finish


@contextlib.contextmanager
def trace_context(
    trace_name: str,
    session_id: str | None = None,
    metadata: dict[str, Any] | None = None,
    tags: list[str] | None = None,
):
    """Attributs de trace propagés à toutes les observations enfants."""
    if not tracing_enabled():
        yield
        return
    meta = {k: str(v)[:190] for k, v in (metadata or {}).items()}
    with _guarded(
        lambda: _propagate(
            trace_name=trace_name,
            session_id=(session_id[:190] if session_id else None),
            metadata=meta,
            tags=tags,
        )
    ):
        yield


def score_current_trace(name: str, value: float, comment: str | None = None) -> None:
    if not tracing_enabled():
        return
    try:
        _get_client().score_current_trace(name=name, value=float(value), comment=comment)
    except Exception as exc:  # pragma: no cover
        log.warning("Langfuse score ignoré: %s", exc)


def current_trace_url() -> str | None:
    if not tracing_enabled():
        return None
    try:
        return _get_client().get_trace_url()
    except Exception:
        return None


def flush() -> None:
    if not tracing_enabled():
        return
    try:
        _get_client().flush()
    except Exception as exc:  # pragma: no cover
        log.warning("Langfuse flush ignoré: %s", exc)


def auth_check() -> bool:
    """Vérifie que les clés Langfuse sont valides (utilisé par scripts/check_setup.py)."""
    if not tracing_enabled():
        return False
    try:
        return bool(_get_client().auth_check())
    except Exception:
        return False
