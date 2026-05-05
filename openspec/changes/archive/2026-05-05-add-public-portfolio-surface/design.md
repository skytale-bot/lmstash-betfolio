## Context

Betfolio already stores `bets.visibility` and supports the `turn-public` decision, but those fields do not yet create a public distribution surface. The current app is local-first, single-user, FastMCP-mounted Starlette with shared domain services and server-rendered HTML. The next wave should expose selected portfolio artifacts without adding auth, a separate frontend app, or social publishing.

The main architectural pressure is file size. `app.py`, `reporting.py`, and `styles.css` are at the project limit, so this wave should add narrow modules instead of growing the current route/read-model files.

## Goals / Non-Goals

**Goals:**

- Add a single-founder public profile at `/u/{handle}`.
- Add editable profile settings in the private web command center.
- Define and validate bet visibility values used by public rendering.
- Build a privacy-safe public read model that only returns selected public fields.
- Keep public portfolio routes independent from MCP private resources.
- Cover profile settings, visibility filtering, and redaction with tests.

**Non-Goals:**

- No custom domains, auth, teams, billing, or multi-user publishing workflow.
- No build-log entry publishing in this wave.
- No automatic posting to X, Reddit, LinkedIn, blogs, or search indexes.
- No generated marketing copy.
- No graph view or public analytics.

## Decisions

1. **Use a `portfolio_profiles` table instead of environment-only settings.**

   Rationale: profile settings are user-editable product state and should live beside bets in SQLite. This keeps local-first behavior and avoids hidden configuration drift.

   Alternative considered: use environment variables for handle/name/bio. Rejected because the web UI needs to edit settings and tests should not depend on process environment.

2. **Create `public_profiles.py` for profile persistence and public read models.**

   Rationale: public read behavior has different privacy rules than `reporting.py`. A dedicated module makes redaction auditable and keeps the existing read-model file from growing further.

   Alternative considered: add public methods to `ReportingMixin`. Rejected because public rendering is a separate privacy boundary and `reporting.py` is already over the target file size.

3. **Create `web_public.py` for profile settings and public profile routes.**

   Rationale: route registration is already split for flywheel, playbooks, and recommendations. Keeping public routes in their own module avoids expanding `app.py`.

   Alternative considered: define routes directly in `app.py`. Rejected due to file-size pressure and weaker ownership boundaries.

4. **Treat visibility as a domain enum.**

   Rationale: public publishing depends on exact values. Unknown visibility strings should be rejected instead of silently leaking or hiding content.

   Alternative considered: keep visibility as free text. Rejected because public exposure needs predictable privacy behavior.

5. **Render public pages from server templates.**

   Rationale: the current UI is Jinja2 plus plain CSS. A server-rendered public page has no new dependency, works locally, and matches current architecture.

   Alternative considered: introduce a SPA or static generator. Rejected because this wave needs a small public surface, not a new frontend stack.

6. **Keep MCP unchanged for this wave.**

   Rationale: MCP resources are private operational context. Public profile rendering is a web distribution surface. Adding MCP tools can come later if profile editing from ChatGPT becomes necessary.

   Alternative considered: add MCP profile tools immediately. Rejected to keep Wave 4A small and avoid expanding privacy surface.

## Risks / Trade-offs

- Public profile accidentally exposes private evidence -> use a dedicated public read model with allowlisted fields and tests asserting hidden private text is absent.
- Empty profile creates confusing public route behavior -> require `public_enabled` and a handle before `/u/{handle}` returns a profile.
- Build-log visibility name implies entries before publishing exists -> in this wave, `build-log` means the bet can appear publicly with limited card detail; actual build-log entries remain out of scope.
- Existing databases have arbitrary visibility strings -> migration should preserve existing rows but validation should reject new invalid writes; public read model should treat unknown values as private.
- CSS file is at size limit -> add only minimal public styles or split a new stylesheet if implementation needs substantial public design work.

## Migration Plan

- Add `portfolio_profiles` with a single local profile row and default `public_enabled = 0`.
- Add domain constants for allowed visibility values.
- Add validation for create/update bet visibility.
- Backfill missing or empty profile values only through defaults; do not publish by default.
- Rollback is safe by leaving the extra table unused and setting all bets to private if needed.

## Open Questions

- Public handle default: likely `sergey` or a generated local default, but implementation can require explicit setup before publishing.
- Profile links format: store JSON list of label/url pairs for this wave unless a simpler newline format proves easier in the private form.
