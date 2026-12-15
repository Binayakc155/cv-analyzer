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
from app.config import get_settings
from app import models  # noqa: F401 - registers all ORM tables

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)
settings = get_settings()
database_target = settings.database_target.strip().lower()
if database_target in {"cloud", "supabase"} and os.getenv("ALLOW_CLOUD_MIGRATIONS", "false").lower() not in {"1", "true", "yes", "on"}:
    raise RuntimeError("Cloud Alembic migrations are approval-gated; set ALLOW_CLOUD_MIGRATIONS=true only after review")
settings.validate_database_target()
url = settings.resolved_database_url()
if url:
    config.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(url=config.get_main_option("sqlalchemy.url"), target_metadata=target_metadata, literal_binds=True, dialect_opts={"paramstyle": "named"})
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connect_args = {}
    if settings.runtime_database_password():
        connect_args["password"] = settings.runtime_database_password()
    connect_args["connect_timeout"] = settings.database_connect_timeout
    if database_target in {"cloud", "supabase"}:
        connect_args["sslmode"] = "verify-full"
        connect_args["sslrootcert"] = settings.cloud_database_ca_path
    connectable = create_engine(config.get_main_option("sqlalchemy.url"), poolclass=pool.NullPool, connect_args=connect_args)
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
