from __future__ import annotations

from threading import RLock
from time import perf_counter
from typing import Callable, Generic, TypeVar

from app.ml.cache import ModelCache
from app.ml.exceptions import ModelLoadError

T = TypeVar("T")


class LazyModelLoader(Generic[T]):
    """Thread-safe lazy loader; factories run only on first access."""

    def __init__(self, cache: ModelCache[T] | None = None) -> None:
        self.cache = cache or ModelCache[T]()
        self._locks: dict[str, RLock] = {}
        self._guard = RLock()
        self._status: dict[str, dict[str, object]] = {}

    def _lock_for(self, key: str) -> RLock:
        with self._guard:
            return self._locks.setdefault(key, RLock())

    def get(self, key: str, factory: Callable[[], T]) -> T:
        cached = self.cache.get(key)
        if cached is not None:
            self._status[key] = {"ready": True, "cached": True}
            return cached
        with self._lock_for(key):
            cached = self.cache.get(key)
            if cached is not None:
                self._status[key] = {"ready": True, "cached": True}
                return cached
            started = perf_counter()
            self._status[key] = {"ready": False, "loading": True}
            try:
                value = factory()
                self.cache.put(key, value)
                self._status[key] = {
                    "ready": True,
                    "cached": False,
                    "load_seconds": perf_counter() - started,
                }
                return value
            except Exception as exc:
                self._status[key] = {"ready": False, "error": str(exc)}
                raise ModelLoadError(f"Could not load model '{key}': {exc}") from exc

    def status(self, key: str | None = None) -> dict[str, object]:
        if key is not None:
            return dict(self._status.get(key, {"ready": False, "loaded": False}))
        return {name: dict(value) for name, value in self._status.items()}
