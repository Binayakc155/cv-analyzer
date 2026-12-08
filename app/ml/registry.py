from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from app.ml.exceptions import ArtifactIntegrityError, ArtifactNotFoundError


@dataclass(frozen=True)
class ArtifactRecord:
    local_path: str
    size_bytes: int
    sha256: str


class ModelRegistry:
    """Resolve and validate the locally transferred artifact inventory."""

    def __init__(self, project_root: Path | None = None, registry_path: Path | None = None) -> None:
        self.project_root = (project_root or Path(__file__).resolve().parents[2]).resolve()
        self.registry_path = registry_path or self.project_root / "MODEL_REGISTRY.json"
        self._data = json.loads(self.registry_path.read_text(encoding="utf-8"))
        inventory = self._data.get("verified_local_artifacts", {})
        report_name = inventory.get("inventory")
        if not report_name:
            raise ValueError("MODEL_REGISTRY.json has no verified artifact inventory")
        report = json.loads((self.project_root / report_name).read_text(encoding="utf-8"))
        self._records = {
            entry["path"]: ArtifactRecord(
                local_path=entry["path"],
                size_bytes=int(entry["destination_size_bytes"]),
                sha256=entry["destination_sha256"],
            )
            for entry in report["entries"]
        }

    @property
    def version(self) -> str:
        return str(self._data.get("schema_version", "unknown"))

    @property
    def count(self) -> int:
        return len(self._records)

    def keys(self) -> tuple[str, ...]:
        return tuple(sorted(self._records))

    def record(self, key: str) -> ArtifactRecord:
        try:
            return self._records[key]
        except KeyError as exc:
            raise ArtifactNotFoundError(f"Artifact is not registered: {key}") from exc

    def resolve(self, key: str, verify: bool = False) -> Path:
        record = self.record(key)
        path = Path(record.local_path)
        if not path.is_absolute():
            path = self.project_root / path
        path = path.resolve()
        if not path.is_file():
            raise ArtifactNotFoundError(f"Artifact file is missing: {path}")
        if verify:
            size = path.stat().st_size
            if size != record.size_bytes:
                raise ArtifactIntegrityError(f"Size mismatch for {key}: {size} != {record.size_bytes}")
            hasher = hashlib.sha256()
            with path.open("rb") as stream:
                for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
                    hasher.update(chunk)
            digest = hasher.hexdigest()
            if digest != record.sha256:
                raise ArtifactIntegrityError(f"SHA-256 mismatch for {key}")
        return path

    def availability(self) -> dict[str, bool]:
        return {key: self.resolve(key).is_file() for key in self.keys()}
