# Betfolio

MCP-native Small Bets OS for keeping portfolio apps tied to distribution, evidence, and decisions.

## Run Locally

```bash
uv sync --extra dev
uv run betfolio
```

The web UI runs at `http://127.0.0.1:8000`.

## ChatGPT MCP Setup

ChatGPT needs a public HTTPS URL for the MCP endpoint during connector setup.

1. Start Betfolio locally.
2. Expose the local server with a tunnel such as ngrok or Cloudflare Tunnel.
3. In ChatGPT developer mode, create a connector with the public URL ending in `/mcp`.

Example connector URL:

```text
https://example-tunnel.ngrok.app/mcp
```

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
- the dashboard is read-only and does not create recommendations yet
- MCP exposes the same bounded context through `betfolio://flywheel`

## Useful Commands

```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy src tests
```
