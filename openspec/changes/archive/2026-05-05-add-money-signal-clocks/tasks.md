## 1. Money Clock Read Model

- [x] 1.1 Add money signal kind and threshold constants in `domain_types.py` or a focused reporting helper.
- [x] 1.2 Implement active-hypothesis money signal selection from existing signal rows.
- [x] 1.3 Compute clock statuses `fresh`, `cooling`, `stale`, and `missing` with days-since, thresholds, rationale, and next action.
- [x] 1.4 Keep archived-hypothesis money signals out of active clock calculations after pivots.
- [x] 1.5 Add bounded portfolio money-clock listing ordered by urgency and compatible with existing `/today` triage ordering.
- [x] 1.6 Add reporting/domain tests for revenue, preorder, non-money signals, stale thresholds, missing status, bet isolation, and pivot boundaries.

## 2. MCP Resource Updates

- [x] 2.1 Include money signal clock context in `betfolio://today` resource items.
- [x] 2.2 Include active-hypothesis money signal clock context in `betfolio://bets/{slug}`.
- [x] 2.3 Bound MCP money-clock payloads to user-facing fields and exclude raw internal IDs or unrelated records.
- [x] 2.4 Add MCP tests for today clock fields, bet clock fields, privacy shape, and archived money signals after pivot.

## 3. Web Command Center Updates

- [x] 3.1 Add money clock status to `/today` items without removing triage reasons, recommendation nudges, or build/marketing ratio warnings.
- [x] 3.2 Add money clock status, latest paid signal summary, and next action to bet detail.
- [x] 3.3 Update CSS for compact clock labels and responsive layout at desktop and mobile widths.
- [x] 3.4 Add web tests for stale clock rendering, missing clock rendering, detail clock rendering, and preservation of existing triage context.

## 4. Docs and Verification

- [x] 4.1 Update README with accepted money signal kinds and where clocks appear.
- [x] 4.2 Review final diff against project style and AGENTS.md guidance.
- [x] 4.3 Run `uv run ruff format --check .`.
- [x] 4.4 Run `uv run ruff check .`.
- [x] 4.5 Run `uv run mypy src tests`.
- [x] 4.6 Run `uv run pytest`.
