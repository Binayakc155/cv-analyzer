import threading
import time
from pathlib import Path

import pytest

from app.ml.cache import ModelCache
from app.ml.device import configured_device
from app.ml.exceptions import ArtifactNotFoundError
from app.ml.loader import LazyModelLoader
from app.ml.registry import ModelRegistry


def test_registry_has_verified_inventory() -> None:
    registry = ModelRegistry()
    assert registry.count == 71
    assert registry.resolve("models/skill_gap_v2/skill_gap.py").exists()


def test_registry_missing_artifact_is_clear() -> None:
    registry = ModelRegistry()
    with pytest.raises(ArtifactNotFoundError):
        registry.resolve("models/not_registered/file.bin")


def test_cpu_device_is_default() -> None:
    assert configured_device() == "cpu"
    assert configured_device("cuda") in {"cpu", "cuda"}


def test_lazy_loading_and_cache() -> None:
    loader = LazyModelLoader(ModelCache(max_entries=2))
    calls = 0

    def factory() -> object:
        nonlocal calls
        calls += 1
        return object()

    first = loader.get("demo", factory)
    second = loader.get("demo", factory)
    assert first is second
    assert calls == 1
    assert loader.status("demo")["ready"] is True


def test_concurrent_loading_is_singleton() -> None:
    loader = LazyModelLoader(ModelCache(max_entries=2))
    calls = 0
    results: list[object] = []
    lock = threading.Lock()

    def factory() -> object:
        nonlocal calls
        time.sleep(0.02)
        with lock:
            calls += 1
        return object()

    threads = [threading.Thread(target=lambda: results.append(loader.get("same", factory))) for _ in range(6)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert calls == 1
    assert len({id(result) for result in results}) == 1


def test_cache_evicts_oldest() -> None:
    cache = ModelCache(max_entries=1)
    cache.put("a", 1)
    cache.put("b", 2)
    assert cache.get("a") is None
    assert cache.get("b") == 2
