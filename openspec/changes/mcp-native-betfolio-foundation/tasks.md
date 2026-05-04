## 1. Project Foundation

- [x] 1.1 Initialize the application package using the repo's chosen Python runtime and dependency manager.
- [x] 1.2 Add FastMCP, web server, template rendering, SQLite persistence, validation, and test dependencies.
- [x] 1.3 Create the application module layout for domain models, persistence, services, MCP server, web routes, templates, static assets, and tests.
- [x] 1.4 Add configuration for database path, server host/port, MCP endpoint, and development mode.

## 2. Bet Ledger Domain

- [x] 2.1 Implement persistence models and migrations/bootstrap for bets, exposures, signals, decisions, and playbooks.
- [x] 2.2 Implement bet creation and update services with slug uniqueness and evidence field validation.
- [x] 2.3 Implement shared stage gate validation and stage advancement service with clear missing-requirement errors.
- [x] 2.4 Implement exposure logging with last-exposure triage updates.
- [x] 2.5 Implement signal recording with default high weighting for revenue/preorder signals.
- [x] 2.6 Implement decision recording and status updates for kill, park, iterate, double-down, turn-public, and merge-into-ecosystem.
- [x] 2.7 Seed at least three default playbooks in an empty database.

## 3. MCP ChatGPT App

- [x] 3.1 Create the FastMCP server and expose a Streamable HTTP-compatible `/mcp` endpoint.
- [x] 3.2 Add read-only resources for `betfolio://today`, `betfolio://bets`, `betfolio://bets/{slug}`, and `betfolio://playbooks`.
- [x] 3.3 Add tools for `create_bet`, `update_bet`, `advance_stage`, `log_exposure`, `record_signal`, and `decide_bet`.
- [x] 3.4 Return structured success and validation-error payloads from all MCP tools.
- [x] 3.5 Add prompts for `weekly_retro`, `launch_plan`, and `pricing_review`.
- [x] 3.6 Add MCP developer setup docs covering local server startup, tunnel requirement, and ChatGPT connector URL.

## 4. Web Command Center

- [x] 4.1 Implement `/today` with triage ordering for neglected marketing, stale decisions, pricing review, signal review, and scope warnings.
- [x] 4.2 Implement `/bets` board grouped by stage with compact evidence-oriented cards.
- [x] 4.3 Implement bet detail view with editable evidence fields, recent activity, gate status, and decision state.
- [x] 4.4 Add forms/actions for logging exposure, recording signals, advancing stage, and deciding a bet.
- [x] 4.5 Add responsive styling with deliberate typography, consistent spacing, clear buttons, and mobile-safe layouts.

## 5. Verification

- [x] 5.1 Add unit tests for bet creation, updates, stage gates, exposure logging, signal weighting, decisions, and playbook seeding.
- [x] 5.2 Add MCP integration tests for resources, tools, validation errors, and prompts.
- [x] 5.3 Add web route tests for `/today`, `/bets`, bet detail, form success, and form validation failure.
- [x] 5.4 Run formatting, linting, type checking, and the full test suite.
- [x] 5.5 Review the implementation diff and update relevant docs if runtime, setup, or behavior changed.
