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
- `BETFOLIO_MCP_PATH`: MCP endpoint path, default `/mcp`
- `BETFOLIO_ALLOWED_HOSTS`: comma-separated Host header allowlist
- `BETFOLIO_CSRF_SECRET`: stable CSRF signing secret for long-running or tunneled servers
- `BETFOLIO_LOG_LEVEL`: stdlib log level, default `INFO`

## ChatGPT MCP Setup

ChatGPT needs a public HTTPS URL for the MCP endpoint during connector setup.

1. Start Betfolio locally.
2. Expose the local server with a tunnel such as ngrok or Cloudflare Tunnel.
3. In ChatGPT developer mode, create a connector with the public URL ending in `/mcp`.

Example connector URL:

```text
https://example-tunnel.ngrok.app/mcp
```

Keep the web UI local unless the tunnel or reverse proxy adds access control.
Betfolio protects browser form submissions with CSRF tokens and security headers,
but it does not include user login or session auth yet.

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
- MCP exposes extraction through `extract_win`, application through
  `apply_playbook`, and read context through `betfolio://playbooks`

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
uv export --extra dev --format requirements-txt --no-hashes --no-emit-project --locked --output-file /tmp/betfolio-requirements-audit.txt
uvx pip-audit --disable-pip --no-deps -r /tmp/betfolio-requirements-audit.txt
```
