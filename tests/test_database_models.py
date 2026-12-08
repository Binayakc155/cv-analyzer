from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app.database.session import Base
from app.models import Skill, User


def test_orm_metadata_and_sqlite_constraint_smoke() -> None:
    engine = create_engine("sqlite+pysqlite:///:memory:")
    event.listen(engine, "connect", lambda dbapi_connection, _: dbapi_connection.execute("PRAGMA foreign_keys=ON"))
    Base.metadata.create_all(engine)
    assert len(Base.metadata.tables) == 21
    with Session(engine) as session:
        user = User(email="candidate@example.invalid", role="candidate")
        session.add(user)
        session.add(Skill(canonical_name="Python", skill_key="python"))
        session.commit()
        assert session.query(User).one().role == "candidate"
