# Local Development Restoration

Status: local authentication freeze applied; cloud authentication development suspended.

- Active target: local PostgreSQL only.
- Active authentication: FastAPI local JWT authentication.
- Supabase Auth, Clerk, Google OAuth, GitHub OAuth, SMTP, cloud verification and recovery remain inactive for local startup.
- Existing cloud implementation is preserved in the working tree for later review; no cloud resources were changed.
- Local demo launcher: `powershell -NoProfile -ExecutionPolicy Bypass -File .\start_local_demo.ps1`
- Local URL: `http://127.0.0.1:13001`
- Private demo credentials: `.env.demo.local` (ignored; never print or commit).

The cloud runtime file permission issue could not be changed automatically because the execution environment denied ACL modification. It does not block local mode.

Local PostgreSQL connectivity and frontend production validation passed. The managed execution runner removed spawned demo child processes before its final HTTP probe; run the launcher from a normal PowerShell terminal for the persistent demo session. Validation is recorded in `reports/local_restoration_verification.json`.
