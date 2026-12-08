# CV Analyzer frontend

Phase 13A establishes the Next.js App Router foundation and the shared design system. It is intentionally a visual and integration foundation; authentication, role enforcement, and feature workflows remain for Phase 13B and later.

## Local setup

```powershell
cd frontend
Copy-Item .env.example .env.local
npm.cmd install
npm.cmd run dev
```

The default API URL is `http://127.0.0.1:8000`. Set `NEXT_PUBLIC_API_BASE_URL` in `.env.local` when the FastAPI service uses another local address. Only non-secret public configuration belongs in this file.

## Verification commands

```powershell
npm.cmd run typecheck
npm.cmd run lint
npm.cmd run build
```

## Structure

- `src/app` — App Router pages and route-group layouts.
- `src/components/ui` — accessible, reusable UI primitives styled with Tailwind tokens.
- `src/components/layout` — responsive shell, navigation, and theme controls.
- `src/lib/api` — typed request/error foundation and health queries based on `docs/openapi.json`.
- `src/providers` — TanStack Query and theme providers.

Placeholder content is explicitly labelled and does not represent backend records. Backend authorization remains authoritative; visual navigation is not a security boundary.
