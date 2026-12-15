# Cloud Database Connection Guide V1

This guide activates only the FastAPI database connection. It does not migrate
accounts, resume files, model artifacts, or local records.

## Configuration

The supported automated path uses the exact supplied **session pooler** values:
`aws-1-ap-northeast-1.pooler.supabase.com:5432` and
`postgres.webmgxidfqqiviconzhg`. Do not compose a pooler hostname from the
project reference. Supavisor requires the project reference in custom runtime
usernames, so the generated runtime file uses
`cv_analyzer_app.webmgxidfqqiviconzhg`; the database role remains
`cv_analyzer_app`.

Required values are:

- `DATABASE_TARGET=cloud`
- `CLOUD_DATABASE_URL` or the explicit `CLOUD_DATABASE_HOST`, port, database,
  and runtime user fields
- `CLOUD_DATABASE_PASSWORD`
- `CLOUD_DATABASE_CA_PATH`
- `JWT_SECRET_KEY` and other application secrets in the deployment secret store

The runtime role must be the scoped application role, not `postgres`, a service
key, or a browser credential. Never put this file in Git or a frontend env file.

## Connection choice

Use a direct connection for a persistent backend when IPv6 or the Supabase IPv4
add-on is available. Use the Supabase shared session pooler on port 5432 when
the backend is IPv4-only. Transaction pooling is not configured here because it
requires explicit prepared-statement compatibility testing.

The application requires `sslmode=verify-full` and a trusted CA certificate.
Do not weaken TLS to solve a connection error.

The verified direct hostname currently resolves to IPv6 only in this Windows
session, and the local TCP probe to port 5432 failed. The setup wrapper now
starts with the supplied IPv4-compatible session-pooler host and username.

## Safe verification commands

After provisioning, run verification from the project root with the isolated
virtual environment:

```powershell
.\.venv\Scripts\python.exe -m scripts.verify_cloud_database --env-file .env.cloud.runtime
.\.venv\Scripts\python.exe -m scripts.cloud_database_smoke_test --env-file .env.cloud.runtime --confirm-cloud
.\.venv\Scripts\python.exe -m scripts.verify_fastapi_cloud --env-file .env.cloud.runtime
```

The provisioning script changes a role only with the explicit `--execute`
switch and an administrator connection. On success it writes the generated
runtime password only to the ignored `.env.cloud.runtime` file (or the path
provided with `--runtime-password-file`); it never prints the password. The
smoke test writes only a fictional row inside a transaction that must roll
back; it never runs the ordinary pytest suite against Supabase.

For the URI-file setup, copy the tracked template to the ignored local file,
paste the exact Dashboard session-pooler URI after the equals sign, and then
run the PowerShell wrapper:

```powershell
Copy-Item .env.cloud.admin.example .env.cloud.admin
code .env.cloud.admin
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup_supabase_uri.ps1
```

The URI file is removed automatically after administrator authentication and
runtime-role provisioning succeed. If verification fails later, recreate the
ignored URI file before rerunning. Do not paste a URI into chat, a tracked file,
a command argument, or a report. URL-encode URI-reserved password characters.

For the older hidden-prompt workflow, first download the complete
`prod-ca-2021.crt` from Supabase Dashboard → Database Settings → SSL
Configuration. Do not use a `.crdownload` file. Then run:

```powershell
.\.venv\Scripts\python.exe -m scripts.interactive_cloud_setup
```

The wrapper defaults the CA path, session-pooler host and administrator
username. It prompts only for a missing CA path and the administrator password;
the password is entered in a masked Windows dialog with copy/paste support (or
hidden terminal fallback) and is never written to output, reports or source
files. CA/DNS/TCP preflight runs before the password dialog opens.
It generates the scoped runtime password locally and writes it only to the
ignored `.env.cloud.runtime` file after successful provisioning.

The recommended Windows command is:

```powershell
.\setup_supabase.ps1
```

It performs certificate and TCP preflight, prompts with PowerShell's masked
`Read-Host -AsSecureString`, and removes the temporary process secret after the
Python provisioning process exits. Add `-OverwriteRuntimeFile` only when the
existing ignored runtime file has been reviewed and intentionally replaced.

## Return to local mode

Stop the backend, remove cloud variables from the process, set
`DATABASE_TARGET=local`, restore the existing local `DATABASE_URL` and
`POSTGRES_APP_PASSWORD`, then verify `/health`, `/health/database`, and the
isolated local test suite. Revoke or rotate the cloud runtime password through
the approved administrator channel if it was ever exposed or suspected lost.

Supabase connection selection and TLS guidance is based on the official
[Supabase connection documentation](https://supabase.com/docs/guides/database/connecting-to-postgres)
and [pooling guidance](https://supabase.com/docs/guides/database/connecting-to-postgres/pooling-and-limits).
