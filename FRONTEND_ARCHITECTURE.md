# Frontend architecture — Phase 13A

The frontend is a Next.js App Router application under `frontend/` with strict TypeScript. It is separated from the Python backend and uses `NEXT_PUBLIC_API_BASE_URL` for the non-secret API origin.

## Boundaries

- `src/app` owns routes, route-group layouts, metadata, and page composition.
- `src/components` owns reusable presentation and layout primitives.
- `src/lib/api` owns HTTP transport, status-aware errors, health queries, and query-key conventions.
- `src/providers` owns TanStack Query and theme context.
- `src/features` is reserved for feature slices added after the foundation; no feature workflow is claimed complete here.

The backend contract is the source of truth: `docs/openapi.json`, `API_ENDPOINTS.json`, and `API_REFERENCE.md`. The current health page calls only `/health` and `/health/database`. Authentication is not implemented in Phase 13A, and no token is persisted in browser storage.

## Route foundations

`/` is the public landing page, `/login` is a clearly marked authentication placeholder, `/candidate` is the candidate workspace preview, `/employer` and `/admin` provide visual role-oriented shells, and `/health` is a live backend connectivity view. These route layouts do not enforce authorization.
