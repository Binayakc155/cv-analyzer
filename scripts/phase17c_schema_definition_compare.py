"""Compare two PostgreSQL schema-only dumps without reading database rows.

The Phase 17C compatibility runner intentionally retains both schema dumps,
but protected host ACLs may make them readable only by the authorized Windows
account.  This utility is host-side and reports object-level differences,
separating dump formatting from actual definition changes.  It never connects
to a database and never records credentials or data rows.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable


DEFAULT_SOURCE = Path(".tmp/phase17c1-backup/20261217044854/local_public/public_schema.sql")
DEFAULT_RESTORED = Path(".tmp/phase17c1-pg19-to-pg17/20261217051808/restored_public_schema.sql")
DEFAULT_REPORT = Path("reports/phase17c_schema_definition_comparison_v1.json")


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest().upper()


def remove_dump_noise(sql: str) -> str:
    kept: list[str] = []
    for raw in sql.splitlines():
        line = raw.strip()
        if not line or line.startswith("--"):
            continue
        # PostgreSQL 17/19 schema dumps can include randomized pg_dump
        # session guards. They are psql meta-commands, not schema objects,
        # and must be removed as whole standalone lines before SQL parsing.
        # Keep CREATE SCHEMA public as a normal SQL statement.
        if re.match(r"^\\(?:restrict|unrestrict)(?:\s+\S+)?$", line, re.I):
            continue
        # Be tolerant of a protected-file read/export that concatenated a
        # guard with the adjacent SQL line. The guard is still a psql
        # meta-command; retain the SQL statement after removing only the
        # guard token. This preserves CREATE SCHEMA public.
        line = re.sub(r"^\\(?:restrict|unrestrict)\s+\S+\s*", "", line, flags=re.I)
        line = re.sub(r"\s*\\(?:restrict|unrestrict)\s+\S+\s*$", "", line, flags=re.I)
        if not line:
            continue
        if re.match(r"^(SET|SELECT\s+pg_catalog\.set_config|\\connect)\b", line, re.I):
            continue
        kept.append(line)
    return "\n".join(kept)


def split_sql_statements(sql: str) -> list[str]:
    """Split dump SQL while respecting quoted strings and dollar bodies."""
    statements: list[str] = []
    start = 0
    index = 0
    quote: str | None = None
    dollar_tag: str | None = None
    line_comment = False
    while index < len(sql):
        char = sql[index]
        next_char = sql[index + 1] if index + 1 < len(sql) else ""
        if line_comment:
            if char == "\n":
                line_comment = False
            index += 1
            continue
        if not quote and not dollar_tag and char == "-" and next_char == "-":
            line_comment = True
            index += 2
            continue
        if dollar_tag:
            if sql.startswith(dollar_tag, index):
                index += len(dollar_tag)
                dollar_tag = None
                continue
            index += 1
            continue
        if quote:
            if char == quote:
                if quote == "'" and next_char == "'":
                    index += 2
                    continue
                quote = None
            elif char == "\\" and quote == "'":
                index += 2
                continue
            index += 1
            continue
        if char in ("'", '"'):
            quote = char
            index += 1
            continue
        if char == "$":
            match = re.match(r"\$[A-Za-z_][A-Za-z0-9_]*\$|\$\$", sql[index:])
            if match:
                dollar_tag = match.group(0)
                index += len(dollar_tag)
                continue
        if char == ";":
            statement = sql[start:index].strip()
            if statement:
                statements.append(statement)
            start = index + 1
        index += 1
    tail = sql[start:].strip()
    if tail:
        statements.append(tail)
    return statements


def normalize_statement(statement: str) -> str:
    cleaned = re.sub(r"\s+", " ", statement).strip().lower()
    return cleaned


def classify(statement: str) -> tuple[str, str]:
    patterns: Iterable[tuple[str, str]] = (
        (r"^create schema(?: if not exists)?\s+([^ ]+)", "schema"),
        (r"^create table(?: if not exists)?\s+([^ (]+)", "table"),
        (r"^create sequence(?: if not exists)?\s+([^ ;]+)", "sequence"),
        (r"^create type(?: if not exists)?\s+([^ (]+)", "type"),
        (r"^create(?: or replace)? function\s+([^ (]+)", "function"),
        (r"^create\s+(?:unique\s+)?index(?: if not exists)?\s+([^ ]+)", "index"),
        (r"^create trigger\s+([^ ]+)", "trigger"),
        (r"^create policy\s+([^ ]+)", "policy"),
        (r"^alter table(?: only)?\s+([^ ]+)\s+add constraint\s+([^ ]+)", "constraint"),
        (r"^alter table(?: only)?\s+([^ ]+)\s+(enable|disable) row level security", "rls"),
        (r"^alter table(?: only)?\s+([^ ]+)\s+force row level security", "rls"),
        (r"^grant\s+.*?\s+on\s+(?:table|sequence|function)\s+([^ ]+)", "grant"),
        (r"^revoke\s+.*?\s+on\s+(?:table|sequence|function)\s+([^ ]+)", "revoke"),
    )
    for pattern, category in patterns:
        match = re.match(pattern, statement, re.I)
        if match:
            return category, ":".join(part.strip('"') for part in match.groups())
    return "other", sha256_text(statement)


def object_manifest(path: Path) -> tuple[list[str], dict[str, list[str]]]:
    sql = remove_dump_noise(path.read_text(encoding="utf-8"))
    statements = [normalize_statement(item) for item in split_sql_statements(sql)]
    statements = [item for item in statements if item]
    manifest: dict[str, list[str]] = defaultdict(list)
    for statement in statements:
        category, key = classify(statement)
        manifest[f"{category}:{key}"].append(statement)
    for values in manifest.values():
        values.sort()
    return statements, dict(manifest)


def compare(source: Path, restored: Path) -> dict[str, object]:
    source_statements, source_manifest = object_manifest(source)
    restored_statements, restored_manifest = object_manifest(restored)
    source_keys = set(source_manifest)
    restored_keys = set(restored_manifest)
    shared = source_keys & restored_keys
    differences: list[dict[str, object]] = []
    for key in sorted(source_keys | restored_keys):
        left = source_manifest.get(key, [])
        right = restored_manifest.get(key, [])
        if left != right:
            differences.append(
                {
                    "object": key,
                    "source_present": bool(left),
                    "restored_present": bool(right),
                    "source_sha256": sha256_text("\n".join(left)) if left else None,
                    "restored_sha256": sha256_text("\n".join(right)) if right else None,
                    "source_definition": left,
                    "restored_definition": right,
                }
            )
    source_ordered = "\n".join(sorted(source_statements))
    restored_ordered = "\n".join(sorted(restored_statements))
    source_hash = sha256_text(source_ordered)
    restored_hash = sha256_text(restored_ordered)
    semantic_match = not differences
    explicit_index_count = sum(key.startswith("index:") for key in source_manifest)
    constraint_backed_index_count = sum(
        1
        for statement in source_statements
        if re.match(r"^alter table(?: only)?\s+", statement)
        and re.search(r"\b(primary key|unique)\b", statement)
    )
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": {"path": str(source), "statement_count": len(source_statements), "raw_normalized_sha256": source_hash},
        "restored": {"path": str(restored), "statement_count": len(restored_statements), "raw_normalized_sha256": restored_hash},
        "object_counts": {
            "source": dict(sorted(Counter(key.split(":", 1)[0] for key in source_keys).items())),
            "restored": dict(sorted(Counter(key.split(":", 1)[0] for key in restored_keys).items())),
        },
        "index_accounting": {
            "explicit_create_index_statements": explicit_index_count,
            "constraint_backed_index_statements_estimate": constraint_backed_index_count,
            "catalog_index_count_is_not_inferred_from_dump": True,
            "explanation": "pg_class relkind=i counts indexes backing primary-key/unique constraints in addition to explicit CREATE INDEX statements; the schema dump categorizes only explicit CREATE INDEX statements.",
        },
        "shared_object_count": len(shared),
        "missing_from_restored": sorted(source_keys - restored_keys),
        "extra_in_restored": sorted(restored_keys - source_keys),
        "definition_differences": differences,
        "raw_hash_match": source_hash == restored_hash,
        "semantic_definition_match": semantic_match,
        "formatting_only_difference": source_hash != restored_hash and semantic_match,
        "status": "passed" if semantic_match else "definition_mismatch",
        "credentials_or_rows_recorded": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Compare protected PostgreSQL schema-only dumps")
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--restored", type=Path, default=DEFAULT_RESTORED)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    args = parser.parse_args()
    try:
        source_readable = args.source.is_file()
        restored_readable = args.restored.is_file()
    except OSError:
        print("schema_compare_status=blocked_acl_or_unreadable_input")
        return 2
    if not source_readable or not restored_readable:
        print("schema_compare_status=blocked_missing_or_unreadable_input")
        return 2
    try:
        result = compare(args.source, args.restored)
    except OSError:
        print("schema_compare_status=blocked_acl_or_unreadable_input")
        return 2
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"schema_compare_status={result['status']}")
    print(f"report={args.report}")
    print(f"raw_hash_match={str(result['raw_hash_match']).lower()}")
    print(f"semantic_definition_match={str(result['semantic_definition_match']).lower()}")
    print(f"definition_difference_count={len(result['definition_differences'])}")
    return 0 if result["semantic_definition_match"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
