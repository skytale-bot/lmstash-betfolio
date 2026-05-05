## MODIFIED Requirements

### Requirement: MCP resources expose read-only portfolio context
The system SHALL expose read-only resources for today's triage, all bets, individual bet status with active and past hypotheses, taxonomy tags, and playbooks.

#### Scenario: Read today resource
- **WHEN** ChatGPT reads `betfolio://today`
- **THEN** the resource returns prioritized triage items with enough active hypothesis context and tags to explain the recommended next actions

#### Scenario: Read bet resource
- **WHEN** ChatGPT reads `betfolio://bets/{slug}`
- **THEN** the resource returns the bet's current stage, active hypothesis, active hypothesis tags, recent active-hypothesis exposures, recent active-hypothesis signals, gate status, and bounded hypothesis history

#### Scenario: Read tags resource
- **WHEN** ChatGPT reads `betfolio://tags`
- **THEN** the resource returns audience and channel taxonomy tags without internal join metadata

### Requirement: MCP tools update Betfolio through domain services
The system SHALL expose tools for creating bets, updating bets, advancing stages, logging exposures, recording signals, pivoting bets, creating taxonomy tags, setting hypothesis tags, and deciding bets.

#### Scenario: Log exposure through ChatGPT
- **WHEN** ChatGPT calls `log_exposure` with valid exposure details
- **THEN** the tool stores the exposure for the active hypothesis through the same domain service used by the web UI and returns structured confirmation

#### Scenario: Reject invalid stage advancement through ChatGPT
- **WHEN** ChatGPT calls `advance_stage` for a bet whose active hypothesis fails stage gates
- **THEN** the tool rejects the operation and returns structured missing requirements

#### Scenario: Set hypothesis tags through ChatGPT
- **WHEN** ChatGPT calls `set_hypothesis_tags` with a bet slug, audience tags, and channel tags
- **THEN** the tool attaches those tags to the active hypothesis through shared domain services and returns structured confirmation

#### Scenario: Create taxonomy tag through ChatGPT
- **WHEN** ChatGPT calls `create_tag` with a valid tag kind and name
- **THEN** the tool creates or reuses the taxonomy tag through shared domain services and returns structured confirmation

#### Scenario: Reject invalid tag kind through ChatGPT
- **WHEN** ChatGPT calls a taxonomy tool with an invalid tag kind
- **THEN** the tool rejects the operation and returns structured missing requirements

### Requirement: MCP output avoids unnecessary private data
The system SHALL keep MCP responses focused on user-requested portfolio, hypothesis, taxonomy, and evidence data and avoid returning internal debug identifiers, secrets, join table identifiers, or unrelated personal data.

#### Scenario: Tool response privacy
- **WHEN** an MCP tool completes successfully
- **THEN** the response contains the affected bet, active hypothesis summary, user-visible result, tags when relevant, and next recommended action without exposing internal secrets
