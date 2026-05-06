## MODIFIED Requirements

### Requirement: MCP endpoint exposes Betfolio to ChatGPT
The system SHALL provide a FastMCP-based MCP endpoint suitable for ChatGPT connector setup at `/mcp`, and private Betfolio tools/resources MUST require OAuth authorization before exposing user-specific data or write actions.

#### Scenario: List MCP capabilities after authorization
- **WHEN** an MCP client connects to the `/mcp` endpoint with a valid bearer token
- **THEN** the client can discover Betfolio tools, resources, and prompts scoped to the linked user

#### Scenario: Reject unauthenticated MCP capability access
- **WHEN** an MCP client calls the `/mcp` endpoint without a valid bearer token
- **THEN** the system returns an OAuth challenge that lets ChatGPT discover Betfolio's protected-resource metadata

## ADDED Requirements

### Requirement: MCP tools execute against the linked user account
The system SHALL run all private MCP tools through shared domain services using the Betfolio user resolved from the OAuth bearer token.

#### Scenario: Create bet through linked ChatGPT account
- **WHEN** ChatGPT calls `create_bet` with a valid access token for user A
- **THEN** the created bet is owned by user A and is not visible in user B's private web or MCP views

#### Scenario: Log exposure through linked ChatGPT account
- **WHEN** ChatGPT calls `log_exposure` for a bet owned by the linked user
- **THEN** the tool stores the exposure through shared domain services under that user's account

#### Scenario: Reject cross-user MCP mutation
- **WHEN** ChatGPT calls a write tool for a bet slug not owned by the linked user
- **THEN** the tool rejects the operation without mutating another user's data

### Requirement: MCP resources expose only linked user context
The system SHALL scope all private MCP resources to the Betfolio user resolved from the OAuth bearer token.

#### Scenario: Today resource is user scoped
- **WHEN** ChatGPT reads `betfolio://today` with a valid token for user A
- **THEN** the resource returns only user A's prioritized triage items

#### Scenario: Bet resource rejects another user's slug
- **WHEN** ChatGPT reads `betfolio://bets/{slug}` for a bet owned by another user
- **THEN** the resource rejects the request as not found or unauthorized without exposing the other user's data

#### Scenario: Shared seeded playbooks remain safe
- **WHEN** ChatGPT reads playbook resources
- **THEN** the response includes global seeded playbooks and the linked user's user-created playbooks without exposing other users' playbooks

### Requirement: MCP tools advertise OAuth requirements
The system SHALL provide tool metadata that communicates OAuth requirements and scopes to ChatGPT where supported by the MCP SDK.

#### Scenario: Tool metadata includes OAuth scope
- **WHEN** ChatGPT discovers Betfolio tools
- **THEN** private tools advertise OAuth security metadata with the scopes needed for their read or write behavior

#### Scenario: Auth error triggers ChatGPT linking
- **WHEN** a private tool cannot run because no valid access token is present
- **THEN** the tool response or HTTP response includes MCP authentication metadata that triggers ChatGPT's OAuth linking UI
