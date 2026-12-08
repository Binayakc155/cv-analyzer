"""Create the least-privilege application role and grant database access.

Credentials are read from .env and never printed. Existing roles are preserved;
the password is only set when the role is first created.
"""
import os
import re

import psycopg
from dotenv import load_dotenv
from psycopg import sql

load_dotenv()
admin_user = os.environ["POSTGRES_ADMIN_USER"]
admin_password = os.environ["POSTGRES_ADMIN_PASSWORD"]
app_user = os.environ.get("POSTGRES_APP_USER", "cv_analyzer_app")
app_password = os.environ["POSTGRES_APP_PASSWORD"]
if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", app_user):
    raise ValueError("POSTGRES_APP_USER must be a simple SQL identifier")

with psycopg.connect("host=localhost port=5432 dbname=postgres", user=admin_user, password=admin_password) as conn:
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (app_user,))
        exists = cur.fetchone() is not None
        if not exists:
            cur.execute(sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(sql.Identifier(app_user), sql.Literal(app_password)))
        else:
            cur.execute(sql.SQL("ALTER ROLE {} LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT").format(sql.Identifier(app_user)))
        for database in ("cv_analyzer", "cv_analyzer_test"):
            cur.execute(sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(sql.Identifier(database), sql.Identifier(app_user)))
for database in ("cv_analyzer", "cv_analyzer_test"):
    with psycopg.connect("host=localhost port=5432 dbname=" + database, user=admin_user, password=admin_password) as conn:
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute(sql.SQL("GRANT USAGE, CREATE ON SCHEMA public TO {}").format(sql.Identifier(app_user)))
print("application_role_ready")
