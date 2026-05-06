## ADDED Requirements

### Requirement: Portable container image
The system SHALL provide a container image that runs the Betfolio FastMCP/Starlette application through the same runtime entrypoint used by local execution.

#### Scenario: Container starts Betfolio
- **WHEN** the container is built and started with a writable database path and required environment variables
- **THEN** the application listens on the configured host and port and serves the web UI and MCP endpoint from the same process

#### Scenario: Container keeps local development unchanged
- **WHEN** a developer runs Betfolio locally with `uv run betfolio`
- **THEN** local startup behavior remains compatible with the documented local workflow

### Requirement: Runtime environment contract
The system SHALL document and support deployment configuration through environment variables for database path, host, port, MCP path, allowed hosts, CSRF secret, and dev mode.

#### Scenario: Deployed runtime uses explicit environment
- **WHEN** Betfolio runs in a deployed container
- **THEN** it uses environment-provided host, port, database path, MCP path, allowed hosts, CSRF secret, and non-dev mode

#### Scenario: Future targets reuse the contract
- **WHEN** a later Docker Compose target is added
- **THEN** it can reuse the same image command, port, volume path, and environment variable contract without changing application code

### Requirement: Fly.io test deployment
The system SHALL provide Fly.io deployment configuration for a single-machine test environment with HTTP routing to the Betfolio app.

#### Scenario: Fly app routes web traffic
- **WHEN** the Fly app is deployed with the provided configuration
- **THEN** HTTPS traffic routes to the configured internal HTTP port and the `/today` web route is reachable

#### Scenario: Fly app exposes MCP endpoint
- **WHEN** the Fly app is deployed with the provided MCP path
- **THEN** the configured `/mcp` endpoint is reachable for ChatGPT connector testing

### Requirement: Persistent SQLite storage
The system SHALL configure Fly.io deployment to store the SQLite database on a mounted persistent volume instead of the ephemeral container filesystem.

#### Scenario: Database path uses mounted volume
- **WHEN** Betfolio runs on Fly.io
- **THEN** the configured database path points under the mounted volume directory

#### Scenario: Single-machine constraint is documented
- **WHEN** deployment documentation describes Fly.io persistence
- **THEN** it states that the SQLite volume target is for one Machine and is not a multi-writer or high-availability database setup

### Requirement: Deployment health checks
The system SHALL provide a lightweight health check endpoint and configure Fly.io to use it for service readiness.

#### Scenario: Health endpoint returns readiness
- **WHEN** a health checker requests the health endpoint
- **THEN** the system returns a 2xx response without requiring CSRF, mutating state, or exposing portfolio data

#### Scenario: Fly uses health check
- **WHEN** Fly.io deploys or routes the app
- **THEN** Fly can verify the service through the configured health check path

### Requirement: Deployment documentation
The system SHALL document Fly.io setup, deploy, verification, rollback, and cleanup steps.

#### Scenario: Developer deploys test environment
- **WHEN** a developer follows the deployment docs
- **THEN** they can create the Fly app, create or attach a volume, set required secrets/environment, deploy, and verify web and MCP access

#### Scenario: Developer understands security boundary
- **WHEN** a developer reads the deployment docs
- **THEN** the docs state that deployed Betfolio is suitable for controlled testing only unless protected by external access control or a future authentication capability
