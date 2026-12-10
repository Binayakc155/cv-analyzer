# Design Skills Integration Guide

Phase 13I-A adds project-scoped design guidance for the existing Next.js application. The skills are reference and agent-instruction payloads only; this phase does not redesign the product or change backend, authentication, database, model, or Playwright code.

## Installed skills

All skills are installed under `.codex/skills/` and each selected payload has a valid `SKILL.md` frontmatter name.

| Skill | Source and pinned commit | License | Intended use | Invocation |
|---|---|---|---|---|
| `design-taste-frontend` | [Leonxlnx/taste-skill](https://github.com/Leonxlnx/taste-skill), `952435f63acece7d2fcb4b4d3c1786c1c43603e0` | MIT | Existing-site redesigns, SaaS/product composition, typography, responsive layout, real-browser finish checks | `$design-taste-frontend` |
| `impeccable` | [pbakaus/impeccable](https://github.com/pbakaus/impeccable), `5f7b3e4c922757b79124fa13dd83a3defc0f6114` | Apache-2.0 | Accessibility, layout, color, typography, responsive quality, UI critique and hardening | `$impeccable` |
| `emil-design-eng` | [emilkowalski/skills](https://github.com/emilkowalski/skills), `fba220cc17cf5699e925e6b7eac006c36eed0d00` | MIT | General design-engineering polish and interaction decisions | `$emil-design-eng` |
| `animate` | same Emil source commit | MIT | Purposeful animation implementation | `$animate` |
| `review-animations` | same Emil source commit | MIT | Strict motion and accessibility review | `$review-animations` |
| `improve-animations` | same Emil source commit | MIT | Whole-codebase motion audit and prioritized improvements | `$improve-animations` |
| `animation-performance` | same Emil source commit | MIT | Frame-budget and animation performance review | `$animation-performance` |

The Taste payload is the largest install because it includes its offline design assets and references. No model, dataset, resume, or application runtime artifact was added.

## Official installation commands

These are the upstream commands identified during review. The commands below were not all executed because some install provider plugins or hooks; the project-local files were installed with the reviewed Codex skill installer instead.

```powershell
# Taste: upstream skill CLI
npx skills add https://github.com/Leonxlnx/taste-skill --skill "design-taste-frontend"

# Impeccable: upstream project-scope installer
npx impeccable install --providers=codex --scope=project
# After a new Codex session, the upstream workflow uses:
$impeccable init

# Emil: upstream skill CLI
npx skills@latest add emilkowalski/skills

# Playwright: only for a new project; this project already has it
npm install --save-dev @playwright/test
npx playwright install
```

For this repository, the no-hook installation used the local Codex helper with `--dest .codex\skills` and selected paths only. The Impeccable `.codex/hooks.json` was intentionally excluded.

## Security and permissions

- No automatic Codex, Claude, Cursor, Copilot, or other hooks are enabled. `.codex/hooks.json` and `.agents/hooks.json` are absent.
- The Impeccable launcher can download a version-pinned engine on first invocation and runs it with the agent environment and network access. It was not invoked in Phase 13I-A, so no engine was downloaded.
- The upstream Impeccable hook requires explicit approval through Codex `/hooks`; do not enable it without reviewing the command and approving the additional permission.
- No telemetry, API key, external AI provider, or project credential was configured.
- Taste’s scripts may use Chrome/Edge/Chromium and optional `ffmpeg`; fetching additional photographs or icons uses network access. Use only approved, non-sensitive assets.
- Never send resume files, private candidate information, credentials, or database contents to these tools or their external asset services.
- The installed skills are instructions and helper assets. They do not authorize changing the application automatically. Run a skill only for an explicitly approved design task.

## Compatibility

- Windows PowerShell and VS Code: the payloads are plain files. Impeccable includes a Windows `.cmd` launcher; Taste documents Git Bash links/junctions for its optional repository installer.
- Node.js 22.14.0 and npm 10.9.2 are present. Taste requires Node 22+; the current runtime satisfies that requirement. Impeccable declares Node >=18.19.0 and warns that its development environment prefers >=22.18.0; the current runtime is within the engine range but below that advisory version. Emil’s selected skills are Markdown instructions and have no runtime dependency.
- Existing Playwright remains `@playwright/test` 1.55.1 with Chromium 140.0.7339.186, base URL port 13000, backend port 18000, one worker, and the isolated Phase 13H test database. No Playwright package, lockfile, configuration, port, or test database was changed.
- Start a new Codex session or reload the project after installation so project-level `.codex/skills` entries can enter the session skill catalog. The current session’s static available-skill list is not a live discovery test.

## Existing verification commands

```powershell
cd frontend
npm.cmd run typecheck
npm.cmd run lint
npm.cmd run build
npm.cmd run test:e2e
```

The Phase 13H browser harness remains the source of truth for browser verification. Phase 13I-A did not rerun browser workflows or alter their isolated services; it verified the package/configuration remained present and unchanged.

## Scope boundary

Phase 13I-A stops after installation, review, discovery preparation, and documentation. No website redesign, dependency upgrade, hook activation, model change, backend change, authentication change, database change, or Phase 14 work is included.
