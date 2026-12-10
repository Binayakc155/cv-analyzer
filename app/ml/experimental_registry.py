from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.ml.exceptions import ArtifactIntegrityError, ArtifactNotFoundError


@dataclass(frozen=True)
class ExperimentalArtifact:
    identifier: str
    architecture: str
    checkpoint_path: str | None
    checkpoint_sha256: str | None
    production_qualified: bool
    input_output_contract: dict[str, Any]


def _checksum(path: Path) -> str:
    digest = hashlib.sha256()
    if path.is_file():
        with path.open("rb") as handle:
            for block in iter(lambda: handle.read(8 * 1024 * 1024), b""):
                digest.update(block)
        return digest.hexdigest()
    for child in sorted(item for item in path.rglob("*") if item.is_file()):
        digest.update(str(child.relative_to(path)).replace("\\", "/").encode("utf-8"))
        with child.open("rb") as handle:
            for block in iter(lambda: handle.read(8 * 1024 * 1024), b""):
                digest.update(block)
    return digest.hexdigest()


class ExperimentalModelRegistry:
    """Read-only registry for the separately frozen Phase 14G research manifest."""

    def __init__(self, project_root: Path | None = None, manifest_path: str | Path | None = None) -> None:
        self.project_root = (project_root or Path(__file__).resolve().parents[2]).resolve()
        candidate = Path(manifest_path or "evaluation/phase14g/manifests/frozen_model_manifest_v1.json")
        self.manifest_path = (candidate if candidate.is_absolute() else self.project_root / candidate).resolve()
        if self.project_root not in self.manifest_path.parents:
            raise ValueError("Experimental manifest must remain inside the project root")
        if not self.manifest_path.is_file():
            raise ArtifactNotFoundError(f"Experimental manifest is missing: {self.manifest_path}")
        self._data = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        if self._data.get("promotion", {}).get("production_qualified") is not False:
            raise ValueError("Experimental manifest must explicitly remain production_qualified=false")
        if self._data.get("promotion", {}).get("application_integration") not in {False, None}:
            raise ValueError("Frozen research manifest cannot claim application integration")
        self._artifacts = {
            row["model_identifier"]: ExperimentalArtifact(
                identifier=row["model_identifier"],
                architecture=row.get("architecture", "unknown"),
                checkpoint_path=row.get("checkpoint_path"),
                checkpoint_sha256=row.get("checkpoint_sha256"),
                production_qualified=bool(row.get("production_qualified", False)),
                input_output_contract=dict(row.get("input_output_contract") or {}),
            )
            for row in self._data.get("models", [])
        }

    @property
    def version(self) -> str:
        return str(self._data.get("schema_version", "unknown"))

    @property
    def production_qualified(self) -> bool:
        return bool(self._data.get("promotion", {}).get("production_qualified", False))

    def identifiers(self) -> tuple[str, ...]:
        return tuple(sorted(self._artifacts))

    def record(self, identifier: str) -> ExperimentalArtifact:
        try:
            return self._artifacts[identifier]
        except KeyError as exc:
            raise ArtifactNotFoundError(f"Experimental artifact is not registered: {identifier}") from exc

    def resolve(self, identifier: str, *, verify: bool = True) -> Path | None:
        record = self.record(identifier)
        if record.checkpoint_path is None:
            return None
        path = (self.project_root / record.checkpoint_path).resolve()
        if self.project_root not in path.parents and path != self.project_root:
            raise ArtifactIntegrityError("Experimental artifact path escapes the project root")
        if not path.exists():
            raise ArtifactNotFoundError(f"Experimental checkpoint is missing: {path}")
        if verify and record.checkpoint_sha256:
            digest = _checksum(path)
            if digest != record.checkpoint_sha256:
                raise ArtifactIntegrityError(f"SHA-256 mismatch for experimental artifact '{identifier}'")
        return path

    def verify_all(self) -> dict[str, dict[str, Any]]:
        result: dict[str, dict[str, Any]] = {}
        for identifier in self.identifiers():
            record = self.record(identifier)
            try:
                path = self.resolve(identifier, verify=True)
                result[identifier] = {"available": True, "verified": True, "path": str(path) if path else None}
            except Exception as exc:  # diagnostics are returned to the caller without hiding the failure
                result[identifier] = {"available": False, "verified": False, "error": f"{type(exc).__name__}: {exc}"}
        return result
