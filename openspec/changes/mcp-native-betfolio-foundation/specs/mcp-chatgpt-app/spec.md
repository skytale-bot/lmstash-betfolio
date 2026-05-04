## ADDED Requirements

### Requirement: MCP endpoint exposes Betfolio to ChatGPT
The system SHALL provide a FastMCP-based MCP endpoint suitable for ChatGPT connector setup at `/mcp`.

#### Scenario: List MCP capabilities
- **WHEN** an MCP client connects to the `/mcp` endpoint
- **THEN** the client can discover Betfolio tools, resources, and prompts

### Requirement: MCP resources expose read-only portfolio context
The system SHALL expose read-only resources for today's triage, all bets, individual bet status, and playbooks.

#### Scenario: Read today resource
- **WHEN** ChatGPT reads `betfolio://today`
- **THEN** the resource returns prioritized triage items with enough context to explain the recommended next actions

#### Scenario: Read bet resource
- **WHEN** ChatGPT reads `betfolio://bets/{slug}`
- **THEN** the resource returns the bet's current stage, evidence fields, recent exposures, recent signals, and gate status

### Requirement: MCP tools update Betfolio through domain services
The system SHALL expose tools for creating bets, updating bets, advancing stages, logging exposures, recording signals, and deciding bets.

#### Scenario: Log exposure through ChatGPT
- **WHEN** ChatGPT calls `log_exposure` with valid exposure details
- **THEN** the tool stores the exposure through the same domain service used by the web UI and returns structured confirmation

#### Scenario: Reject invalid stage advancement through ChatGPT
- **WHEN** ChatGPT calls `advance_stage` for a bet that fails stage gates
- **THEN** the tool rejects the operation and returns structured missing requirements

### Requirement: MCP prompts support founder rituals
The system SHALL expose reusable prompts for weekly retro, launch plan, and pricing review workflows.

#### Scenario: Weekly retro prompt
- **WHEN** ChatGPT requests the `weekly_retro` prompt
- **THEN** the prompt guides review of neglected marketing, stale bets, recent signals, and decisions due

### Requirement: MCP output avoids unnecessary private data
The system SHALL keep MCP responses focused on user-requested portfolio data and avoid returning internal debug identifiers, secrets, or unrelated personal data.

#### Scenario: Tool response privacy
- **WHEN** an MCP tool completes successfully
- **THEN** the response contains the affected bet, user-visible result, and next recommended action without exposing internal secrets
