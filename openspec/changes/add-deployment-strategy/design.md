## Context

Betfolio is a single-process Python app where FastMCP and Starlette share the same domain service and SQLite database. Local development already works through `uv run betfolio`, but testing ChatGPT MCP connector setup, public portfolio pages, and tunnel-like behavior needs a repeatable remote environment.

The first deployment target is Fly.io. Fly can build from a Dockerfile, route HTTPS traffic to one HTTP service, and attach a persistent volume for SQLite. Fly volume storage is local to a Machine and not a shared distributed filesystem, so the first target should intentionally run as one Machine for test usage. A later Docker Compose target should reuse the same image, command, port, database path, and environment variables.

## Goals / Non-Goals

**Goals:**

- Provide a portable container image for Betfolio.
- Provide a Fly.io test deployment with explicit app config, volume mount, health check, and documented commands.
- Keep runtime settings environment-driven: host, port, MCP path, database path, allowed hosts, CSRF secret, and dev mode.
- Preserve the single-user MCP-first architecture; deployed HTTP traffic still reaches the same shared FastMCP/Starlette app.
- Make deployment verification scriptable enough for local and CI-style checks.

**Non-Goals:**

- No full authentication, user accounts, teams, billing, or multi-tenant deployment.
- No managed Postgres, LiteFS, or multi-region replication in this change.
- No Docker Compose implementation yet; only keep the container contract compatible with it.
- No custom domain automation or production release pipeline.

## Decisions

1. Use one Dockerfile as the portable deployment contract.
   - Rationale: Fly can deploy directly from a Dockerfile, and Docker Compose can later reuse the same image without another packaging path.
   - Alternative considered: Fly buildpacks. Rejected because an explicit Dockerfile is easier to audit and reuse across targets.

2. Run Betfolio through the installed `betfolio` console script inside the container.
   - Rationale: This keeps deployed startup behavior aligned with local runtime settings and avoids a second server entrypoint.
   - Alternative considered: hard-code `uvicorn betfolio.main:app` in the image. Rejected because it bypasses the app's configured startup path and logging.

3. Bind the container to `0.0.0.0` and a single `PORT`, with non-dev mode by default.
   - Rationale: container platforms route traffic to an internal port, while reload/debug behavior must stay off remotely.
   - Alternative considered: keep `127.0.0.1`. Rejected because it is not reachable from the Fly proxy.

4. Store SQLite under a mounted data directory on Fly.
   - Rationale: Fly root filesystems are ephemeral; SQLite data must live on a Fly Volume. The default deployed database path should be `/data/betfolio.sqlite3`.
   - Alternative considered: managed Postgres. Rejected for this test deployment because it adds migration and operating cost before the app needs multi-writer behavior.

5. Add a simple unauthenticated health endpoint if one does not already exist.
   - Rationale: Fly service health checks need a cheap 2xx HTTP path that does not mutate data, require CSRF, or expose private portfolio data.
   - Alternative considered: check `/today`. Rejected because it renders UI and may depend on private app state.

6. Treat Fly as a test environment with documented security boundaries.
   - Rationale: Betfolio now has CSRF and security headers, but no login/session auth. A deployed web UI is therefore only acceptable for controlled testing unless protected by Fly/private networking, a reverse proxy, or a later auth change.
   - Alternative considered: add auth in this change. Rejected to keep deployment unblocked and because auth is a separate product/security decision.

## Risks / Trade-offs

- Single Fly Machine with a volume has downtime during host failure or some deploys -> document test-environment scope and avoid claiming production HA.
- SQLite on one volume does not support multi-machine writes -> keep Fly scale count at one until a database/replication change exists.
- Public URL exposes the private web UI if allowed hosts include it -> document that deployed testing needs a stable CSRF secret and an explicit access-control boundary before real private data is used.
- Health endpoint can reveal service existence -> return only minimal status and no portfolio data.
- Container build can drift from local uv setup -> install from the checked-in project/lockfile and include build verification in tasks.

## Migration Plan

1. Add deployment artifacts without changing local defaults.
2. Build and run the container locally with `BETFOLIO_DB` pointed at a temporary path.
3. Create a Fly app and one persistent volume in the chosen region.
4. Set Fly secrets/environment for CSRF secret, allowed hosts, database path, host, port, MCP path, and dev mode.
5. Deploy with `fly deploy` and verify `/healthz`, `/today`, and `/mcp` discovery behavior.
6. Roll back by redeploying the previous image or destroying the test app; preserve or snapshot the volume before deletion if test data matters.

## Open Questions

- Final Fly app name, organization, and region should be selected during implementation or deployment, not hard-coded into reusable docs.
- Access control for a non-test deployment remains unresolved and should be handled by a later auth/proxy proposal.
