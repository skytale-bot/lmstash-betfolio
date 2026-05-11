# Betfolio

MCP-native Small Bets OS for keeping portfolio apps tied to distribution, evidence, and decisions.

## Run Locally

```bash
uv sync --extra dev
uv run betfolio
```

The web UI runs at `http://127.0.0.1:8000`.
Auto-reload is off by default; run with `BETFOLIO_DEV=1 uv run betfolio`
when you want development reloads.

Useful runtime settings:

- `BETFOLIO_DB`: SQLite path, default `.betfolio/betfolio.sqlite3`
- `BETFOLIO_HOST` / `BETFOLIO_PORT`: bind address and port
- `BETFOLIO_PUBLIC_BASE_URL`: externally reachable base URL used for OAuth metadata
- `BETFOLIO_MCP_PATH`: MCP endpoint path, default `/mcp`
- `BETFOLIO_ALLOWED_HOSTS`: comma-separated Host header allowlist
- `BETFOLIO_CORS_ORIGINS`: comma-separated browser origins allowed to call MCP over HTTP
- `BETFOLIO_CSRF_SECRET`: stable CSRF signing secret for long-running or tunneled servers
- `BETFOLIO_SESSION_SECRET`: stable browser session signing secret
- `BETFOLIO_TOKEN_SECRET`: stable OAuth access-token signing secret
- `BETFOLIO_OAUTH_SCOPES`: comma-separated scopes, default `betfolio.read,betfolio.write`
- `BETFOLIO_LOG_LEVEL`: stdlib log level, default `INFO`

## ChatGPT MCP Setup

ChatGPT needs a registered Betfolio web account and a public HTTPS URL for the
MCP endpoint during connector setup.

1. Start Betfolio locally.
2. Register or log in through the Betfolio web UI.
3. Expose the local server with a tunnel such as ngrok or Cloudflare Tunnel.
4. Set `BETFOLIO_PUBLIC_BASE_URL` to the tunnel/deployment origin.
5. Open `/chatgpt/connect` and copy the MCP URL, issuer, resource, and scopes.
6. In ChatGPT developer mode, create a connector with the public URL ending in `/mcp`.

Example connector URL:

```text
https://example-tunnel.ngrok.app/mcp
```

ChatGPT discovers Betfolio OAuth metadata from:

- `/.well-known/oauth-protected-resource`
- `/.well-known/oauth-authorization-server`
- `/oauth/register`, `/oauth/authorize`, `/oauth/token`, and `/oauth/revoke`

Dynamic client registration accepts ChatGPT redirect hosts plus local development
redirects only. The authorization screen shows the redirect origin before consent.
MCP requests to `/mcp` require OAuth bearer tokens; read resources require
`betfolio.read`, while mutating tools require `betfolio.write`. Anonymous private
web routes redirect to login; public profile routes under `/u/{handle}` stay
anonymous.

ChatGPT can read portfolio context through plain MCP tools as well as resource
URIs. Use read tools for natural-language requests and resources when a caller
already knows the `betfolio://` URI:

- `list_bets`, `get_bet`, and `get_today_queue` read portfolio and triage context
- `list_tags`, `list_playbooks`, `list_assets`, and `get_asset` read reusable context
- `list_recommendations` and `get_flywheel` read reusable-learning suggestions
- mutating tools keep existing names such as `create_bet`, `log_exposure`,
  `record_signal`, `pivot_bet`, `create_playbook`, `create_asset`, and
  `apply_recommendation_nudge`

### Local OAuth/MCP Inspector Runbook

1. Run Betfolio with stable local secrets:

   ```bash
   BETFOLIO_CSRF_SECRET=local-csrf \
   BETFOLIO_SESSION_SECRET=local-session \
   BETFOLIO_TOKEN_SECRET=local-token \
   uv run betfolio
   ```

2. Register in the web UI and create a bet.
3. Start MCP Inspector against the public/tunneled `/mcp` URL.
4. Complete the OAuth authorization-code + PKCE flow in the browser.
5. Verify `betfolio://today` and `create_bet` use only the linked account.
6. Revoke the refresh token through `/oauth/revoke` or reconnect with a new flow.

## Deployment

Betfolio can run as one containerized Python process. The container contract is:

Runbook: [docs/DEPLOYMENT_RUNBOOK.md](docs/DEPLOYMENT_RUNBOOK.md).
Post-release checks: [docs/POST_RELEASE_TESTING.md](docs/POST_RELEASE_TESTING.md).

