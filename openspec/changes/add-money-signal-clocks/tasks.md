## 1. Money Clock Read Model

- [ ] 1.1 Add money signal kind and threshold constants in `domain_types.py` or a focused reporting helper.
- [ ] 1.2 Implement active-hypothesis money signal selection from existing signal rows.
- [ ] 1.3 Compute clock statuses `fresh`, `cooling`, `stale`, and `missing` with days-since, thresholds, rationale, and next action.
- [ ] 1.4 Keep archived-hypothesis money signals out of active clock calculations after pivots.
- [ ] 1.5 Add bounded portfolio money-clock listing ordered by urgency and compatible with existing `/today` triage ordering.
- [ ] 1.6 Add reporting/domain tests for revenue, preorder, non-money signals, stale thresholds, missing status, bet isolation, and pivot boundaries.

## 2. MCP Resource Updates

- [ ] 2.1 Include money signal clock context in `betfolio://today` resource items.
- [ ] 2.2 Include active-hypothesis money signal clock context in `betfolio://bets/{slug}`.
- [ ] 2.3 Bound MCP money-clock payloads to user-facing fields and exclude raw internal IDs or unrelated records.
- [ ] 2.4 Add MCP tests for today clock fields, bet clock fields, privacy shape, and archived money signals after pivot.

## 3. Web Command Center Updates

- [ ] 3.1 Add money clock status to `/today` items without removing triage reasons, recommendation nudges, or build/marketing ratio warnings.
- [ ] 3.2 Add money clock status, latest paid signal summary, and next action to bet detail.
- [ ] 3.3 Update CSS for compact clock labels and responsive layout at desktop and mobile widths.
- [ ] 3.4 Add web tests for stale clock rendering, missing clock rendering, detail clock rendering, and preservation of existing triage context.

## 4. Docs and Verification

- [ ] 4.1 Update README with accepted money signal kinds and where clocks appear.
- [ ] 4.2 Review final diff against project style and AGENTS.md guidance.
- [ ] 4.3 Run `uv run ruff format --check .`.
- [ ] 4.4 Run `uv run ruff check .`.
- [ ] 4.5 Run `uv run mypy src tests`.
- [ ] 4.6 Run `uv run pytest`.
