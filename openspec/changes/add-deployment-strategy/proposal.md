## Why

Betfolio currently runs well as a local MCP/web app, but testing ChatGPT connector and public portfolio behavior needs a repeatable deployed environment. Fly.io is the first target because it can run a small Python web service quickly, while the deployment shape should stay portable enough for a later Docker Compose target.

## What Changes

- Add a deployment strategy that packages Betfolio as a containerized Starlette/FastMCP service.
- Introduce Fly.io deployment artifacts for a test environment, including persistent SQLite storage, runtime environment variables, health checks, and documented deployment commands.
- Keep the runtime configurable through the existing settings model so Docker Compose or another container host can reuse the same image and environment contract later.
- Document security boundaries for deployed testing: stable CSRF secret, allowed hosts, non-dev mode, MCP path, database volume, and the current lack of user login/session auth.
- Defer production-grade auth, multi-user tenancy, managed database migration, Docker Compose implementation, custom domains, and automated release pipelines.

## Capabilities

### New Capabilities
- `deployment-targets`: Deployable runtime packaging, Fly.io test environment setup, portable environment contract, persistence, health checks, and deployment documentation.

### Modified Capabilities

## Impact

- Affected code: runtime entrypoint/config only if needed for container health checks, host/port binding, or Fly.io compatibility.
- Affected artifacts: Dockerfile/container metadata, Fly.io config, deployment docs, and tests for deployment-relevant configuration.
- Affected systems: local development remains unchanged; Fly.io becomes the first remote test environment; Docker Compose remains a future compatible target rather than an implementation requirement.
- Dependencies: prefer no new runtime dependencies unless required for reliable health checks or deployment ergonomics.
