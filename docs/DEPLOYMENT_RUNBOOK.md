---
read_when: Before deploying Betfolio or changing Fly/runtime configuration.
---

# Deployment Runbook

## Scope

Use this runbook for Fly.io test deployments of Betfolio. The current production
shape is one Python process, one Fly Machine, one SQLite volume mounted at
`/data`, and one public HTTPS origin.

## Pre-Deploy Checks

Run the local gate:

```bash
uv run ruff format --check .
uv run ruff check .
uv run mypy src tests
uv run pytest
uv run openspec validate add-web-mcp-authentication
```

Check the deployment config:

```bash
fly config validate
fly apps list
fly volumes list --app betfolio-test
fly secrets list --app betfolio-test
```

Required runtime values:

- `BETFOLIO_DB=/data/betfolio.sqlite3`
- `BETFOLIO_HOST=0.0.0.0`
- `BETFOLIO_PORT=8080`
- `BETFOLIO_PUBLIC_BASE_URL=https://betfolio-test.fly.dev`
- `BETFOLIO_ALLOWED_HOSTS=betfolio-test.fly.dev`
- `BETFOLIO_CSRF_SECRET`
- `BETFOLIO_SESSION_SECRET`
- `BETFOLIO_TOKEN_SECRET`
- mounted volume: `betfolio_auth_data`

For the auth rollout, use a fresh SQLite volume or migrate the existing data
before startup. The app refuses incompatible pre-auth databases instead of
mutating them at boot.

## Deploy

Deploy from the repo root:

```bash
fly deploy --app betfolio-test
```

Watch the release:

```bash
fly status --app betfolio-test
fly checks list --app betfolio-test
fly logs --app betfolio-test
```

## Smoke Checks

```bash
curl -fsS https://betfolio-test.fly.dev/healthz
curl -fsS -I https://betfolio-test.fly.dev/today
curl -fsS https://betfolio-test.fly.dev/.well-known/oauth-protected-resource
curl -fsS https://betfolio-test.fly.dev/.well-known/oauth-authorization-server
```

Expected results:

- `/healthz` returns `ok`.
- `/today` returns a redirect to `/login` for anonymous users.
- protected-resource metadata returns the MCP resource
  `https://betfolio-test.fly.dev/mcp`.
- authorization-server metadata includes authorization, token, registration,
  revocation, and `S256` PKCE support.
- `POST /mcp` without a bearer token returns `401` with `WWW-Authenticate`.

## Rollback

Find recent releases:

```bash
fly releases --app betfolio-test
```

Roll back to the previous known-good release:

```bash
fly releases rollback <version> --app betfolio-test
```

Verify with the same smoke checks. Do not delete the volume during rollback.

## Notes

- Keep `min_machines_running = 1`; MCP Streamable HTTP sessions live in process
  memory.
- Do not scale above one Machine while SQLite uses one local Fly volume.
- Rotating `BETFOLIO_TOKEN_SECRET` invalidates access tokens.
- Rotating `BETFOLIO_SESSION_SECRET` invalidates or disrupts browser sessions.
