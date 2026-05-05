## 1. Shared Flywheel Read Model

- [x] 1.1 Add focused reporting tests for `service.flywheel()` empty state, summary sections, repeated tags, strong signals, failed hypotheses, playbooks, and applications
- [x] 1.2 Implement the shared `flywheel()` read model using existing bets, hypotheses, signals, tags, playbooks, decisions, and playbook applications
- [x] 1.3 Add filter handling for `tag`, `stage`, `status` or `decision`, and `weight`
- [x] 1.4 Ensure flywheel payload entries expose user-facing fields only and omit raw internal IDs/join metadata

## 2. MCP Resource

- [x] 2.1 Add `betfolio://flywheel` to MCP resource registration
- [x] 2.2 Add MCP tests for resource discovery and reading flywheel sections
- [x] 2.3 Add MCP privacy assertions that flywheel payloads exclude internal IDs and join metadata

## 3. Web Dashboard

- [x] 3.1 Add `/flywheel` route that passes query filters into the shared read model
- [x] 3.2 Add Flywheel navigation state in the base template
- [x] 3.3 Create the `flywheel.html` template with sections for summary, repeated tags, strong signals, failed hypotheses, playbooks, and applications
- [x] 3.4 Add compact filter controls for tag, stage, status/decision, and weight
- [x] 3.5 Add CSS for the dashboard while preserving responsive/no-overlap behavior
- [x] 3.6 Add web tests for page render, navigation, and tag/stage filter behavior

## 4. Docs And Roadmap

- [x] 4.1 Update `README.md` with the Flywheel dashboard and `betfolio://flywheel` MCP resource
- [x] 4.2 Update `waves.md` to mark `add-flywheel-dashboard` as the active/completed wave once implementation status is known

## 5. Verification

- [x] 5.1 Run `uv run ruff format --check .`
- [x] 5.2 Run `uv run ruff check .`
- [x] 5.3 Run `uv run mypy src tests`
- [x] 5.4 Run `uv run pytest`
- [x] 5.5 Review the code diff and update docs again if behavior/API details changed during implementation
