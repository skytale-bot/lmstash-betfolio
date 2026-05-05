## ADDED Requirements

### Requirement: MCP tools support build-session logging
The system SHALL expose a `log_build_session` MCP tool that records build effort through shared domain services.

#### Scenario: Log build session through ChatGPT
- **WHEN** ChatGPT calls `log_build_session` with a bet slug, positive minutes, and summary
- **THEN** the tool stores the build session for the active hypothesis and returns structured confirmation

#### Scenario: Reject invalid build session through ChatGPT
- **WHEN** ChatGPT calls `log_build_session` without positive minutes or summary
- **THEN** the tool rejects the operation and returns structured missing requirements

### Requirement: MCP resources expose build marketing ratio context
The system SHALL include build/marketing ratio status in MCP-readable today and bet resources using the shared ratio read model.

#### Scenario: Today resource includes ratio warnings
- **WHEN** ChatGPT reads `betfolio://today`
- **THEN** the resource includes build/marketing ratio status for prioritized triage items

#### Scenario: Bet resource includes build sessions
- **WHEN** ChatGPT reads `betfolio://bets/{slug}`
- **THEN** the resource includes bounded recent build sessions and ratio status for that bet

#### Scenario: MCP ratio context preserves privacy
- **WHEN** ChatGPT reads build/marketing ratio context
- **THEN** the payload excludes unrelated bets, join table metadata, secrets, and public-profile-only data
