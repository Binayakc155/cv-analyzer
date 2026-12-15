"""Secret-safe Phase 16A-3 cloud setup.

Administrator credentials are entered with hidden password input and are never
written to command arguments, reports, or terminal output. An optional ignored
local URI file can provide the administrator connection URI for operators who
prefer to paste it in VS Code; that file is removed after runtime provisioning.
The generated runtime password is stored only in an ignored local env file
after the role change succeeds.
"""

from __future__ import annotations

import argparse
import getpass
import json
import os
import secrets
import socket
import ssl
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

import psycopg

from scripts.cloud_database_common import PROJECT_ROOT, safe_error
from scripts.provision_cloud_runtime import provision_runtime_role

DIRECT_HOST = "db.webmgxidfqqiviconzhg.supabase.co"
SESSION_POOLER_HOST = "aws-1-ap-northeast-1.pooler.supabase.com"
SESSION_POOLER_USER = "postgres.webmgxidfqqiviconzhg"
PROJECT_REF = "webmgxidfqqiviconzhg"
DATABASE_NAME = "postgres"
RUNTIME_ROLE = "cv_analyzer_app"
PORT = 5432
DEFAULT_CA_PATH = PROJECT_ROOT / ".tmp" / "phase16a3-supabase" / "prod-ca-2021.crt"
ADMIN_PASSWORD_ENV = "SUPABASE_ADMIN_PASSWORD"


class SetupCancelled(RuntimeError):
    """The operator closed or cancelled the password prompt."""


class EmptyPassword(RuntimeError):
    """The operator submitted an empty password."""


def _ask(label: str, default: str = "") -> str:
    suffix = f" [{default}]" if default else ""
    value = input(f"{label}{suffix}: ").strip()
    return value or default


