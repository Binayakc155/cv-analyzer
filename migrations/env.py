from logging.config import fileConfig
import os

from alembic import context
from sqlalchemy import create_engine, pool

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from app.database.session import Base
from app import models  # noqa: F401 - registers all ORM tables

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)
url = os.getenv("DATABASE_URL", "")
if url:
    config.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(url=config.get_main_option("sqlalchemy.url"), target_metadata=target_metadata, literal_binds=True, dialect_opts={"paramstyle": "named"})
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connect_args = {}
    if os.getenv("POSTGRES_APP_PASSWORD"):
        connect_args["password"] = os.getenv("POSTGRES_APP_PASSWORD")
    connectable = create_engine(config.get_main_option("sqlalchemy.url"), poolclass=pool.NullPool, connect_args=connect_args)
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
