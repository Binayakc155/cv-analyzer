"""Read-only Phase 17D production conflict scan.

The scan compares primary-key and unique-key intersections between the local
source and the original Supabase PostgreSQL database.  Values are held only
in memory for comparison and are never printed or written to the report.
Both connections are forced read-only and the target project reference and
TLS verification are checked before any query is issued.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REPORT = PROJECT_ROOT / "reports" / "phase17d_production_conflict_scan_v1.json"
EXPECTED_PROJECT_REF = "webmgxidfqqiviconzhg"
# These identifiers are used only for an in-memory comparison with the
# previously verified candidate rebind evidence.  They are never written to
# the report or printed.
KNOWN_REPAIRED_APPLICATION_USER_ID = "06545680-0f1f-44c5-a569-311f19838cf0"
KNOWN_REPAIRED_PROVIDER_SUBJECT = "7865908a-1245-4c48-a693-67b3cb765575"
sys.path.insert(0, str(PROJECT_ROOT))

from scripts.phase17c_final_readiness import (
    auth_admin_users,
    connect_read_only,
    load_env,
    parse_pg_uri,
    production_connection_config,
    required,
)
from scripts.phase17d_prepare_manifest import require_local_settings


def quote_identifier(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def normalized_key_value(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, (bytes, bytearray, memoryview)):
        return bytes(value).hex()
    return str(value)


def fingerprint(value: Any) -> str:
    return hashlib.sha256(str(value).encode("utf-8")).hexdigest()


def normalized_email(value: Any) -> str:
    return str(value or "").strip().casefold()


def table_names(connection) -> set[str]:
    rows = connection.execute(
        """
        SELECT c.relname
        FROM pg_class c
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'public' AND c.relkind IN ('r', 'p')
        ORDER BY c.relname
        """
    ).fetchall()
    return {str(row[0]) for row in rows}


def key_constraints(connection, table_name: str) -> list[dict[str, Any]]:
    rows = connection.execute(
        """
        SELECT c.conname, c.contype,
               array_agg(a.attname ORDER BY cols.ordinality) AS columns
        FROM pg_constraint c
        JOIN pg_class rel ON rel.oid = c.conrelid
        JOIN pg_namespace ns ON ns.oid = rel.relnamespace
        JOIN LATERAL unnest(c.conkey) WITH ORDINALITY AS cols(attnum, ordinality) ON TRUE
        JOIN pg_attribute a ON a.attrelid = rel.oid AND a.attnum = cols.attnum
        WHERE ns.nspname = 'public'
          AND rel.relname = %s
          AND c.contype IN ('p', 'u')
        GROUP BY c.oid, c.conname, c.contype
        ORDER BY c.conname
        """,
        (table_name,),
    ).fetchall()
    return [
        {
            "name": str(row[0]),
            "type": "primary_key" if row[1] == "p" else "unique",
            "columns": [str(column) for column in (row[2] or [])],
        }
        for row in rows
    ]


def unique_indexes(connection, table_name: str) -> list[dict[str, Any]]:
    """Return every enforced non-primary unique index from pg_index.

    Unique constraints are reported separately through pg_constraint.  This
    catalog query also captures standalone unique indexes, composite keys,
    partial predicates, and expression indexes that SQLAlchemy's inspector
    does not reliably expose as unique constraints.
    """
    rows = connection.execute(
        """
        SELECT idx.relname,
               i.indisprimary,
               i.indpred IS NOT NULL,
               i.indexprs IS NOT NULL,
               pg_get_indexdef(idx.oid),
               pg_get_expr(i.indpred, i.indrelid),
               COALESCE(array_agg(a.attname ORDER BY keys.ordinality)
                        FILTER (WHERE a.attname IS NOT NULL), ARRAY[]::text[])
        FROM pg_index i
        JOIN pg_class idx ON idx.oid = i.indexrelid
        JOIN pg_class rel ON rel.oid = i.indrelid
        JOIN pg_namespace ns ON ns.oid = rel.relnamespace
        LEFT JOIN LATERAL unnest(i.indkey) WITH ORDINALITY AS keys(attnum, ordinality)
          ON TRUE
        LEFT JOIN pg_attribute a
          ON a.attrelid = rel.oid AND a.attnum = keys.attnum
        WHERE ns.nspname = 'public'
          AND rel.relname = %s
          AND i.indisunique
          AND i.indisvalid
          AND i.indisready
          AND i.indislive
          AND keys.ordinality <= i.indnkeyatts
        GROUP BY idx.oid, i.indisprimary, i.indpred, i.indrelid, i.indexprs
        ORDER BY idx.relname
        """,
        (table_name,),
    ).fetchall()
    return [
        {
            "name": str(row[0]),
            "primary": bool(row[1]),
            "partial": bool(row[2]),
            "expression": bool(row[3]),
            "definition": str(row[4]),
            "predicate": str(row[5]) if row[5] else None,
            "columns": [str(column) for column in (row[6] or [])],
        }
        for row in rows
        if not row[1]
    ]


def constraint_keys(connection, table_name: str, columns: list[str], *, skip_nulls: bool) -> set[tuple[Any, ...]]:
    selected = ", ".join(quote_identifier(column) for column in columns)
    table = quote_identifier(table_name)
    result: set[tuple[Any, ...]] = set()
    with connection.cursor() as cursor:
        cursor.execute(f"SELECT {selected} FROM public.{table}")
        for row in cursor.fetchall():
            values = tuple(normalized_key_value(value) for value in row)
            if skip_nulls and any(value is None for value in values):
                continue
            result.add(values)
    return result


def index_keys(connection, table_name: str, index: dict[str, Any]) -> set[tuple[Any, ...]]:
    """Read ordinary-column unique-index keys without exposing values.

    Expression indexes are intentionally cataloged but not evaluated: doing
    so generically would require executing arbitrary index expressions.  They
    remain a manual/definition-only review item unless a table-specific
    adapter is approved.
    """
    if index["expression"] or not index["columns"]:
        return set()
    selected = ", ".join(quote_identifier(column) for column in index["columns"])
    table = quote_identifier(table_name)
    predicate = f" WHERE {index['predicate']}" if index["partial"] and index["predicate"] else ""
    result: set[tuple[Any, ...]] = set()
    with connection.cursor() as cursor:
        cursor.execute(f"SELECT {selected} FROM public.{table}{predicate}")
        for row in cursor.fetchall():
            values = tuple(normalized_key_value(value) for value in row)
            if any(value is None for value in values):
                continue
            result.add(values)
    return result


def compare_unique_indexes(source, destination, table_name: str) -> dict[str, Any]:
    source_indexes = unique_indexes(source, table_name)
    destination_indexes = unique_indexes(destination, table_name)
    source_columns = set(
        str(row[0])
        for row in source.execute(
            """
            SELECT column_name FROM information_schema.columns
            WHERE table_schema='public' AND table_name=%s
            """,
            (table_name,),
        ).fetchall()
    )
    destination_columns = set(
        str(row[0])
        for row in destination.execute(
            """
            SELECT column_name FROM information_schema.columns
            WHERE table_schema='public' AND table_name=%s
            """,
            (table_name,),
        ).fetchall()
    )
    entries: list[dict[str, Any]] = []
    overlap_count = 0
    for side, indexes, other_columns, connection in (
        ("source", source_indexes, source_columns, source),
        ("destination", destination_indexes, destination_columns, destination),
    ):
        for index in indexes:
            comparable = not index["expression"] and bool(index["columns"]) and set(index["columns"]) <= other_columns
            entry: dict[str, Any] = {
                "side": side,
                "name": index["name"],
                "columns": index["columns"],
                "partial": index["partial"],
                "expression": index["expression"],
                "predicate_present": bool(index["predicate"]),
                "definition": index["definition"],
                "values_recorded": False,
                "comparison_mode": "ordinary_columns" if comparable else "definition_only",
            }
            if comparable:
                source_match = next(
                    (
                        candidate
                        for candidate in source_indexes
                        if candidate["columns"] == index["columns"]
                        and candidate["partial"] == index["partial"]
                        and candidate["predicate"] == index["predicate"]
                        and not candidate["expression"]
                    ),
                    None,
                )
                destination_match = next(
                    (
                        candidate
                        for candidate in destination_indexes
                        if candidate["columns"] == index["columns"]
                        and candidate["partial"] == index["partial"]
                        and candidate["predicate"] == index["predicate"]
                        and not candidate["expression"]
                    ),
                    None,
                )
                if source_match and destination_match:
                    source_keys = index_keys(source, table_name, source_match)
                    destination_keys = index_keys(destination, table_name, destination_match)
                    overlap = len(source_keys & destination_keys)
                    # Count a shared logical index once, using the
                    # destination-side catalog entry as the canonical entry.
                    if side == "destination":
                        overlap_count += overlap
                    entry.update(
                        {
                            "source_index_present": True,
                            "destination_index_present": True,
                            "source_key_count": len(source_keys),
                            "destination_key_count": len(destination_keys),
                            "overlap_count": overlap,
                        }
                    )
                elif side == "destination":
                    source_key_index = dict(index)
                    source_keys = index_keys(source, table_name, source_key_index)
                    destination_keys = index_keys(destination, table_name, index)
                    overlap = len(source_keys & destination_keys)
                    overlap_count += overlap
                    entry.update(
                        {
                            "source_index_present": False,
                            "destination_index_present": True,
                            "source_key_count": len(source_keys),
                            "destination_key_count": len(destination_keys),
                            "overlap_count": overlap,
                        }
                    )
                elif side == "source":
                    source_keys = index_keys(source, table_name, index)
                    destination_keys = index_keys(destination, table_name, index)
                    overlap = len(source_keys & destination_keys)
                    overlap_count += overlap
                    entry.update(
                        {
                            "source_index_present": True,
                            "destination_index_present": False,
                            "source_key_count": len(source_keys),
                            "destination_key_count": len(destination_keys),
                            "overlap_count": overlap,
                        }
                    )
            entries.append(entry)
    return {
        "source_index_count": len(source_indexes),
        "destination_index_count": len(destination_indexes),
        "definition_results": entries,
        "overlap_count": overlap_count,
        "values_recorded": False,
    }


def users_by_email(connection) -> dict[str, dict[str, Any]]:
    rows = connection.execute(
        "SELECT id::text, email, role::text, status::text FROM public.users WHERE email IS NOT NULL"
    ).fetchall()
    result: dict[str, dict[str, Any]] = {}
    for user_id, email, role, status in rows:
        key = normalized_email(email)
        if key:
            result[key] = {"id": str(user_id), "role": str(role), "status": str(status)}
    return result


def identity_links_for_user(connection, user_id: str) -> list[dict[str, Any]]:
    rows = connection.execute(
        """
        SELECT provider, provider_subject, provider_email, email_verified_at IS NOT NULL
        FROM public.supabase_identity_links
        WHERE application_user_id = %s
        ORDER BY provider, provider_subject
        """,
        (user_id,),
    ).fetchall()
    return [
        {
            "provider": str(row[0]),
            "subject": str(row[1]),
            "provider_email": normalized_email(row[2]),
            "email_verified": bool(row[3]),
        }
        for row in rows
    ]


def reference_count(connection, table_name: str, column_name: str, values: list[str]) -> int:
    if not values:
        return 0
    placeholders = ", ".join(["%s"] * len(values))
    query = f"SELECT count(*) FROM public.{quote_identifier(table_name)} WHERE {quote_identifier(column_name)} IN ({placeholders})"
    row = connection.execute(query, tuple(values)).fetchone()
    return int(row[0] or 0) if row else 0


def dependent_inventory(connection, user_id: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    candidate_rows = connection.execute(
        "SELECT id::text FROM public.candidate_profiles WHERE user_id=%s", (user_id,)
    ).fetchall()
    employer_rows = connection.execute(
        "SELECT id::text FROM public.employer_profiles WHERE user_id=%s", (user_id,)
    ).fetchall()
    candidate_ids = [str(row[0]) for row in candidate_rows]
    employer_ids = [str(row[0]) for row in employer_rows]
    counts["candidate_profiles"] = len(candidate_ids)
    counts["employer_profiles"] = len(employer_ids)
    counts["resumes"] = reference_count(connection, "resumes", "candidate_id", candidate_ids)
    counts["applications"] = reference_count(connection, "applications", "candidate_id", candidate_ids)
    counts["reports"] = reference_count(connection, "reports", "owner_user_id", [user_id])
    counts["audit_logs"] = reference_count(connection, "audit_logs", "actor_user_id", [user_id])
    counts["resume_extractions"] = 0
    counts["resume_skills"] = 0
    counts["ranking_results"] = 0
    counts["ranking_runs"] = 0
    counts["match_results"] = 0
    counts["anomaly_results"] = 0
    counts["job_recommendations"] = 0
    counts["skill_gap_results"] = 0
    counts["skill_gap_confirmations"] = 0
    counts["learning_roadmaps"] = 0
    if candidate_ids:
        resume_rows = connection.execute(
            "SELECT id::text FROM public.resumes WHERE candidate_id IN (%s)" % ",".join(["%s"] * len(candidate_ids)),
            tuple(candidate_ids),
        ).fetchall()
        resume_ids = [str(row[0]) for row in resume_rows]
    else:
        resume_ids = []
    counts["resume_extractions"] = reference_count(connection, "resume_extractions", "resume_id", resume_ids)
    counts["resume_skills"] = reference_count(connection, "resume_skills", "resume_id", resume_ids)
    for table_name in ("match_results", "anomaly_results", "job_recommendations", "skill_gap_results"):
        counts[table_name] = reference_count(connection, table_name, "resume_id", resume_ids)
    for table_name in ("ranking_results",):
        counts[table_name] = reference_count(connection, table_name, "candidate_id", candidate_ids)
    application_rows = connection.execute(
        "SELECT id::text FROM public.applications WHERE candidate_id IN (%s)" % ",".join(["%s"] * len(candidate_ids)),
        tuple(candidate_ids),
    ).fetchall() if candidate_ids else []
    application_ids = [str(row[0]) for row in application_rows]
    for table_name in ("match_results", "anomaly_results", "ranking_results"):
        counts[table_name] = max(
            counts[table_name], reference_count(connection, table_name, "application_id", application_ids)
        )
    skill_gap_rows = connection.execute(
        "SELECT id::text FROM public.skill_gap_results WHERE candidate_id IN (%s)"
        % ",".join(["%s"] * len(candidate_ids)),
        tuple(candidate_ids),
    ).fetchall() if candidate_ids else []
    skill_gap_ids = [str(row[0]) for row in skill_gap_rows]
    counts["skill_gap_results"] = max(
        counts["skill_gap_results"], len(skill_gap_ids)
    )
    counts["skill_gap_confirmations"] = reference_count(
        connection, "skill_gap_confirmations", "skill_gap_result_id", skill_gap_ids
    )
    counts["learning_roadmaps"] = reference_count(connection, "learning_roadmaps", "candidate_id", candidate_ids)
    return counts


def conflict_identity_analysis(source, destination, auth_users: list[dict[str, Any]]) -> dict[str, Any]:
    source_users = users_by_email(source)
    destination_users = users_by_email(destination)
    overlap = sorted(source_users.keys() & destination_users.keys())
    auth_by_id = {str(item.get("id")): item for item in auth_users if item.get("id")}
    conflicts: list[dict[str, Any]] = []
    for email in overlap:
        source_user = source_users[email]
        destination_user = destination_users[email]
        source_links = identity_links_for_user(source, source_user["id"])
        destination_links = identity_links_for_user(destination, destination_user["id"])
        source_subjects = {(item["provider"], item["subject"]) for item in source_links}
        destination_subjects = {(item["provider"], item["subject"]) for item in destination_links}
        matched_subjects = source_subjects & destination_subjects
        destination_auth = auth_by_id.get(destination_user["id"])
        source_auth = auth_by_id.get(source_user["id"])
        verified_auth = bool(destination_auth and (destination_auth.get("email_confirmed_at") or destination_auth.get("confirmed_at")))
        related_to_repair = (
            source_user["id"] == KNOWN_REPAIRED_APPLICATION_USER_ID
            or destination_user["id"] == KNOWN_REPAIRED_APPLICATION_USER_ID
            or any(item["subject"] == KNOWN_REPAIRED_PROVIDER_SUBJECT for item in source_links + destination_links)
        )
        repair_evidence = {
            "source_application_uuid_match": source_user["id"] == KNOWN_REPAIRED_APPLICATION_USER_ID,
            "destination_application_uuid_match": destination_user["id"] == KNOWN_REPAIRED_APPLICATION_USER_ID,
            "source_provider_subject_match": any(
                item["subject"] == KNOWN_REPAIRED_PROVIDER_SUBJECT for item in source_links
            ),
            "destination_provider_subject_match": any(
                item["subject"] == KNOWN_REPAIRED_PROVIDER_SUBJECT for item in destination_links
            ),
        }
        source_dep = dependent_inventory(source, source_user["id"])
        destination_dep = dependent_inventory(destination, destination_user["id"])
        same_owner = bool(matched_subjects and verified_auth and all(item["email_verified"] for item in destination_links if item["subject"] in {subject for _, subject in matched_subjects}))
        conflicts.append(
            {
                "email_sha256": fingerprint(email),
                "source_user": {
                    "uuid_sha256": fingerprint(source_user["id"]),
                    "role": source_user["role"],
                    "status": source_user["status"],
                    "identity_link_count": len(source_links),
                    "providers": sorted({item["provider"] for item in source_links}),
                    "provider_subject_sha256": sorted(fingerprint(item["subject"]) for item in source_links),
                    "provider_subjects_verified": all(item["email_verified"] for item in source_links) if source_links else False,
                },
                "destination_user": {
                    "uuid_sha256": fingerprint(destination_user["id"]),
                    "role": destination_user["role"],
                    "status": destination_user["status"],
                    "identity_link_count": len(destination_links),
                    "providers": sorted({item["provider"] for item in destination_links}),
                    "provider_subject_sha256": sorted(fingerprint(item["subject"]) for item in destination_links),
                    "provider_subjects_verified": all(item["email_verified"] for item in destination_links) if destination_links else False,
                    "auth_user_present": bool(destination_auth),
                    "auth_email_confirmed": verified_auth,
                },
                "provider_subject_match": bool(matched_subjects),
                "same_verified_owner": same_owner,
                "related_to_previously_verified_candidate_repair": related_to_repair,
                "previous_repair_evidence": repair_evidence,
                "source_dependent_records": source_dep,
                "destination_dependent_records": destination_dep,
                "ownership_evidence": "verified_provider_subject_and_confirmed_auth_record" if same_owner else "insufficient_without_fresh_verified_subject_or_operator_recovery_evidence",
                "recommended_resolution": "preserve_destination_uuid_rebind_source_dependents_transactionally" if same_owner else "quarantine_source_account_and_dependents_without_email_linking",
            }
        )
    return {
        "exact_email_overlap_count": len(overlap),
        "normalized_email_overlap_count": len(overlap),
        "conflicts": conflicts,
        "raw_emails_recorded": False,
        "raw_uuids_recorded": False,
        "raw_provider_subjects_recorded": False,
    }


def verified_candidate_smoke_inventory(destination, auth_users: list[dict[str, Any]]) -> dict[str, Any]:
    """Select a production candidate smoke identity without exposing it.

    Eligibility requires an application candidate row, active status, an
    explicit Supabase identity link, and a matching confirmed Auth record.
    The orphan mapping and the quarantined local source identity therefore
    cannot be selected.  No email-only match is used.
    """
    auth_by_id = {
        str(item.get("id")): item
        for item in auth_users
        if item.get("id")
    }
    rows = destination.execute(
        """
        SELECT u.id, l.provider_subject
        FROM public.users u
        JOIN public.supabase_identity_links l
          ON l.application_user_id = u.id
         AND l.provider = 'supabase'
        WHERE u.role = 'candidate'
          AND u.status = 'active'
          AND l.email_verified_at IS NOT NULL
        ORDER BY u.id
        """
    ).fetchall()
    eligible: list[tuple[str, str]] = []
    for application_user_id, provider_subject in rows:
        auth_user = auth_by_id.get(str(provider_subject))
        if auth_user and (auth_user.get("email_confirmed_at") or auth_user.get("confirmed_at")):
            eligible.append((str(application_user_id), str(provider_subject)))
    selected = eligible[0] if eligible else None
    return {
        "eligible_verified_candidate_count": len(eligible),
        "selected_application_user_sha256": fingerprint(selected[0]) if selected else None,
        "selected_provider_subject_sha256": fingerprint(selected[1]) if selected else None,
        "selection_basis": "active_candidate_explicit_verified_supabase_identity_and_confirmed_auth_record",
        "email_only_selection": False,
        "raw_values_recorded": False,
    }


def compare_databases(source, destination, source_tables: set[str], destination_tables: set[str]) -> dict[str, Any]:
    common_tables = sorted(source_tables & destination_tables)
    source_only = sorted(source_tables - destination_tables)
    destination_only = sorted(destination_tables - source_tables)
    table_results: list[dict[str, Any]] = []
    primary_conflicts = 0
    unique_conflicts = 0
    unique_index_conflicts = 0
    unique_index_results: list[dict[str, Any]] = []
    for table_name in common_tables:
        source_count = int(source.execute(f"SELECT count(*) FROM public.{quote_identifier(table_name)}").fetchone()[0])
        destination_count = int(destination.execute(f"SELECT count(*) FROM public.{quote_identifier(table_name)}").fetchone()[0])
        source_constraints = {item["name"]: item for item in key_constraints(source, table_name)}
        destination_constraints = {item["name"]: item for item in key_constraints(destination, table_name)}
        common_constraints = sorted(source_constraints.keys() & destination_constraints.keys())
        constraint_results: list[dict[str, Any]] = []
        for name in common_constraints:
            source_constraint = source_constraints[name]
            destination_constraint = destination_constraints[name]
            if source_constraint["type"] != destination_constraint["type"] or source_constraint["columns"] != destination_constraint["columns"]:
                constraint_results.append({"name": name, "definition_match": False, "conflict_count": None})
                continue
            columns = source_constraint["columns"]
            source_keys = constraint_keys(source, table_name, columns, skip_nulls=source_constraint["type"] == "unique")
            destination_keys = constraint_keys(destination, table_name, columns, skip_nulls=source_constraint["type"] == "unique")
            overlap = len(source_keys & destination_keys)
            if source_constraint["type"] == "primary_key":
                primary_conflicts += overlap
            else:
                unique_conflicts += overlap
            constraint_results.append(
                {
                    "name": name,
                    "type": source_constraint["type"],
                    "column_count": len(columns),
                    "definition_match": True,
                    "source_key_count": len(source_keys),
                    "destination_key_count": len(destination_keys),
                    "overlap_count": overlap,
                    "values_recorded": False,
                }
            )
        table_results.append(
            {
                "table": table_name,
                "source_row_count": source_count,
                "destination_row_count": destination_count,
                "common_constraint_count": len(common_constraints),
                "constraint_results": constraint_results,
                "values_recorded": False,
            }
        )
        index_result = compare_unique_indexes(source, destination, table_name)
        unique_index_conflicts += int(index_result["overlap_count"])
        unique_index_results.append({"table": table_name, **index_result})
    return {
        "source_table_count": len(source_tables),
        "destination_table_count": len(destination_tables),
        "common_table_count": len(common_tables),
        "source_only_tables": source_only,
        "destination_only_tables": destination_only,
        "primary_key_overlap_count": primary_conflicts,
        "unique_key_overlap_count": unique_conflicts,
        "unique_enforced_index_overlap_count": unique_index_conflicts,
        "unique_index_results": unique_index_results,
        "table_results": table_results,
        "values_recorded": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the read-only Phase 17D local/production key conflict scan")
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    args = parser.parse_args()
    report: dict[str, Any] = {
        "phase": "17D-production-conflict-scan",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": "blocked",
        "production_mutations_performed": False,
        "credentials_or_private_values_recorded": False,
        "scan": None,
        "manual_action": "Run this command from the authorized host account if protected production configuration is unavailable to the agent.",
    }
    try:
        settings = require_local_settings()
        local_env = load_env(PROJECT_ROOT / ".env")
        local_target = parse_pg_uri(
            required(local_env, "DATABASE_URL"), local_env.get("POSTGRES_APP_PASSWORD", "")
        )
        cloud_env = load_env(PROJECT_ROOT / ".env.cloud.admin")
        production_target_value, ca_path = production_connection_config(
            cloud_env, expected_project_ref=EXPECTED_PROJECT_REF
        )
        auth_env: dict[str, str] = {}
        for file_name in (".env.cloud.auth-admin", ".env.cloud.admin"):
            auth_path = PROJECT_ROOT / file_name
            if auth_path.is_file():
                auth_env.update(load_env(auth_path))
        admin_key = required(
            {"admin_key": auth_env.get("SUPABASE_AUTH_ADMIN_KEY") or auth_env.get("SUPABASE_SERVICE_ROLE_KEY", "")},
            "admin_key",
        )
        # Match the verified Phase 17C Auth Admin configuration: the protected
        # admin env may omit SUPABASE_URL when the database target already
        # proves the expected project reference.
        supabase_url = auth_env.get("SUPABASE_URL") or f"https://{EXPECTED_PROJECT_REF}.supabase.co"
        if EXPECTED_PROJECT_REF not in supabase_url:
            raise RuntimeError("supabase_project_mismatch")
        auth_users, auth_status = auth_admin_users(supabase_url, admin_key)
        if auth_status != 200:
            raise RuntimeError("auth_admin_http_status_invalid")
        with connect_read_only(local_target) as source, connect_read_only(production_target_value, ca_path) as destination:
            source_tables = table_names(source)
            destination_tables = table_names(destination)
            report["scan"] = compare_databases(source, destination, source_tables, destination_tables)
            report["identity_analysis"] = conflict_identity_analysis(source, destination, auth_users)
            report["candidate_smoke_inventory"] = verified_candidate_smoke_inventory(destination, auth_users)
            source_user_count = int(source.execute("SELECT count(*) FROM public.users").fetchone()[0])
            destination_user_count = int(destination.execute("SELECT count(*) FROM public.users").fetchone()[0])
            overlap_count = int(report["identity_analysis"]["normalized_email_overlap_count"])
            report["migration_inventory"] = {
                "source_user_count": source_user_count,
                "existing_production_user_count": destination_user_count,
                "overlapping_accounts_requiring_explicit_disposition": overlap_count,
                "new_source_users_after_preserving_production": max(source_user_count - overlap_count, 0),
                "projected_users_after_preserving_production": destination_user_count + max(source_user_count - overlap_count, 0),
                "refresh_sessions_migrated": False,
                "raw_values_recorded": False,
            }
            report["decision"] = (
                "NO-GO:explicit_identity_conflict_requires_approved_disposition"
                if overlap_count or report["scan"]["unique_enforced_index_overlap_count"]
                else "GO-for-read-only-inventory-only"
            )
        report["status"] = "read_only_verified"
    except Exception as exc:  # sanitized category only
        message = str(exc).lower()
        if "password" in message or "auth" in message:
            category = "database_authentication_failed"
        elif "timeout" in message or "connect" in message or "network" in message:
            category = "database_connectivity_failed"
        elif "project_mismatch" in message:
            category = "supabase_project_mismatch"
        elif "certificate" in message or "tls" in message or "ssl" in message:
            category = "production_tls_configuration_failed"
        elif "configuration" in message or "uri" in message or "ca_" in message:
            category = "production_configuration_incomplete"
        else:
            category = "read_only_conflict_scan_failed"
        report["error"] = {"exception_type": type(exc).__name__, "category": category}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"phase17d_conflict_scan_status={report['status']}")
    if report["scan"] is not None:
        print(f"primary_key_overlap_count={report['scan']['primary_key_overlap_count']}")
        print(f"unique_key_overlap_count={report['scan']['unique_key_overlap_count']}")
    print(f"report={args.report}")
    print("credentials_and_private_values_printed=false")
    return 0 if report["status"] == "read_only_verified" else 2


if __name__ == "__main__":
    raise SystemExit(main())
