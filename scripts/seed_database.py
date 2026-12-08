"""Idempotent fictional seed data; requires DATABASE_URL and a reachable PostgreSQL instance."""

from app.database.session import SessionLocal
from app.models import CandidateProfile, EmployerProfile, Job, Skill, User


SKILLS = [("Python", "python"), ("SQL", "sql"), ("FastAPI", "fastapi")]


def seed() -> None:
    if SessionLocal is None:
        raise RuntimeError("Set DATABASE_URL before running the seed script")
    with SessionLocal.begin() as session:
        for name, key in SKILLS:
            if not session.query(Skill).filter_by(skill_key=key).first():
                session.add(Skill(canonical_name=name, skill_key=key, taxonomy_version="seed-fictional-v1"))
        candidate = session.query(User).filter_by(email="fictional.candidate@example.invalid").first()
        if candidate is None:
            candidate = User(email="fictional.candidate@example.invalid", role="candidate")
            session.add(candidate)
            session.flush()
            session.add(CandidateProfile(user_id=candidate.id, display_name="Fictional Candidate"))
        employer = session.query(User).filter_by(email="fictional.employer@example.invalid").first()
        if employer is None:
            employer = User(email="fictional.employer@example.invalid", role="employer")
            session.add(employer)
            session.flush()
            profile = EmployerProfile(user_id=employer.id, organization_name="Fictional Labs")
            session.add(profile)
            session.flush()
            if not session.query(Job).filter_by(title="Fictional Python Engineer", employer_id=profile.id).first():
                session.add(Job(employer_id=profile.id, title="Fictional Python Engineer", description="Fictional role requiring Python and SQL."))


if __name__ == "__main__":
    seed()
