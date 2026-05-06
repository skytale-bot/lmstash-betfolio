## 1. Runtime Readiness

- [x] 1.1 Add a minimal `GET /healthz` route that returns 2xx without CSRF, state mutation, or portfolio data.
- [x] 1.2 Verify deployed runtime settings support `BETFOLIO_HOST=0.0.0.0`, platform-provided `PORT`, `/mcp`, `/data/betfolio.sqlite3`, explicit allowed hosts, stable CSRF secret, and non-dev mode.
- [x] 1.3 Add or update tests for the health endpoint and deployment-relevant settings.

## 2. Container Packaging

- [x] 2.1 Add a root `Dockerfile` that installs Betfolio from the locked uv project and runs the `betfolio` console script.
- [x] 2.2 Add a `.dockerignore` that excludes local databases, caches, virtualenvs, tests artifacts, and planning-only clutter from the image build context.
- [x] 2.3 Build the container locally and verify it serves `/healthz`, `/today`, and `/mcp` with a writable temporary database path.

## 3. Fly.io Test Target

- [x] 3.1 Add `fly.toml` configured for one HTTP service, the internal app port, `/healthz` service check, and a `/data` volume mount.
- [x] 3.2 Document Fly app creation, volume creation, required secrets/environment, deploy command, log inspection, and verification commands.
- [x] 3.3 Document that the Fly target is a single-Machine test environment and must not be scaled horizontally while SQLite uses one local volume.
- [x] 3.4 Document rollback and cleanup steps, including preserving or snapshotting the volume before deleting test data.

## 4. Flexible Deployment Contract

- [x] 4.1 Document the portable container contract for future Docker Compose: image, command, port, `/data` mount, and environment variables.
- [x] 4.2 Keep Docker Compose implementation out of this change while noting the expected future compose service shape.
- [x] 4.3 Ensure README deployment docs distinguish local, Fly test, and future self-hosted/container targets.

## 5. Verification

- [x] 5.1 Run `uv run ruff format --check .`.
- [x] 5.2 Run `uv run ruff check .`.
- [x] 5.3 Run `uv run mypy src tests`.
- [x] 5.4 Run `uv run pytest`.
- [x] 5.5 Run deployment-specific verification: local container build/run plus Fly config sanity checks that do not require deploying to Fly.
- [x] 5.6 Run `uv run openspec validate add-deployment-strategy`.
