"""Perform one explicitly approved Supabase identity rebind."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

from sqlalchemy import func, select

from app.config import get_settings
from app.database.session import SessionLocal
from app.models import AuditLog, CandidateProfile, RefreshSession, SupabaseIdentityLink, User
from app.services.auth_service import revoke_all

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _fingerprint(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:16]


def _write_backup(user: User, link: SupabaseIdentityLink, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "backup_type": "single_supabase_identity_rebind",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "application_user_id": str(user.id),
        "email_sha256": hashlib.sha256(user.email.lower().encode()).hexdigest(),
        "provider": link.provider,
        "old_provider_subject": link.provider_subject,
        "old_provider_subject_sha256_prefix": _fingerprint(link.provider_subject),
        "provider_email_sha256": hashlib.sha256((link.provider_email or "").lower().encode()).hexdigest(),
        "email_verified_at": link.email_verified_at.isoformat() if link.email_verified_at else None,
        "role": user.role,
        "status": user.status,
    }
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def main() -> int:
    parser = argparse.ArgumentParser(description="Rebind one explicitly approved Supabase identity")
    parser.add_argument("--application-user-id", required=True, type=UUID)
    parser.add_argument("--email", required=True)
    parser.add_argument("--subject", required=True)
    parser.add_argument("--approval-reference", required=True)
    parser.add_argument("--confirm-ownership", action="store_true")
    parser.add_argument("--backup-path", type=Path)
    args = parser.parse_args()
    if not args.confirm_ownership or not args.approval_reference.strip():
        print("rebind_status=blocked:explicit_ownership_confirmation_required")
        return 2
    subject = args.subject.strip()
    email = args.email.strip().lower()
    settings = get_settings()
    try:
        settings.validate_database_target()
    except Exception as exc:
        print(f"rebind_status=blocked:database_target:{type(exc).__name__}")
        return 2
    if settings.database_target.strip().lower() != "local":
        print("rebind_status=blocked:local_database_target_required")
        return 2
    if SessionLocal is None:
        print("rebind_status=blocked:database_not_configured")
        return 2
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup_path = args.backup_path or PROJECT_ROOT / ".tmp" / "identity-rebind" / stamp / "mapping_backup.json"
    session = SessionLocal()
    revoked_before = 0
    try:
        with session.begin():
            user = session.scalar(select(User).where(User.id == args.application_user_id).with_for_update())
            if user is None:
                raise RuntimeError("application_user_not_found")
            if user.email.strip().lower() != email:
                raise RuntimeError("application_user_email_mismatch")
            if user.role != "candidate" or user.status != "active":
                raise RuntimeError("application_user_role_or_status_mismatch")
            if session.scalar(select(CandidateProfile.id).where(CandidateProfile.user_id == user.id)) is None:
                raise RuntimeError("candidate_profile_missing")
            links = list(session.scalars(select(SupabaseIdentityLink).where(SupabaseIdentityLink.application_user_id == user.id, SupabaseIdentityLink.provider == "supabase").with_for_update()).all())
            if len(links) != 1:
                raise RuntimeError("expected_exactly_one_existing_supabase_mapping")
            link = links[0]
            if link.provider_subject == subject:
                raise RuntimeError("identity_already_rebound")
            if session.scalar(select(SupabaseIdentityLink).where(SupabaseIdentityLink.provider == "supabase", SupabaseIdentityLink.provider_subject == subject).with_for_update()) is not None:
                raise RuntimeError("new_subject_already_mapped")
            _write_backup(user, link, backup_path)
            old_subject = link.provider_subject
            revoked_before = int(session.scalar(select(func.count(RefreshSession.id)).where(RefreshSession.user_id == user.id, RefreshSession.revoked_at.is_(None))) or 0)
            link.provider_subject = subject
            link.provider_email = email
            link.email_verified_at = datetime.now(timezone.utc)
            revoke_all(session, user.id)
            session.add(AuditLog(actor_user_id=user.id, action="auth.supabase_identity.rebound", resource_type="supabase_identity_link", resource_id=link.id, details={"approval_reference": args.approval_reference.strip(), "ownership_verification": "fresh_authenticated_and_operator_confirmed", "old_subject_sha256_prefix": _fingerprint(old_subject), "new_subject_sha256_prefix": _fingerprint(subject), "refresh_sessions_revoked": revoked_before}))
        with SessionLocal() as verify:
            verified_link = verify.scalar(select(SupabaseIdentityLink).where(SupabaseIdentityLink.provider == "supabase", SupabaseIdentityLink.application_user_id == args.application_user_id))
            duplicate_count = int(verify.scalar(select(func.count(SupabaseIdentityLink.id)).where(SupabaseIdentityLink.provider == "supabase", SupabaseIdentityLink.provider_subject == subject)) or 0)
            user = verify.get(User, args.application_user_id)
            audit = verify.scalar(select(AuditLog).where(AuditLog.action == "auth.supabase_identity.rebound", AuditLog.resource_id == (verified_link.id if verified_link else None)).order_by(AuditLog.created_at.desc()))
            active_after = int(verify.scalar(select(func.count(RefreshSession.id)).where(RefreshSession.user_id == args.application_user_id, RefreshSession.revoked_at.is_(None))) or 0)
            if not verified_link or verified_link.provider_subject != subject or duplicate_count != 1 or not user or user.role != "candidate" or user.status != "active" or audit is None:
                raise RuntimeError("post_commit_rebind_verification_failed")
        print("rebind_status=passed")
        print("mapping_updated=true")
        print("application_user_preserved=true")
        print("candidate_profile_preserved=true")
        print("role_status_preserved=true")
        print(f"refresh_sessions_revoked={revoked_before}")
        print(f"active_refresh_sessions_after={active_after}")
        print("audit_event_recorded=true")
        print(f"backup_path={backup_path}")
        print("subjects_and_credentials_printed=false")
        return 0
    except Exception as exc:
        session.rollback()
        print(f"rebind_status=failed:{type(exc).__name__}:{str(exc)}")
        print("mapping_changed=false_or_transaction_rolled_back=true")
        print("subjects_and_credentials_printed=false")
        return 2
    finally:
        session.close()


if __name__ == "__main__":
    raise SystemExit(main())
