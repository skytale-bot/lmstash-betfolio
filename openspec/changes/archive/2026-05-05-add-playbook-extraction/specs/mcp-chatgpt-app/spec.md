## ADDED Requirements

### Requirement: MCP tools support playbook extraction
The system SHALL expose an `extract_win` MCP tool that creates a reusable playbook from a source bet and optional source evidence through shared domain services.

#### Scenario: Extract win through ChatGPT
- **WHEN** ChatGPT calls `extract_win` with a bet slug, playbook name, steps, and rationale
- **THEN** the tool creates a user-created playbook and returns structured confirmation with public playbook fields

#### Scenario: Extract win validation through ChatGPT
- **WHEN** ChatGPT calls `extract_win` without required source, name, or steps
- **THEN** the tool rejects the operation and returns structured missing requirements

### Requirement: MCP tools support playbook application
The system SHALL expose a tool for applying an existing playbook to a bet with notes through shared domain services.

#### Scenario: Apply playbook through ChatGPT
- **WHEN** ChatGPT applies a playbook to a bet with notes
- **THEN** the tool records the application against the bet's active hypothesis and returns structured confirmation

### Requirement: MCP resources expose extracted playbooks
The system SHALL expose playbook resources containing seeded and user-created playbooks with public source and application context.

#### Scenario: Read playbooks resource with extracted playbooks
- **WHEN** ChatGPT reads `betfolio://playbooks`
- **THEN** the resource returns seeded and user-created playbooks with tags, steps, source summaries, and no internal join identifiers

#### Scenario: Read bet resource with applied playbooks
- **WHEN** ChatGPT reads `betfolio://bets/{slug}` for a bet with playbook applications
- **THEN** the resource includes applied playbook summaries and notes in the bet context
