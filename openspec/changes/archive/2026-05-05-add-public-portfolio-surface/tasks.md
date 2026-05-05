## 1. Persistence and Domain Contract

- [x] 1.1 Add `VISIBILITY_STATES` and public-safe fallback helpers in `domain_types.py`.
- [x] 1.2 Add `portfolio_profiles` schema/bootstrap migration with single-profile defaults in `db.py`.
- [x] 1.3 Validate bet `visibility` in create/update flows and return `visibility` validation errors for invalid values.
- [x] 1.4 Add tests for valid visibility, invalid visibility, default private visibility, and legacy unknown visibility public fallback.

## 2. Public Profile Service

- [x] 2.1 Add `public_profiles.py` with profile get/update helpers and handle validation.
- [x] 2.2 Add public portfolio read model that allowlists public fields and excludes private bets.
- [x] 2.3 Group public-facing bets into live, building, and parked sections.
- [x] 2.4 Add tests proving private exposure notes, signal notes, next actions, and archived pivot details are redacted.

## 3. Web Routes and Templates

- [x] 3.1 Add `web_public.py` route registration for private profile settings and `/u/{handle}` public profile.
- [x] 3.2 Add private profile settings template with handle, display name, bio, links, enabled flag, validation errors, and public path.
- [x] 3.3 Add public profile template that renders identity, links, grouped public bet cards, and empty states.
- [x] 3.4 Register public/profile routes from `app.py` without expanding existing route bodies.
- [x] 3.5 Add minimal CSS or a split public stylesheet while keeping UI text responsive and non-overlapping.

## 4. Web Behavior Tests

- [x] 4.1 Test disabled profile and unknown handle return not found without private data.
- [x] 4.2 Test enabled profile renders identity, links, and grouped visible bets.
- [x] 4.3 Test `private`, `teaser`, `build-log`, and `public` visibility behavior on public profile cards.
- [x] 4.4 Test private settings save, handle validation, and form value preservation.
- [x] 4.5 Test bet detail rejects invalid visibility and keeps the bet unpublished.

## 5. Docs and Verification

- [x] 5.1 Update README public portfolio section and any relevant workflow docs.
- [x] 5.2 Update `waves.md` status/notes if implementation completes this change.
- [x] 5.3 Review the final diff against project style and AGENTS.md guidance.
- [x] 5.4 Run `uv run ruff format --check .`.
- [x] 5.5 Run `uv run ruff check .`.
- [x] 5.6 Run `uv run mypy src tests`.
- [x] 5.7 Run `uv run pytest`.
