"""Idempotently import the verified local canonical skill taxonomy."""
from app.database.session import SessionLocal
from app.services.skill_service import sync_taxonomy


def main() -> None:
    if SessionLocal is None:
        raise RuntimeError("Set DATABASE_URL before syncing the taxonomy")
    with SessionLocal.begin() as session:
        result = sync_taxonomy(session)
    print({"canonical_count": result["canonical_count"], "alias_count": result["alias_count"], "taxonomy_version": result["taxonomy_version"]})


if __name__ == "__main__":
    main()
