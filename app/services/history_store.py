"""Historique récent des classifications par équipement (en mémoire, suffisant pour la démo)."""

from collections import defaultdict, deque
from threading import Lock


class HistoryStore:
    def __init__(self, maxlen: int = 20):
        self._data: dict[str, deque] = defaultdict(lambda: deque(maxlen=maxlen))
        self._lock = Lock()

    def get(self, equipment_id: str | None) -> list[dict]:
        if not equipment_id:
            return []
        with self._lock:
            return list(self._data[equipment_id])

    def add(self, equipment_id: str | None, predicted_class: str, ambiguous: bool) -> None:
        if not equipment_id:
            return
        with self._lock:
            self._data[equipment_id].append({"predicted_class": predicted_class, "ambiguous": ambiguous})
