"""Guarded application-data and private-Storage migration executor.

The executor never creates, updates, or deletes Supabase Auth identities.  It
migrates application rows by UUID and explicit provider-subject mappings only.
It excludes refresh_sessions and legacy email_auth_tokens rows, parks imported
administrator accounts as disabled, and uploads Storage objects before the
database transaction.  On failure, objects created by this run are removed.

Plan-only is the default. Production execution requires --execute,
--confirm-project, --confirm-database, --confirm-no-auth-mutations and the
environment variable ALLOW_PRODUCTION_MIGRATION=true.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import mimetypes
import math
import os
import re
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, quote, unquote, urlparse
from urllib.request import Request, urlopen

import psycopg
from psycopg import sql
from psycopg.types.json import Json, Jsonb

from scripts.phase17d_migration_adapters import adapt_values
from scripts.phase17c_final_readiness import connect_read_only, parse_pg_uri


ROOT = Path(__file__).resolve().parents[1]
PRODUCTION_REF = "webmgxidfqqiviconzhg"
EXCLUDED_TABLES = {"alembic_version", "refresh_sessions", "email_auth_tokens"}
DISALLOWED_TARGET_HOSTS = {"127.0.0.1", "localhost", "::1"}
IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def load_env(path: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith(("#", ";")) or "=" not in line:
            continue
        name, value = line.split("=", 1)
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        normalized_name = name.strip()
        # Some legacy local env files contain a later empty declaration for a
        # variable already populated earlier. Preserve the usable value; do
        # not let an empty duplicate erase the validated configuration.
        if value or normalized_name not in result or not result[normalized_name]:
            result[normalized_name] = value
    return result


def merge_missing_env_values(primary: dict[str, str], supplemental: dict[str, str]) -> dict[str, str]:
    """Fill missing settings without allowing runtime settings to replace admin DB settings."""
    merged = dict(primary)
    for name, value in supplemental.items():
        if not merged.get(name, "").strip() and value.strip():
            merged[name] = value
    return merged


def required(values: dict[str, str], name: str) -> str:
    value = values.get(name, "").strip()
    if not value or value.startswith("<"):
        raise RuntimeError(f"required_configuration_missing:{name}")
    return value


def database_url(values: dict[str, str], name: str = "DATABASE_URL") -> str:
    raw = required(values, name)
    try:
        parse_pg_uri(raw, values.get("POSTGRES_APP_PASSWORD", ""))
    except RuntimeError as exc:
        raise RuntimeError(f"invalid_postgresql_url:{name}") from exc
    return raw


def connect(
    values: dict[str, str], name: str = "DATABASE_URL", *, read_only: bool = False
) -> psycopg.Connection:
    database_url(values, name)
    target = parse_pg_uri(values[name], values.get("POSTGRES_APP_PASSWORD", ""))
    ca_path = values.get("DATABASE_CA_PATH", "")
    if read_only:
        return connect_read_only(target, ca_path)
    target = dict(target)
    # psycopg rejects an explicitly empty sslmode.  Phase 17C's parser uses an
    # empty value to represent an omitted query parameter, so remove it before
    # constructing local/rehearsal connections. Production TLS is enforced by
    # production_connection_config, which supplies verify-full explicitly.
    if not target.get("sslmode"):
        target.pop("sslmode", None)
    if not target.get("sslrootcert"):
        target.pop("sslrootcert", None)
    target["connect_timeout"] = 20
    return psycopg.connect(**target)


def target_is_production(values: dict[str, str]) -> bool:
    ref = values.get("SUPABASE_PROJECT_REF", "")
    parsed = urlparse(values.get("DATABASE_URL", ""))
    host = (parsed.hostname or "").lower()
    return ref == PRODUCTION_REF and host not in DISALLOWED_TARGET_HOSTS


@dataclass(frozen=True)
class TableSpec:
    name: str
    columns: tuple[str, ...]
    primary_key: tuple[str, ...]
    json_columns: frozenset[str]
    jsonb_columns: frozenset[str]
    parents: frozenset[str]
    foreign_keys: tuple[tuple[tuple[str, ...], str, tuple[str, ...]], ...] = ()


def _safe_identifier(name: str) -> str:
    if not IDENTIFIER.fullmatch(name):
        raise RuntimeError("unexpected_database_identifier")
    return name


def discover_specs(connection: psycopg.Connection) -> dict[str, TableSpec]:
    rows = connection.execute(
        """
        SELECT c.table_name, c.column_name, c.data_type, c.udt_name
        FROM information_schema.columns c
        WHERE c.table_schema='public'
        ORDER BY c.table_name, c.ordinal_position
        """
    ).fetchall()
    columns: dict[str, list[str]] = {}
    json_columns: dict[str, set[str]] = {}
    jsonb_columns: dict[str, set[str]] = {}
    for table, column, data_type, udt_name in rows:
        if table in EXCLUDED_TABLES:
            continue
        columns.setdefault(table, []).append(column)
        if data_type == "json":
            json_columns.setdefault(table, set()).add(column)
        if data_type == "jsonb" or udt_name == "jsonb":
            jsonb_columns.setdefault(table, set()).add(column)

    pk_rows = connection.execute(
        """
        SELECT cls.relname, att.attname, ord.n
        FROM pg_index idx
        JOIN pg_class cls ON cls.oid=idx.indrelid
        JOIN pg_namespace ns ON ns.oid=cls.relnamespace
        JOIN unnest(idx.indkey) WITH ORDINALITY ord(attnum,n)
          ON true
        JOIN pg_attribute att ON att.attrelid=cls.oid AND att.attnum=ord.attnum
        WHERE ns.nspname='public' AND idx.indisprimary
        ORDER BY cls.relname, ord.n
        """
    ).fetchall()
    pks: dict[str, list[str]] = {}
    for table, column, _ in pk_rows:
        if table not in EXCLUDED_TABLES:
            pks.setdefault(table, []).append(column)

    fk_rows = connection.execute(
        """
        SELECT child.relname,
               parent.relname,
               array_agg(child_att.attname ORDER BY child_keys.ordinality),
               array_agg(parent_att.attname ORDER BY child_keys.ordinality)
        FROM pg_constraint con
        JOIN pg_class child ON child.oid=con.conrelid
        JOIN pg_class parent ON parent.oid=con.confrelid
        JOIN pg_namespace ns ON ns.oid=child.relnamespace
        JOIN LATERAL unnest(con.conkey) WITH ORDINALITY AS child_keys(attnum, ordinality) ON true
        JOIN LATERAL unnest(con.confkey) WITH ORDINALITY AS parent_keys(attnum, ordinality)
          ON parent_keys.ordinality = child_keys.ordinality
        JOIN pg_attribute child_att
          ON child_att.attrelid=child.oid AND child_att.attnum=child_keys.attnum
        JOIN pg_attribute parent_att
          ON parent_att.attrelid=parent.oid AND parent_att.attnum=parent_keys.attnum
        WHERE ns.nspname='public' AND con.contype='f'
        GROUP BY con.oid, child.relname, parent.relname
        """
    ).fetchall()
    parents: dict[str, set[str]] = {}
    foreign_keys: dict[str, list[tuple[tuple[str, ...], str, tuple[str, ...]]]] = {}
    for child, parent, child_columns, parent_columns in fk_rows:
        if child not in EXCLUDED_TABLES and parent not in EXCLUDED_TABLES and child != parent:
            parents.setdefault(child, set()).add(parent)
            foreign_keys.setdefault(child, []).append(
                (tuple(str(value) for value in (child_columns or ())), str(parent), tuple(str(value) for value in (parent_columns or ())))
            )

    result: dict[str, TableSpec] = {}
    for table, names in columns.items():
        if table not in pks:
            raise RuntimeError(f"table_without_primary_key:{table}")
        result[table] = TableSpec(
            table,
            tuple(names),
            tuple(pks[table]),
            frozenset(json_columns.get(table, set())),
            frozenset(jsonb_columns.get(table, set())),
            frozenset(parents.get(table, set())),
            tuple(foreign_keys.get(table, ())),
        )
    return result


def dependency_order(specs: dict[str, TableSpec]) -> list[str]:
    pending = {name: set(spec.parents) & specs.keys() for name, spec in specs.items()}
    ordered: list[str] = []
    while pending:
        ready = sorted(name for name, deps in pending.items() if not deps)
        if not ready:
            raise RuntimeError("cyclic_foreign_key_dependencies_require_manual_review")
        ordered.extend(ready)
        for name in ready:
            pending.pop(name)
        for deps in pending.values():
            deps.difference_update(ready)
    return ordered


def _plain(value: Any) -> Any:
    if isinstance(value, (Json, Jsonb)):
        return value.obj
    return value


def _value_equivalent(left: Any, right: Any) -> bool:
    """Compare values after PostgreSQL/psycopg normalization.

    PostgreSQL treats floating-point NaN values as equal for database
    uniqueness/comparison purposes, while Python's ``float('nan')`` is not
    equal to itself.  Treat two NaNs as equivalent here so a row that was
    inserted successfully is not reported as a destination conflict.
    """
    left = _plain(left)
    right = _plain(right)
    if isinstance(left, float) and isinstance(right, float):
        if math.isnan(left) and math.isnan(right):
            return True
    return left == right


def _equivalent(left: tuple[Any, ...], right: tuple[Any, ...]) -> bool:
    return len(left) == len(right) and all(
        _value_equivalent(left_value, right_value)
        for left_value, right_value in zip(left, right)
    )


def _value_fingerprint(value: Any) -> str:
    """Return a non-reversible diagnostic fingerprint for one value."""
    plain = _plain(value)
    if isinstance(plain, float) and math.isnan(plain):
        normalized = "<nan>"
    else:
        try:
            normalized = json.dumps(plain, sort_keys=True, default=str, separators=(",", ":"))
        except (TypeError, ValueError):
            normalized = repr(plain)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]


def _equivalence_mismatches(
    columns: tuple[str, ...], left: tuple[Any, ...], right: tuple[Any, ...]
) -> list[dict[str, str]]:
    return [
        {"column": column, "existing_fingerprint": _value_fingerprint(existing), "source_fingerprint": _value_fingerprint(source)}
        for column, existing, source in zip(columns, left, right)
        if not _value_equivalent(existing, source)
    ]


def _destination_conflict_details(
    target: psycopg.Connection,
    spec: TableSpec,
    values: tuple[Any, ...],
) -> dict[str, Any]:
    """Identify a real target unique conflict without returning row values."""
    try:
        rows = target.execute(
            """
            SELECT indexrelid::regclass::text,
                   indisprimary,
                   indpred IS NOT NULL,
                   array_agg(att.attname ORDER BY keys.ordinality)
            FROM pg_index idx
            JOIN pg_class rel ON rel.oid = idx.indrelid
            JOIN pg_namespace ns ON ns.oid = rel.relnamespace
            JOIN LATERAL unnest(idx.indkey) WITH ORDINALITY AS keys(attnum, ordinality) ON true
            LEFT JOIN pg_attribute att ON att.attrelid = rel.oid AND att.attnum = keys.attnum
            WHERE ns.nspname = 'public'
              AND rel.relname = %s
              AND idx.indisunique
              AND keys.attnum > 0
            GROUP BY indexrelid, indisprimary, indpred
            ORDER BY indisprimary DESC, indexrelid::regclass::text
            """,
            (spec.name,),
        ).fetchall()
        positions = {column: index for index, column in enumerate(spec.columns)}
        for index_name, is_primary, is_partial, index_columns in rows:
            columns = tuple(str(column) for column in (index_columns or ()))
            if not columns or any(column not in positions for column in columns):
                continue
            predicates = " AND ".join(
                f"{sql.Identifier(column).as_string(target)} IS NOT DISTINCT FROM %s"
                for column in columns
            )
            key_values = tuple(values[positions[column]] for column in columns)
            hit = target.execute(
                sql.SQL("SELECT 1 FROM public.{} WHERE {} LIMIT 1").format(
                    sql.Identifier(spec.name), sql.SQL(predicates)
                ),
                key_values,
            ).fetchone()
            if hit:
                return {
                    "kind": "primary_key" if is_primary else "unique_index",
                    "name": str(index_name),
                    "columns": list(columns),
                    "partial": bool(is_partial),
                }
    except Exception as exc:
        return {"kind": "diagnostic_failed", "exception_type": type(exc).__name__}
    return {"kind": "none_found"}


class DestinationConflictError(RuntimeError):
    """Sanitized conflict evidence for a row that cannot be reconciled."""

    def __init__(self, table: str, details: dict[str, Any]):
        self.table = table
        self.details = details
        super().__init__(f"destination_conflict:{table}:{json.dumps(details, sort_keys=True, separators=(",", ":"))}")


def _admin_safe_values(spec: TableSpec, values: tuple[Any, ...]) -> tuple[Any, ...]:
    if spec.name != "users" or "role" not in spec.columns or "status" not in spec.columns:
        return values
    role = values[spec.columns.index("role")]
    if role != "administrator":
        return values
    updated = list(values)
    updated[spec.columns.index("status")] = "disabled"
    return tuple(updated)


@dataclass(frozen=True)
class QuarantinePlan:
    """Source rows excluded by the explicitly approved identity quarantine."""

    blocked_keys: dict[str, frozenset[tuple[str, ...]]]
    source_user_ids: frozenset[str]
    conflict_count: int

    @property
    def record_counts(self) -> dict[str, int]:
        return {table: len(keys) for table, keys in sorted(self.blocked_keys.items()) if keys}

    def is_blocked(self, table: str, primary_key: tuple[Any, ...]) -> bool:
        return tuple(str(value) for value in primary_key) in self.blocked_keys.get(table, frozenset())


def _string_key(values: tuple[Any, ...]) -> tuple[str, ...]:
    return tuple(str(value) for value in values)


def build_quarantine_plan(
    source: psycopg.Connection,
    target: psycopg.Connection,
    specs: dict[str, TableSpec],
    order: list[str],
    *,
    approved: bool,
) -> QuarantinePlan:
    """Derive the approved single-account quarantine from target conflicts.

    This is conflict detection, not identity linking: it never matches or
    relinks by email.  A source user is excluded only when the same enforced
    users.email key already exists in the destination.  Foreign-key traversal
    then excludes every dependent source row without deleting or changing it.
    """
    if "users" not in specs:
        return QuarantinePlan({}, frozenset(), 0)
    source_rows = source.execute("SELECT id, email FROM public.users").fetchall()
    target_rows = target.execute("SELECT id, email FROM public.users").fetchall()
    destination_email_ids = {
        str(row[1]): str(row[0])
        for row in target_rows
        if row[0] is not None and row[1] is not None
    }
    source_user_ids = {
        str(row[0])
        for row in source_rows
        if row[0] is not None
        and row[1] is not None
        and str(row[1]) in destination_email_ids
        and destination_email_ids[str(row[1])] != str(row[0])
    }
    if source_user_ids and not approved:
        raise RuntimeError("approved_identity_quarantine_required")

    blocked: dict[str, set[tuple[str, ...]]] = {
        "users": {(user_id,) for user_id in source_user_ids}
    }
    for table in order:
        if table == "users" or table not in specs:
            continue
        spec = specs[table]
        if not spec.foreign_keys:
            continue
        selected_columns = list(spec.primary_key)
        for child_columns, _parent, _parent_columns in spec.foreign_keys:
            selected_columns.extend(column for column in child_columns if column not in selected_columns)
        select_sql = sql.SQL("SELECT {} FROM public.{}").format(
            sql.SQL(", ").join(map(sql.Identifier, selected_columns)),
            sql.Identifier(table),
        )
        rows = source.execute(select_sql).fetchall()
        positions = {column: index for index, column in enumerate(selected_columns)}
        for row in rows:
            child_key = _string_key(tuple(row[positions[column]] for column in spec.primary_key))
            for child_columns, parent, parent_columns in spec.foreign_keys:
                parent_keys = blocked.get(parent, set())
                if not parent_keys:
                    continue
                parent_key = _string_key(tuple(row[positions[column]] for column in child_columns))
                if parent_key in parent_keys:
                    blocked.setdefault(table, set()).add(child_key)
                    break
    return QuarantinePlan(
        {table: frozenset(keys) for table, keys in blocked.items() if keys},
        frozenset(source_user_ids),
        len(source_user_ids),
    )


def write_quarantine_manifest(plan: QuarantinePlan, source_root: Path) -> Path:
    """Persist non-row recovery evidence under the ignored protected state tree."""
    path = source_root.resolve() / ".tmp" / "phase17d" / "quarantine_manifest_v1.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "disposition": "approved_source_identity_quarantine",
        "email_linking_used": False,
        "source_user_count": len(plan.source_user_ids),
        "source_user_sha256": sorted(hashlib.sha256(value.encode("utf-8")).hexdigest() for value in plan.source_user_ids),
        "blocked_record_counts": plan.record_counts,
        "source_rows_preserved_in_source_database": True,
        "source_backup_required_for_row_recovery": True,
        "production_mutations_performed": False,
    }
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def copy_table(
    source: psycopg.Connection,
    target: psycopg.Connection,
    spec: TableSpec,
    quarantine: QuarantinePlan | None = None,
) -> int:
    table_id = sql.Identifier("public", spec.name)
    rows = source.execute(sql.SQL("SELECT {} FROM {}").format(sql.SQL(", ").join(map(sql.Identifier, spec.columns)), table_id)).fetchall()
    inserted = 0
    pk_sql = sql.SQL(" AND ").join(sql.SQL("{}=%s").format(sql.Identifier(column)) for column in spec.primary_key)
    select_sql = sql.SQL("SELECT {} FROM {} WHERE {}").format(
        sql.SQL(", ").join(map(sql.Identifier, spec.columns)), table_id, pk_sql
    )
    insert_sql = sql.SQL("INSERT INTO {} ({}) VALUES ({}) ON CONFLICT DO NOTHING").format(
        table_id,
        sql.SQL(", ").join(map(sql.Identifier, spec.columns)),
        sql.SQL(", ").join(sql.Placeholder() for _ in spec.columns),
    )
    for original in rows:
        values = _admin_safe_values(spec, tuple(original))
        if quarantine and quarantine.is_blocked(
            spec.name, tuple(values[spec.columns.index(column)] for column in spec.primary_key)
        ):
            continue
        adapted = adapt_values(spec.columns, values, spec.json_columns, spec.jsonb_columns)
        target.execute(insert_sql, adapted)
        key_values = tuple(values[spec.columns.index(column)] for column in spec.primary_key)
        existing = target.execute(select_sql, key_values).fetchone()
        if existing is None:
            details = _destination_conflict_details(target, spec, values)
            raise DestinationConflictError(spec.name, {"reason": "unique_conflict", **details})
        if not _equivalent(tuple(existing), values):
            mismatches = _equivalence_mismatches(spec.columns, tuple(existing), values)
            raise DestinationConflictError(
                spec.name,
                {
                    "reason": "equivalence_mismatch",
                    "mismatched_columns": mismatches,
                },
            )
        inserted += 1
    return inserted


def storage_metadata_columns(columns: tuple[str, ...]) -> tuple[str, ...]:
    """Return only metadata columns present in the source schema."""
    available = set(columns)
    return tuple(
        name
        for name in ("storage_uri", "content_sha256", "file_size_bytes", "content_type")
        if name in available
    )


def storage_content_type(path: str, explicit: str | None = None) -> str:
    return explicit or mimetypes.guess_type(path)[0] or "application/octet-stream"


def storage_endpoint_scope(endpoint: str) -> str:
    parts = endpoint.strip("/").split("/")
    if len(parts) >= 2 and parts[0] == "object":
        return "/object/<bucket>"
    return "/" + (parts[0] if parts and parts[0] else "unknown")


def storage_object_endpoint(bucket: str, path: str) -> str:
    return f"/object/{quote(bucket, safe='')}/{quote(path, safe='/')}"


def normalize_storage_key(storage_uri: str) -> str:
    """Convert legacy Windows paths to safe, URL-style Storage keys."""
    normalized = str(storage_uri).replace("\\", "/")
    validate_storage_path(normalized)
    return normalized


def canonical_storage_key(bucket: str, storage_uri: str) -> str:
    """Match the historical uploader while normalizing local path separators."""
    return normalize_storage_key(storage_uri)


def safe_storage_exception(error: BaseException) -> str:
    message = str(error)
    message = re.sub(r"(?i)(password|passwd|pwd|token|apikey|authorization)=?[^\s&]+", r"\1=[redacted]", message)
    message = re.sub(r"https?://[^\s]+", "[redacted-url]", message)
    return message[:240]


def safe_storage_response(status: int, body: bytes) -> str:
    """Keep useful Storage diagnostics while excluding paths and secrets."""
    text = body.decode("utf-8", errors="replace").strip()
    try:
        payload = json.loads(text)
        if isinstance(payload, dict):
            parts = []
            for key in ("statusCode", "error", "code", "message"):
                value = payload.get(key)
                if value not in (None, ""):
                    parts.append(f"{key}={value}")
            text = ";".join(parts) or "json_object"
    except (TypeError, ValueError):
        pass
    text = re.sub(r"(?i)(password|passwd|pwd|token|apikey|authorization)=?[^\s&;]+", r"\1=[redacted]", text)
    text = re.sub(r"https?://[^\s]+", "[redacted-url]", text)
    text = re.sub(r"(?i)(/object/)[^\s;]+", r"\1[redacted]", text)
    return f"http_{status}:" + (text[:240] if text else "empty_response")


def storage_object_missing(status: int, body: bytes) -> bool:
    """Recognize both REST representations of a missing Storage object."""
    if status == 404:
        return True
    try:
        payload = json.loads(body.decode("utf-8", errors="replace"))
    except (TypeError, ValueError, UnicodeDecodeError):
        return False
    if not isinstance(payload, dict):
        return False
    return (
        str(payload.get("statusCode", "")) == "404"
        and str(payload.get("code", "")) == "NoSuchKey"
        and str(payload.get("error", "")) == "not_found"
    )


def validate_storage_path(path: str) -> None:
    candidate = path
    if not candidate or candidate.startswith("/") or "\x00" in candidate:
        raise RuntimeError("storage_invalid_object_path")
    if "\\" in candidate:
        raise RuntimeError("storage_invalid_object_path")
    pieces = candidate.split("/")
    if any(piece in {"", ".", ".."} for piece in pieces):
        raise RuntimeError("storage_invalid_object_path")


class StorageTransfer:
    def __init__(self, target_values: dict[str, str], source_root: Path, max_bytes: int = 50 * 1024 * 1024):
        self.base = required(target_values, "SUPABASE_URL").rstrip("/") + "/storage/v1"
        self.key = required(target_values, "SUPABASE_STORAGE_SERVER_KEY")
        self.source_root = source_root.resolve()
        self.max_bytes = max_bytes
        self.created: list[tuple[str, str]] = []

    def source_file(self, bucket: str, path: str) -> Path:
        """Resolve legacy local paths without treating remote names as roots."""
        candidates = [self.source_root / Path(path)]
        if bucket == "resumes":
            candidates.append(self.source_root / ".data" / "resumes" / Path(path))
        elif bucket == "reports":
            candidates.append(self.source_root / ".data" / "reports" / Path(path).name)
        for candidate in candidates:
            resolved = candidate.resolve()
            if self.source_root in resolved.parents and resolved.is_file():
                return resolved
        # Return the first safe candidate so the caller reports a preserved
        # missing-source reference rather than probing an arbitrary path.
        return candidates[0].resolve()

    def request(self, method: str, endpoint: str, body: bytes | None = None, content_type: str | None = None) -> tuple[int, bytes]:
        headers = {"apikey": self.key, "Authorization": f"Bearer {self.key}"}
        if content_type:
            headers["Content-Type"] = content_type
        request = Request(self.base + endpoint, data=body, headers=headers, method=method)
        try:
            with urlopen(request, timeout=30) as response:
                return response.status, response.read()
        except Exception as exc:
            status = getattr(exc, "code", None)
            if status is not None:
                return int(status), getattr(exc, "read", lambda: b"")()
            raise RuntimeError(
                "storage_request_failed:"
                f"method={method}:endpoint_scope={storage_endpoint_scope(endpoint)}:"
                f"exception_type={type(exc).__name__}:safe_error={safe_storage_exception(exc)}"
            ) from exc

    def upload_if_available(self, bucket: str, path: str, expected_sha256: str | None, expected_size: int | None, content_type: str) -> str:
        # The database contains legacy Windows filesystem paths. Keep the raw
        # value for local source resolution, but use one normalized key for
        # every remote Storage request.
        object_key = canonical_storage_key(bucket, path)
        candidate = self.source_file(bucket, path)
        if self.source_root not in candidate.parents and candidate != self.source_root:
            raise RuntimeError("storage_source_path_outside_root")
        if not candidate.is_file():
            return "missing_source_preserved_in_database"
        content = candidate.read_bytes()
        if len(content) > self.max_bytes:
            raise RuntimeError("storage_object_exceeds_capacity")
        digest = hashlib.sha256(content).hexdigest()
        if expected_size is not None and len(content) != expected_size:
            raise RuntimeError("storage_source_size_mismatch")
        if expected_sha256 and digest != expected_sha256:
            raise RuntimeError("storage_source_checksum_mismatch")
        object_endpoint = storage_object_endpoint(bucket, object_key)
        status, existing = self.request("GET", object_endpoint)
        if status == 200:
            if existing != content:
                raise RuntimeError("storage_destination_conflict")
            return "already_verified"
        if not storage_object_missing(status, existing):
            raise RuntimeError(f"storage_existing_object_probe_failed:{safe_storage_response(status, existing)}")
        status, response = self.request("POST", object_endpoint, content, content_type)
        if status not in {200, 201}:
            if status == 409:
                follow_status, follow_body = self.request("GET", object_endpoint)
                if follow_status == 200:
                    if follow_body == content:
                        return "already_verified_after_conflict"
                    raise RuntimeError("storage_destination_conflict")
            raise RuntimeError(f"storage_upload_failed:{safe_storage_response(status, response)}")
        # Track immediately after a confirmed POST. If verification fails, the
        # rollback can remove this run's object; pre-existing objects are never
        # added to this list.
        self.created.append((bucket, object_key))
        status, downloaded = self.request("GET", object_endpoint)
        if status != 200 or hashlib.sha256(downloaded).hexdigest() != digest:
            raise RuntimeError(f"storage_upload_checksum_failed:{safe_storage_response(status, downloaded)}")
        return "uploaded_verified"

    def rollback(self) -> bool:
        success = True
        for bucket, path in reversed(self.created):
            status, _ = self.request("DELETE", f"/object/{bucket}", json.dumps({"prefixes": [path]}).encode(), "application/json")
            success = success and status in {200, 204}
        return success


def execute(
    source_values: dict[str, str],
    target_values: dict[str, str],
    source_root: Path,
    include_storage: bool,
    *,
    quarantine_approved: bool = False,
) -> dict[str, Any]:
    source = connect(source_values, read_only=True)
    target = connect(target_values)
    storage = StorageTransfer(target_values, source_root) if include_storage else None
    result: dict[str, Any] = {
        "production_mutations_performed": True,
        "tables": {},
        "storage": {"enabled": include_storage, "objects": {}},
    }
    try:
        specs = discover_specs(source)
        order = dependency_order(specs)
        quarantine = build_quarantine_plan(
            source,
            target,
            specs,
            order,
            approved=quarantine_approved,
        )
        quarantine_manifest = write_quarantine_manifest(quarantine, source_root)
        result["quarantine"] = {
            "approved": quarantine_approved,
            "source_user_count": len(quarantine.source_user_ids),
            "blocked_record_counts": quarantine.record_counts,
            "manifest_path": str(quarantine_manifest),
            "email_linking_used": False,
        }
        source_user_count = int(source.execute("SELECT count(*) FROM public.users").fetchone()[0])
        target_user_count_before = int(target.execute("SELECT count(*) FROM public.users").fetchone()[0])
        source_user_ids_all = {
            str(row[0]) for row in source.execute("SELECT id FROM public.users").fetchall()
        }
        target_user_ids = {
            str(row[0]) for row in target.execute("SELECT id FROM public.users").fetchall()
        }
        new_source_user_count = len(source_user_ids_all - target_user_ids)
        result["inventory"] = {
            "source_user_count": source_user_count,
            "target_user_count_before": target_user_count_before,
            "eligible_source_user_count": source_user_count - len(quarantine.source_user_ids),
            "new_source_user_count": new_source_user_count,
            "expected_final_user_count": target_user_count_before + new_source_user_count - len(quarantine.source_user_ids),
        }
        # The conflict scan and inventory queries start an implicit psycopg
        # transaction. End it before opening the write transaction; otherwise
        # psycopg creates a nested savepoint and closing the connection can
        # roll back the outer transaction, making a successful copy appear
        # empty to the verification connection.
        target.commit()
        if storage:
            for table, bucket in (("resumes", "resumes"), ("reports", "reports")):
                if table not in specs:
                    continue
                columns = specs[table].columns
                if "storage_uri" not in columns:
                    continue
                metadata = storage_metadata_columns(columns)
                selected_sql = sql.SQL(", ").join(
                    list(map(sql.Identifier, specs[table].primary_key)) + list(map(sql.Identifier, metadata))
                )
                seen: dict[str, str] = {}
                for row in source.execute(
                    sql.SQL("SELECT {} FROM public.{}").format(selected_sql, sql.Identifier(table))
                ).fetchall():
                    primary_size = len(specs[table].primary_key)
                    primary_values = tuple(row[:primary_size])
                    if quarantine.is_blocked(table, primary_values):
                        continue
                    values = dict(zip(metadata, row[primary_size:]))
                    if values.get("storage_uri"):
                        path = str(values["storage_uri"])
                        expected_digest = values.get("content_sha256")
                        previous_digest = seen.get(path)
                        if previous_digest is not None and previous_digest != expected_digest:
                            raise RuntimeError("storage_manifest_conflicting_duplicate_path")
                        seen[path] = expected_digest or ""
                        status = storage.upload_if_available(
                            bucket,
                            path,
                            expected_digest,
                            values.get("file_size_bytes"),
                            storage_content_type(path, values.get("content_type")),
                        )
                        bucket_result = result["storage"]["objects"].setdefault(
                            table, {"uploaded_verified": 0, "already_verified": 0, "missing_source": 0}
                        )
                        if status.startswith("already_verified"):
                            bucket_result["already_verified"] += 1
                        elif status == "missing_source_preserved_in_database":
                            bucket_result["missing_source"] += 1
                        elif status == "uploaded_verified":
                            bucket_result["uploaded_verified"] += 1
        with target.transaction():
            for table in order:
                result["tables"][table] = copy_table(source, target, specs[table], quarantine)
        target_user_count_after = int(target.execute("SELECT count(*) FROM public.users").fetchone()[0])
        result["inventory"]["target_user_count_after"] = target_user_count_after
        if target_user_count_after != result["inventory"]["expected_final_user_count"]:
            raise RuntimeError("quarantine_aware_user_count_mismatch")
        result["administrator_activation"] = "imported_as_disabled"
        result["excluded_tables"] = sorted(EXCLUDED_TABLES)
        return result
    except Exception:
        if storage:
            storage.rollback()
        raise
    finally:
        source.close()
        target.close()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-env", type=Path, required=True)
    parser.add_argument("--target-env", type=Path, required=True)
    parser.add_argument("--supplemental-target-env", type=Path)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--project-ref", required=True)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--confirm-project", action="store_true")
    parser.add_argument("--confirm-database", action="store_true")
    parser.add_argument("--confirm-no-auth-mutations", action="store_true")
    parser.add_argument("--preflight", action="store_true")
    parser.add_argument("--include-storage", action="store_true")
    parser.add_argument(
        "--approve-quarantine",
        action="store_true",
        help="Apply the explicitly approved single-source-account quarantine when an enforced destination conflict is found.",
    )
    args = parser.parse_args()
    source_values = load_env(args.source_env)
    target_values = load_env(args.target_env)
    if args.supplemental_target_env:
        supplemental = load_env(args.supplemental_target_env)
        target_values = merge_missing_env_values(target_values, supplemental)
    # Phase 17C's protected production file intentionally stores the
    # migration connection as SUPABASE_ADMIN_DATABASE_URI. Normalize it only
    # in memory; never rewrite or print the protected file.
    if not target_values.get("DATABASE_URL", "").strip() and target_values.get("SUPABASE_ADMIN_DATABASE_URI", "").strip():
        target_values["DATABASE_URL"] = target_values["SUPABASE_ADMIN_DATABASE_URI"]
    if not target_values.get("SUPABASE_PROJECT_REF", "").strip():
        target_values["SUPABASE_PROJECT_REF"] = args.project_ref
    if args.project_ref != PRODUCTION_REF or target_values.get("SUPABASE_PROJECT_REF") != PRODUCTION_REF:
        raise RuntimeError("production_project_reference_mismatch")
    database_url(source_values)
    database_url(target_values)
    if args.preflight:
        if not target_is_production(target_values):
            raise RuntimeError("target_is_not_verified_production")
        source = connect(source_values, read_only=True)
        target = connect(target_values, read_only=True)
        try:
            source_row = source.execute("SELECT current_database(), current_user, current_setting('transaction_read_only')").fetchone()
            target_row = target.execute("SELECT current_database(), current_user, current_setting('transaction_read_only')").fetchone()
            if not source_row or not target_row or str(source_row[2]).lower() != "on" or str(target_row[2]).lower() != "on":
                raise RuntimeError("read_only_transaction_not_enforced")
            print("phase17d_migration_preflight_status=passed")
            print("source_database_identity=validated")
            print("production_database_identity=validated")
            print("tls_and_credentials=validated_without_printing")
            print("production_mutations_performed=false")
            return 0
        finally:
            source.close()
            target.close()
    if not args.execute:
        print("phase17d_migration_status=plan_only")
        print("production_mutations_performed=false")
        print("excluded_tables=alembic_version,email_auth_tokens,refresh_sessions")
        return 0
    if not (args.confirm_project and args.confirm_database and args.confirm_no_auth_mutations):
        raise RuntimeError("explicit_production_confirmations_required")
    if os.environ.get("ALLOW_PRODUCTION_MIGRATION", "").lower() != "true":
        raise RuntimeError("ALLOW_PRODUCTION_MIGRATION=true_required")
    if not target_is_production(target_values):
        raise RuntimeError("target_is_not_verified_production")
    result = execute(
        source_values,
        target_values,
        args.source_root,
        args.include_storage,
        quarantine_approved=args.approve_quarantine,
    )
    print(
        json.dumps(
            {
                "status": "completed",
                "tables": len(result["tables"]),
                "storage_enabled": args.include_storage,
                "quarantine_source_users": result.get("quarantine", {}).get("source_user_count", 0),
                "eligible_source_users": result.get("inventory", {}).get("eligible_source_user_count"),
                "expected_final_users": result.get("inventory", {}).get("expected_final_user_count"),
                "production_mutations_performed": True,
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"phase17d_migration_status=blocked:{type(exc).__name__}:{exc}")
        raise SystemExit(2)