- command: `betfolio`
- internal port: `8080`
- persistent data path: `/data`
- SQLite path: `BETFOLIO_DB=/data/betfolio.sqlite3`
- MCP endpoint: `BETFOLIO_MCP_PATH=/mcp`
- non-dev runtime: `BETFOLIO_DEV=0`
- bind address: `BETFOLIO_HOST=0.0.0.0`
- trusted hosts: `BETFOLIO_ALLOWED_HOSTS=<public-host>`
- optional MCP browser clients: `BETFOLIO_CORS_ORIGINS=<origin-list>`
- stable CSRF secret: `BETFOLIO_CSRF_SECRET=<random-secret>`
- stable session secret: `BETFOLIO_SESSION_SECRET=<random-secret>`
- stable OAuth token secret: `BETFOLIO_TOKEN_SECRET=<random-secret>`
- public HTTPS origin: `BETFOLIO_PUBLIC_BASE_URL=https://<host>`
- clean auth rollout: deploy with a fresh SQLite volume or migrate data before startup

Local container smoke test:

```bash
docker build -t betfolio:local .
docker run --rm -p 8080:8080 \
  -e BETFOLIO_ALLOWED_HOSTS=127.0.0.1,localhost \
  -e BETFOLIO_CSRF_SECRET=local-dev-secret \
  -v betfolio-local-data:/data \
  betfolio:local
```

Then verify:

```bash
curl -fsS http://127.0.0.1:8080/healthz
curl -fsS http://127.0.0.1:8080/today >/dev/null
```

### Fly.io Test Environment

`fly.toml` is configured as a single-Machine test deployment with one mounted
SQLite volume at `/data`. The test target keeps one Machine running because MCP
Streamable HTTP sessions live in process memory. Before deploying, choose an app
name and region:

```bash
fly apps create <app-name>
fly volumes create betfolio_data --app <app-name> --region <region> --size 1
```

Update `fly.toml` or deploy with `-a <app-name>`. Make sure both
`BETFOLIO_ALLOWED_HOSTS` and the health check `Host` header match the public
host, usually `<app-name>.fly.dev`. Set `BETFOLIO_PUBLIC_BASE_URL` to the HTTPS
origin, for example `https://<app-name>.fly.dev`.

Set stable CSRF, session, and OAuth token secrets:

```bash
fly secrets set --app <app-name> \
  BETFOLIO_CSRF_SECRET="$(openssl rand -hex 32)" \
  BETFOLIO_SESSION_SECRET="$(openssl rand -hex 32)" \
  BETFOLIO_TOKEN_SECRET="$(openssl rand -hex 32)"
```

If this deployment already has pre-auth SQLite data, use a fresh volume for the
auth rollout or migrate the data before startup. The app refuses incompatible
pre-auth databases instead of mutating them at boot.

Deploy:

```bash
fly deploy --app <app-name>
```

Verify:

```bash
fly checks list --app <app-name>
fly logs --app <app-name>
curl -fsS https://<app-name>.fly.dev/healthz
curl -fsS -I https://<app-name>.fly.dev/today
```

Use `https://<app-name>.fly.dev/mcp` for ChatGPT connector testing after
registering through the web UI and opening `/chatgpt/connect`.
For MCP Inspector, keep `BETFOLIO_CORS_ORIGINS` limited to the local Inspector
origins you use, for example `http://localhost:6274,http://127.0.0.1:6274`.
If you enable Fly autostop later, reconnect Inspector after every Machine
restart so it gets a fresh MCP session ID.

Important boundaries:

- This Fly target is for controlled testing. Betfolio now has first-party web
  sessions and OAuth bearer-token MCP auth, but the OAuth server is intentionally
  minimal and first-party.
- Keep secrets stable across restarts. Rotating `BETFOLIO_TOKEN_SECRET` revokes
  outstanding access tokens; rotating `BETFOLIO_SESSION_SECRET` may require web
  users to log in again.
- Do not scale this Fly app above one Machine while SQLite uses a single local
  Fly Volume. This is not a multi-writer or high-availability database setup.
- For rollback, redeploy the previous image or commit. Preserve test data by
  keeping or snapshotting the Fly Volume before destroying the app.
- For cleanup, check both app and volume resources; deleting a Fly app does not
  necessarily delete persistent data you may want to keep or remove separately.

### Future Docker Compose Target

Docker Compose should reuse the same image contract instead of introducing a
second runtime path:

- one web service built from `Dockerfile`
- port mapping to container `8080`
- a named volume mounted at `/data`
- the same `BETFOLIO_*` environment variables
- no horizontal scaling until persistence moves beyond single-writer SQLite

This change intentionally does not add `docker-compose.yml`; it keeps the image
and environment contract ready for that target.

## Pivot Workflow

Each bet has one active hypothesis. Editing evidence refines the current hypothesis.
Use a pivot when audience, pain, price, or channel changes enough that the old
assumption should become history.

Pivoting a bet:

- archives the current hypothesis with a reason and optional outcome
- creates the next active hypothesis version
- keeps old exposure/signal entries attached to the archived hypothesis
- starts new exposure/signal tracking against the active hypothesis

## Taxonomy Tags

Audience and channel tags make bets comparable across the portfolio while keeping
the free-text audience and channel fields available for sharper notes.

