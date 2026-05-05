## ADDED Requirements

### Requirement: MCP resources expose money signal clock context
The system SHALL include money signal clock context in MCP-readable today and bet resources using the shared money-clock read model.

#### Scenario: Today resource includes money clocks
- **WHEN** ChatGPT reads `betfolio://today`
- **THEN** the resource includes money signal clock status, rationale, and next action for relevant triage items

#### Scenario: Bet resource includes money clock
- **WHEN** ChatGPT reads `betfolio://bets/{slug}`
- **THEN** the resource includes the bet's active-hypothesis money signal clock and bounded latest paid signal summary when present

#### Scenario: MCP money clock preserves privacy
- **WHEN** ChatGPT reads money signal clock context
- **THEN** the payload excludes raw internal IDs, unrelated bets, join table metadata, secrets, and public-profile-only data

#### Scenario: Archived money signal not active
- **WHEN** ChatGPT reads a bet after a pivot from a hypothesis that had paid evidence
- **THEN** the resource reports money signal clock status for the new active hypothesis instead of using archived paid evidence
