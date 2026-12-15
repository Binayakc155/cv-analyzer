"""Shared safe helpers for Phase 16A-3 cloud diagnostics."""

from __future__ import annotations

import json
import re
import socket
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

from dotenv import load_dotenv

from app.config import Settings
from app.database.connection import build_engine

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def load_requested_env(path: str | None) -> None:
    if path:
        env_path = Path(path).expanduser().resolve()
        if not env_path.is_file():
            raise RuntimeError(f"Requested environment file does not exist: {env_path.name}")
        load_dotenv(env_path, override=True)
    else:
        load_dotenv(PROJECT_ROOT / ".env")


def safe_url(value: str) -> str:
    if not value:
        return ""
    parsed = urlsplit(value)
    host = parsed.hostname or ""
    user = parsed.username or ""
    netloc = user
    if host:
        if ":" in host and not host.startswith("["):
            host = f"[{host}]"
        netloc += f"@{host}"
    if parsed.port:
        netloc += f":{parsed.port}"
    return urlunsplit((parsed.scheme, netloc, parsed.path, parsed.query, parsed.fragment))


def safe_error(error: BaseException) -> str:
    message = str(error)
    message = re.sub(r"(?i)(password|passwd|pwd)=([^\s&]+)", r"\1=[redacted]", message)
    message = re.sub(r"(?i)(postgres(?:ql)?(?:\+\w+)?://)[^\s@]+@", r"\1[redacted]@", message)
    return message[:500]


def cloud_settings(*, require_runtime_password: bool = True) -> Settings:
    settings = Settings.from_environment()
    if settings.database_target.strip().lower() not in {"cloud", "supabase"}:
        raise RuntimeError("Set DATABASE_TARGET=cloud in a local ignored environment file before cloud diagnostics")
    settings.validate_database_target(require_runtime_password=require_runtime_password)
    return settings


def resolve_host(settings: Settings) -> tuple[str, int]:
    parsed = urlsplit(settings.resolved_database_url().replace("postgresql+psycopg", "postgresql", 1))
    if not parsed.hostname:
        raise RuntimeError("Cloud database hostname is not configured")
    return parsed.hostname, parsed.port or 5432


def dns_probe(settings: Settings) -> dict[str, object]:
    host, port = resolve_host(settings)
    try:
        addresses = sorted({item[4][0] for item in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)})
        return {"status": "passed", "host": host, "port": port, "address_count": len(addresses)}
    except OSError as error:
        return {"status": "failed", "host": host, "port": port, "error": safe_error(error)}


def base_report(phase: str) -> dict[str, object]:
    return {
        "phase": phase,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "cloud_mutations_performed": False,
        "credentials_recorded": False,
        "status": "blocked",
        "checks": {},
    }


def write_report(relative_path: str, report: dict[str, object]) -> None:
    target = PROJECT_ROOT / relative_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def create_cloud_engine(settings: Settings):
    return build_engine(settings)
