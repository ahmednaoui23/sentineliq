"""
Couche 3 : base de connaissances (RAG).

Choix assumés pour un corpus de 5 documents :
- Découpage par section Markdown (un chunk = une section numérotée), pour
  que chaque passage ait un sens complet et un identifiant citable
  (ex. « outer_race_fault#3 »).
- Récupération lexicale TF-IDF (uni+bigrammes) : déterministe, sans
  téléchargement de modèle, testable hors ligne. L'interface `search()` est
  celle d'un retriever vectoriel : on peut la remplacer par des embeddings
  (pgvector) sans toucher aux agents.
- Récupération guidée par la sortie du classifieur : on interroge d'abord le
  document de la classe prédite, puis celui de la seconde classe si le cas
  est ambigu, puis la fiche transverse d'interprétation.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, replace
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

_SECTION_RE = re.compile(r"^##\s+(\d+)\.\s+(.+?)\s*$", re.MULTILINE)

_Q_MAIN = "mécanisme fréquence signature vibratoire procédure inspection actions recommandées sévérité"
_Q_AMBIGUOUS = "ambiguïté flag marge seconde classe confusion outer_race_fault ball_fault cas ambigu"
_Q_INTERPRET = "lecture confiance urgence vérification ton citation cohérence"


@dataclass(frozen=True)
class Passage:
    id: str
    doc: str
    heading: str
    text: str
    score: float = 0.0

    def as_dict(self) -> dict:
        return asdict(self)


class KnowledgeBase:
    def __init__(self, directory: str | Path):
        self.directory = Path(directory)
        self.passages: list[Passage] = []
        self._load()
        self._vectorizer = TfidfVectorizer(
            sublinear_tf=True, ngram_range=(1, 2), strip_accents="unicode", lowercase=True
        )
        self._matrix = self._vectorizer.fit_transform(
            [f"{p.heading}\n{p.text}" for p in self.passages]
        )

    def _load(self) -> None:
        files = sorted(self.directory.glob("*.md"))
        if not files:
            raise FileNotFoundError(f"Aucun document .md dans {self.directory}")
        for f in files:
            raw = f.read_text(encoding="utf-8")
            matches = list(_SECTION_RE.finditer(raw))
            for i, m in enumerate(matches):
                end = matches[i + 1].start() if i + 1 < len(matches) else len(raw)
                self.passages.append(
                    Passage(
                        id=f"{f.stem}#{m.group(1)}",
                        doc=f.stem,
                        heading=m.group(2),
                        text=raw[m.end():end].strip(),
                    )
                )

    def __len__(self) -> int:
        return len(self.passages)

    @property
    def doc_names(self) -> list[str]:
        return sorted({p.doc for p in self.passages})

    @property
    def ids(self) -> set[str]:
        return {p.id for p in self.passages}

    def search(self, query: str, k: int = 3, doc: str | None = None) -> list[Passage]:
        sims = (self._matrix @ self._vectorizer.transform([query]).T).toarray().ravel()
        order = [i for i in np.argsort(-sims) if doc is None or self.passages[i].doc == doc]
        return [replace(self.passages[i], score=round(float(sims[i]), 4)) for i in order[:k]]

    def retrieve_for_classification(
        self, predicted_class: str, second_class: str | None, ambiguous: bool
    ) -> list[Passage]:
        found = self.search(_Q_MAIN, k=3, doc=predicted_class)
        if ambiguous and second_class:
            found += self.search(_Q_MAIN, k=1, doc=second_class)
            found += self.search(_Q_AMBIGUOUS, k=2, doc="system-reference")
        else:
            found += self.search(_Q_INTERPRET, k=1, doc="system-reference")
        seen: set[str] = set()
        unique = []
        for p in found:
            if p.id not in seen:
                seen.add(p.id)
                unique.append(p)
        return unique