- enter tags as comma-separated values, for example `solo founders, indie hackers`
- tags are normalized to reusable slugs such as `solo-founders`
- active hypothesis tags show on `/today`, `/bets`, and bet detail
- exposure and signal forms can carry event-specific tags
- MCP exposes tags through `betfolio://tags` and the `set_hypothesis_tags` tool

## Playbook Extraction

Playbooks turn a successful channel, offer, pricing test, or launch move into a
recipe that can be reused on another bet.

- seeded default playbooks stay read-only and available on fresh workspaces
- extracted playbooks link back to their source bet, active hypothesis, and
  optional exposure or signal
- extraction copies the active hypothesis tags unless replacement tags are
  provided
- applied playbooks are recorded as notes against the bet's active hypothesis
- the web UI exposes playbooks at `/playbooks` and from bet detail
- MCP exposes standalone creation through `create_playbook`, extraction through
  `extract_win`, application through `apply_playbook`, and read context through
  `betfolio://playbooks`

## Flywheel Dashboard

The flywheel dashboard turns portfolio memory into a reusable learning surface.

- `/flywheel` shows repeated audience/channel tags, strong signals, failed
  hypotheses, reusable playbooks, and recent playbook applications
- filters support tag, stage, status, decision, and signal weight
- recommendation nudges connect active/parked bets to reusable playbooks and failed
  hypothesis warnings based on overlapping audience/channel tags
- playbook nudges can be applied from `/today` or `/flywheel`
- low-value nudges can be dismissed so they stop appearing in daily triage
- MCP exposes the same bounded context through `betfolio://flywheel`

## Recommendation Nudges

Nudges turn flywheel memory into the next distribution move.

- playbook nudges suggest a proven or seeded playbook for a bet with shared tags
- warning nudges surface archived failed hypotheses with overlapping tags
- every nudge includes matched tags, a rationale, a score, and a next action
- MCP exposes nudges through `betfolio://recommendations`, includes them in
  `betfolio://today`, and supports `dismiss_recommendation_nudge` and
  `apply_recommendation_nudge`

## Money Signal Clocks

Money clocks keep paid evidence fresh instead of letting old revenue hide stale
pricing proof.

- accepted money signal kinds are `revenue`, `preorder`, `paid`, `paid-pilot`,
  `subscription`, and `paid-consulting`
- clocks are scoped to the active hypothesis, so a pivot starts a new paid
  evidence clock without deleting older signals
- `/today` and bet detail show `fresh`, `cooling`, `stale`, or `missing` clock
  status with rationale and next action
- `betfolio://today` and `betfolio://bets/{slug}` include the same bounded clock
  context for ChatGPT triage

## Build/Marketing Ratio

The ratio monitor makes builder bias visible before a bet drifts too far from
market contact.

- log build sessions from bet detail with minutes, summary, optional notes, and
  optional timestamp
- MCP exposes the same workflow through `log_build_session`
- build sessions stay linked to the active hypothesis at log time, so pivots reset
  the active ratio without deleting history
- `/today` and bet detail show recent build minutes, recent exposure count, and a
  warning when build work outpaces marketing
- `betfolio://today` and `betfolio://bets/{slug}` include the same ratio context
  for ChatGPT triage

## Asset Library

The asset library stores reusable material that should make the next bet faster.

- assets can be code, copy, pricing, launch, template, research, or other text/link
  material
- assets can link to source bets, hypotheses, playbooks, exposures, signals,
  decisions, and build-log entries without copying private notes by default
- audience and channel tags make assets discoverable by market context
- `/assets` lists, filters, creates, edits, and archives reusable assets
- bet detail can create assets linked to the current bet and active hypothesis
- `/flywheel` includes reusable assets alongside playbooks, signals, failures, and
  recommendations
- MCP exposes assets through `betfolio://assets`, `betfolio://assets/{slug}`,
  `create_asset`, `edit_asset`, and `archive_asset`
- list resources return bounded summaries; full asset content appears only on
  single-asset reads

## Public Portfolio

The public portfolio turns selected bets into a lightweight distribution surface.

- edit profile settings at `/profile`
- enable the profile before `/u/{handle}` is public
- create build-log drafts from bet detail manually or from recent exposure,
  signal, and decision events
- publish or unpublish build-log entries from bet detail without deleting history
- bet visibility controls what appears publicly:
  - `private` stays hidden
  - `teaser` shows a limited public card
  - `build-log` shows published build-log entries without exposing full evidence
  - `public` shows public-safe audience, pain, channel, price, tags, decision type,
    and published build-log entries
- exposure notes, signal notes, raw references, next actions, and archived pivot history
  stay private
- source-event drafts copy only safe summaries; user-written public title/body is
  the only copy shown publicly
- custom domains and social posting are not included yet

## Useful Commands

```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy src tests
docker build -t betfolio:local .
uv export --extra dev --format requirements-txt --no-hashes --no-emit-project --locked --output-file /tmp/betfolio-requirements-audit.txt
uvx pip-audit --disable-pip --no-deps -r /tmp/betfolio-requirements-audit.txt
```
