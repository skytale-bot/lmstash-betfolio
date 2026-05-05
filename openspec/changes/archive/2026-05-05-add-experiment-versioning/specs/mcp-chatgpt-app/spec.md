## ADDED Requirements

### Requirement: MCP tools support pivots
The system SHALL expose a `pivot_bet` MCP tool that archives the current active hypothesis and creates a new active hypothesis through shared domain services.

#### Scenario: Pivot through ChatGPT
- **WHEN** ChatGPT calls `pivot_bet` with a bet slug, pivot reason, outcome, and new hypothesis evidence
- **THEN** the tool archives the previous hypothesis, creates the new active hypothesis, and returns structured confirmation

#### Scenario: Pivot validation through ChatGPT
- **WHEN** ChatGPT calls `pivot_bet` without a required pivot reason or new evidence
- **THEN** the tool rejects the operation and returns structured missing requirements

## MODIFIED Requirements

### Requirement: MCP resources expose read-only portfolio context
The system SHALL expose read-only resources for today's triage, all bets, individual bet status with active and past hypotheses, and playbooks.

#### Scenario: Read today resource
- **WHEN** ChatGPT reads `betfolio://today`
- **THEN** the resource returns prioritized triage items with enough active hypothesis context to explain the recommended next actions

#### Scenario: Read bet resource
- **WHEN** ChatGPT reads `betfolio://bets/{slug}`
- **THEN** the resource returns the bet's current stage, active hypothesis, recent active-hypothesis exposures, recent active-hypothesis signals, gate status, and bounded hypothesis history

### Requirement: MCP tools update Betfolio through domain services
The system SHALL expose tools for creating bets, updating bets, advancing stages, logging exposures, recording signals, pivoting bets, and deciding bets.

#### Scenario: Log exposure through ChatGPT
- **WHEN** ChatGPT calls `log_exposure` with valid exposure details
- **THEN** the tool stores the exposure for the active hypothesis through the same domain service used by the web UI and returns structured confirmation

#### Scenario: Reject invalid stage advancement through ChatGPT
- **WHEN** ChatGPT calls `advance_stage` for a bet whose active hypothesis fails stage gates
- **THEN** the tool rejects the operation and returns structured missing requirements

### Requirement: MCP output avoids unnecessary private data
The system SHALL keep MCP responses focused on user-requested portfolio and hypothesis data and avoid returning internal debug identifiers, secrets, or unrelated personal data.

#### Scenario: Tool response privacy
- **WHEN** an MCP tool completes successfully
- **THEN** the response contains the affected bet, active hypothesis summary, user-visible result, and next recommended action without exposing internal secrets