def _restrict_file(path: Path) -> None:
    if os.name == "nt":
        username = os.environ.get("USERNAME", "")
        if username:
            result = subprocess.run(
                ["icacls", str(path), "/inheritance:r", "/grant:r", f"{username}:F"],
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode != 0:
                raise RuntimeError("Could not restrict the generated local credential file permissions")
    else:
        path.chmod(0o600)


def _dns(host: str) -> bool:
    try:
        socket.getaddrinfo(host, PORT, type=socket.SOCK_STREAM)
        return True
    except OSError:
        return False


def _tcp_preflight(host: str) -> bool:
    """Confirm that the endpoint is reachable before requesting a secret."""
    try:
        addresses = socket.getaddrinfo(host, PORT, type=socket.SOCK_STREAM)
        for family, socket_type, protocol, _, sockaddr in addresses:
            probe = socket.socket(family, socket_type, protocol)
            try:
                probe.settimeout(10)
                probe.connect(sockaddr)
                return True
            finally:
                probe.close()
    except OSError:
        return False
    return False


def _connect(host: str, user: str, password: str, ca_path: Path):
    return psycopg.connect(
        host=host,
        port=PORT,
        dbname=DATABASE_NAME,
        user=user,
        password=password,
        sslmode="verify-full",
        sslrootcert=str(ca_path),
        connect_timeout=10,
    )


def _read_admin_uri_file(path: Path) -> tuple[str, str, str]:
    """Read and validate the ignored administrator URI without exposing it."""
    if not path.is_file():
        raise FileNotFoundError("The local administrator URI file was not found")
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as error:
        raise RuntimeError("The local administrator URI file could not be read") from error
    raw_uri = next(
        (
            line.split("=", 1)[1].strip()
            for line in lines
            if line.strip().startswith("SUPABASE_ADMIN_DATABASE_URI=")
        ),
        "",
    )
    if not raw_uri:
        raise RuntimeError("The local administrator URI file does not contain a URI")
    target_suffix = f"@{SESSION_POOLER_HOST}:{PORT}/{DATABASE_NAME}"
    scheme_prefix = next((scheme for scheme in ("postgres://", "postgresql://") if raw_uri.startswith(scheme)), None)
    raw_target_shape = scheme_prefix is not None and raw_uri.endswith(target_suffix)
    try:
        parsed = urlsplit(raw_uri)
        uri_host = parsed.hostname
        uri_port = parsed.port or PORT
    except ValueError:
        parsed = None
        uri_host = None
        uri_port = PORT
    if raw_target_shape and (parsed is None or not uri_host):
        # Operators sometimes paste a Dashboard URI after replacing the
        # placeholder with a password containing raw URI-reserved characters.
        # Recover only the approved fixed target shape; the password is still
        # passed separately to psycopg and is never placed in a command line.
        if target_suffix is None or scheme_prefix is None:
            raise RuntimeError("The local administrator URI is malformed")
        authority = raw_uri[len(scheme_prefix) : -len(target_suffix)]
        if ":" not in authority:
            raise RuntimeError("The local administrator URI must include a username and password")
        raw_username, raw_password = authority.split(":", 1)
        username = unquote(raw_username)
        password = unquote(raw_password)
        database = DATABASE_NAME
    else:
        if parsed.scheme not in {"postgres", "postgresql"} or not uri_host:
            raise RuntimeError("The local administrator URI must be a PostgreSQL URI")
        if uri_host.lower() != SESSION_POOLER_HOST.lower() or uri_port != PORT:
            raise RuntimeError("The administrator URI must target the configured Supabase session pooler")
        if not parsed.username or parsed.password is None:
            raise RuntimeError("The local administrator URI must include a username and password")
        username = unquote(parsed.username)
        password = unquote(parsed.password)
        database = unquote(parsed.path.lstrip("/")) if parsed.path else ""
    if username != SESSION_POOLER_USER or database != DATABASE_NAME or not password:
        raise RuntimeError("The administrator URI parameters do not match the configured Supabase target")
    return username, password, database


def _remove_admin_uri_file(path: Path) -> None:
    try:
        path.unlink(missing_ok=True)
    except OSError as error:
        raise RuntimeError("The administrator URI file could not be removed after provisioning") from error


def _validate_ca_file(path: Path) -> None:
    if path.suffix.lower() not in {".crt", ".cer", ".pem"}:
        raise RuntimeError("The Supabase CA certificate must have a complete .crt, .cer, or .pem extension")
    if not path.is_file() or path.stat().st_size < 512:
        raise RuntimeError("The Supabase CA certificate is missing, incomplete, or too small")
    try:
        ssl.create_default_context(cafile=str(path))
    except (OSError, ssl.SSLError, ValueError) as error:
        raise RuntimeError("The Supabase CA certificate could not be parsed") from error


def _prompt_terminal_password() -> str:
    try:
        value = getpass.getpass("Supabase administrative database password: ")
    except (EOFError, KeyboardInterrupt) as error:
        raise SetupCancelled("Password entry cancelled") from error
    if not value:
        raise EmptyPassword("An empty administrative password was submitted")
    return value


def _prompt_gui_password() -> str:
    """Show a masked, paste-capable Windows dialog when a desktop is available."""
    try:
        import tkinter as tk
    except ImportError as error:
        raise RuntimeError("GUI password dialog is unavailable") from error

    try:
        root = tk.Tk()
        root.title("CV Analyzer — Supabase setup")
        root.resizable(False, False)
        root.attributes("-topmost", True)
        result: dict[str, object] = {"submitted": False, "value": ""}

        frame = tk.Frame(root, padx=18, pady=16)
        frame.pack(fill="both", expand=True)
        tk.Label(frame, text="Enter the Supabase administrator password", anchor="w").pack(fill="x")
        tk.Label(frame, text="Input is masked and is never recorded.", anchor="w").pack(fill="x", pady=(3, 10))
        entry = tk.Entry(frame, show="*", width=46)
        entry.pack(fill="x")
        entry.focus_set()

        buttons = tk.Frame(frame)
        buttons.pack(fill="x", pady=(14, 0))

        def cancel() -> None:
            root.destroy()

        def submit() -> None:
            result["submitted"] = True
            result["value"] = entry.get()
            root.destroy()

        tk.Button(buttons, text="Cancel", command=cancel).pack(side="right")
        tk.Button(buttons, text="Continue", command=submit, default="active").pack(side="right", padx=(0, 8))
        root.protocol("WM_DELETE_WINDOW", cancel)
        root.bind("<Return>", lambda _event: submit())
        root.bind("<Escape>", lambda _event: cancel())
        root.mainloop()
        if not result["submitted"]:
            raise SetupCancelled("Password dialog cancelled")
        value = str(result["value"])
        if not value:
            raise EmptyPassword("An empty administrative password was submitted")
        return value
    except (SetupCancelled, EmptyPassword):
        raise
    except Exception as error:
        raise RuntimeError("GUI password dialog could not be opened") from error


def _prompt_admin_password() -> str:
    process_value = os.environ.pop(ADMIN_PASSWORD_ENV, None)
    if process_value is not None:
        if not process_value:
            raise EmptyPassword("An empty administrative password was submitted")
        return process_value
    try:
        return _prompt_gui_password()
    except SetupCancelled:
        raise
    except EmptyPassword:
        raise
    except Exception:
        # Headless VS Code sessions can lack a Tk desktop. getpass remains
        # hidden and is the safe fallback; it does not echo asterisks.
        return _prompt_terminal_password()


def _failure_category(error: BaseException) -> str:
    if isinstance(error, SetupCancelled):
        return "user_cancelled"
    if isinstance(error, EmptyPassword):
        return "empty_password"
    if isinstance(error, (ssl.SSLError, FileNotFoundError)):
        return "certificate_validation_failure"
    message = str(error).lower()
    if "administrator uri" in message or "local administrator uri" in message:
        return "administrator_uri_validation_failure"
    if isinstance(error, psycopg.errors.InvalidPassword) or "password authentication failed" in message or "invalid password" in message:
        return "authentication_failure"
    if "certificate" in message or "ssl" in message or "tls" in message:
        return "certificate_validation_failure"
    if "timeout" in message or "connect" in message or "network" in message:
        return "network_failure"
    return "setup_failure"


def _write_runtime_file(path: Path, *, host: str, password: str, ca_path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(
            [
                "DATABASE_TARGET=cloud",
                f"CLOUD_DATABASE_HOST={host}",
                f"CLOUD_DATABASE_PORT={PORT}",
                f"CLOUD_DATABASE_NAME={DATABASE_NAME}",
                # Supavisor's shared pooler requires the project reference in
                # the username for custom roles: role.project-ref. The
                # database role itself remains cv_analyzer_app after routing.
                f"CLOUD_DATABASE_USER={RUNTIME_ROLE}.{PROJECT_REF}",
                f"CLOUD_DATABASE_PASSWORD={password}",
                f"CLOUD_DATABASE_CA_PATH={ca_path}",
                "CLOUD_DATABASE_URL=",
                "DATABASE_URL=",
                "",
            ]
        ),
        encoding="utf-8",
    )
    _restrict_file(path)


def _run_existing_check(module: str, env_file: Path, output: str, *, confirm_cloud: bool = False) -> tuple[bool, str]:
    command = [sys.executable, "-m", module, "--env-file", str(env_file), "--output", output]
    if confirm_cloud:
        command.append("--confirm-cloud")
    result = subprocess.run(command, cwd=PROJECT_ROOT, capture_output=True, text=True, check=False)
    if result.returncode == 0:
        return True, "passed"
    # The child scripts redact errors; still do not forward their stdout/stderr
    # because a driver or dependency could include connection details.
    return False, "failed_or_blocked"


def main() -> int:
    parser = argparse.ArgumentParser(description="Provision and verify the Supabase runtime role interactively")
    parser.add_argument("--runtime-file", default=".env.cloud.runtime")
    parser.add_argument("--overwrite-runtime-file", action="store_true")
    parser.add_argument("--non-interactive", action="store_true", help="Read the admin password from the process-scoped SUPABASE_ADMIN_PASSWORD variable")
    parser.add_argument("--admin-uri-file", help="Ignored local file containing SUPABASE_ADMIN_DATABASE_URI")
    parser.add_argument("--ca-path", help="Complete Supabase CA certificate path; otherwise use SUPABASE_CA_PATH or the default")
    args = parser.parse_args()
    runtime_file = (PROJECT_ROOT / args.runtime_file).resolve()
    report_path = PROJECT_ROOT / "reports" / "cloud_database_integration_v1.json"
    report = {
        "phase": "16A-3",
        "operation": "interactive_cloud_runtime_setup",
        "cloud_mutations_performed": False,
        "credentials_recorded": False,
        "status": "blocked_or_failed",
        "checks": {},
    }

    print("Phase 16A-3 secure cloud setup. Secrets are never displayed or recorded.")
    try:
        ca_value = args.ca_path or os.environ.get("SUPABASE_CA_PATH") or str(DEFAULT_CA_PATH)
        ca_path = Path(ca_value).expanduser().resolve()
        if not ca_path.is_file() and not args.non_interactive:
            ca_input = _ask("Trusted Supabase CA certificate path", str(ca_path))
            ca_path = Path(ca_input).expanduser().resolve()
        _validate_ca_file(ca_path)
        # The supplied session-pooler endpoint is the intended IPv4 path. It
        # avoids the Free-plan direct endpoint's IPv6-only dependency.
        host = SESSION_POOLER_HOST
        admin_user = SESSION_POOLER_USER
        if runtime_file.exists() and not args.overwrite_runtime_file:
            raise RuntimeError("The runtime password file already exists; use --overwrite-runtime-file only after review")
        if not _dns(host):
            raise RuntimeError("The configured Supabase session-pooler host could not be resolved")
        report["checks"]["dns"] = "passed"
        if not _tcp_preflight(host):
            raise RuntimeError("The configured Supabase session-pooler endpoint is not reachable on TCP 5432")
        report["checks"]["tcp_5432"] = "passed"

        admin_uri_path = (PROJECT_ROOT / args.admin_uri_file).resolve() if args.admin_uri_file else None
        if admin_uri_path is not None:
            admin_user, admin_password, _ = _read_admin_uri_file(admin_uri_path)
            report["credential_source"] = "ignored_local_uri_file"
        elif args.non_interactive and ADMIN_PASSWORD_ENV not in os.environ:
            raise RuntimeError("A process-scoped administrator password was not provided")
        else:
            admin_password = _prompt_admin_password()

        generated_password = secrets.token_urlsafe(48)
        _write_runtime_file(runtime_file, host=host, password=generated_password, ca_path=ca_path)
        try:
            connection, connected_host, connected_user = _connect(host, admin_user, admin_password, ca_path), host, admin_user
            with connection:
                with connection.cursor() as cursor:
                    cursor.execute("select current_user, current_setting('server_version')")
                    identity = cursor.fetchone()
                provision_runtime_role(connection, RUNTIME_ROLE, generated_password)
            report["checks"]["admin_tls_connection"] = "passed"
            report["checks"]["runtime_role_provisioning"] = "passed"
            report["cloud_mutations_performed"] = True
            report["runtime_role"] = RUNTIME_ROLE
            report["connection_mode"] = "session_pooler"
            report["connected_database_user"] = connected_user
            report["administrator_identity_observed"] = bool(identity)
            if admin_uri_path is not None:
                _remove_admin_uri_file(admin_uri_path)
                report["administrator_uri_removed"] = True
        except Exception:
            runtime_file.unlink(missing_ok=True)
            raise
        finally:
            del admin_password
            del generated_password

        verified, status = _run_existing_check("scripts.verify_cloud_database", runtime_file, "reports/cloud_schema_equivalence_v1.json")
        report["checks"]["schema_equivalence"] = status
        if not verified:
            report["status"] = "blocked_or_failed_schema_verification"
            report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
            return 1
        smoke_ok, smoke_status = _run_existing_check("scripts.cloud_database_smoke_test", runtime_file, "reports/cloud_database_smoke_test_v1.json", confirm_cloud=True)
        report["checks"]["rollback_only_smoke_test"] = smoke_status
        fastapi_ok, fastapi_status = _run_existing_check("scripts.verify_fastapi_cloud", runtime_file, "reports/cloud_fastapi_verification_v1.json") if smoke_ok else (False, "not_run")
        report["checks"]["fastapi_cloud_startup"] = fastapi_status
        report["status"] = "passed" if smoke_ok and fastapi_ok else "blocked_or_failed_verification"
        report["runtime_password_file"] = str(runtime_file.relative_to(PROJECT_ROOT))
        report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print("Cloud runtime provisioning and verification completed; inspect the generated reports for status.")
        return 0 if smoke_ok and fastapi_ok else 1
    except Exception as error:
        report["failure_category"] = _failure_category(error)
        report["status"] = "blocked_" + report["failure_category"]
        report["blocker"] = "Cloud setup stopped: " + report["failure_category"]
        report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(
            "Cloud setup stopped safely; failure category: "
            f"{report['failure_category']}. No credentials were printed."
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
