## ADDED Requirements

### Requirement: MCP tools expose read-only portfolio context
The system SHALL expose read-only MCP tools for common Betfolio retrieval workflows so ChatGPT can fetch portfolio context without requiring resource URI knowledge.

#### Scenario: Discover read-only portfolio tools
- **WHEN** an MCP client lists Betfolio tools
- **THEN** the tool list includes `list_bets`, `get_bet`, `get_today_queue`, `list_tags`, `list_recommendations`, `get_flywheel`, `list_playbooks`, `list_assets`, and `get_asset`

#### Scenario: List bets through ChatGPT
- **WHEN** ChatGPT calls `list_bets`
- **THEN** the tool returns bounded bet summaries with slug, name, status, stage, active hypothesis tags, next action context, and no raw database identifiers

#### Scenario: Get one bet through ChatGPT
- **WHEN** ChatGPT calls `get_bet` with a valid bet slug
- **THEN** the tool returns the same bounded bet context available from `betfolio://bets/{slug}`, including active hypothesis, recent evidence, gate status, build/marketing ratio, money signal clock, assets, and applied playbooks

#### Scenario: Read daily queue through ChatGPT
- **WHEN** ChatGPT calls `get_today_queue`
- **THEN** the tool returns prioritized triage items with reasons, next actions, recommendations, build/marketing ratio, and money signal clock context

#### Scenario: Read reusable context through ChatGPT
- **WHEN** ChatGPT calls read tools for tags, recommendations, flywheel context, playbooks, assets, or one asset
- **THEN** each tool returns the corresponding bounded read model without requiring the user to provide a `betfolio://` resource URI

#### Scenario: Reject unknown read target
- **WHEN** ChatGPT calls a single-record read tool with an unknown bet slug or asset slug
- **THEN** the tool returns a structured not-found result with the missing slug field and a next action to check the slug

### Requirement: MCP read tools support safe filtering
The system SHALL allow MCP read tools to apply bounded filters that map to existing read models without exposing raw query access.

#### Scenario: Filter listed bets
- **WHEN** ChatGPT calls `list_bets` with status, stage, tag, or limit filters
- **THEN** the tool returns only matching bet summaries up to the requested bounded limit

#### Scenario: Filter reusable context
- **WHEN** ChatGPT calls asset, playbook, recommendation, or flywheel read tools with supported kind, tag, stage, status, decision, signal weight, or limit filters
- **THEN** the tool applies only supported filters and ignores or rejects unsupported filter fields with a structured validation error

#### Scenario: Bound large read results
- **WHEN** a read tool is called without a limit or with a limit above the maximum
- **THEN** the tool uses a safe default or maximum limit so ChatGPT receives a bounded payload

### Requirement: MCP tools declare behavior annotations
The system SHALL annotate MCP tools with behavior hints that match their side effects.

#### Scenario: Read tools are annotated read-only
- **WHEN** an MCP client inspects read-tool descriptors
- **THEN** each read tool declares OAuth read scope and read-only behavior metadata

#### Scenario: Write tools are annotated mutating
- **WHEN** an MCP client inspects mutating tool descriptors
- **THEN** each mutating tool declares OAuth read/write scopes and metadata indicating it is not read-only

#### Scenario: No open-world side effects
- **WHEN** an MCP client inspects current Betfolio tool descriptors
- **THEN** each current tool declares that it does not change publicly visible internet state

### Requirement: MCP read-tool output preserves privacy
The system SHALL keep read-tool output focused on user-requested portfolio data and exclude internal or unrelated data.

#### Scenario: Read tools exclude internal identifiers
- **WHEN** ChatGPT calls any read-only MCP tool
- **THEN** the returned payload excludes raw database IDs, join table identifiers, secrets, auth data, and unrelated user rows

#### Scenario: Asset list excludes full content
- **WHEN** ChatGPT calls `list_assets`
- **THEN** the returned payload includes bounded asset summaries and excludes full asset content unless `get_asset` is called for a specific asset

#### Scenario: Source summaries avoid private leakage
- **WHEN** read-tool output includes linked exposure, signal, decision, build-log, playbook, or asset source context
- **THEN** the output uses bounded source summaries and does not copy private notes or raw references from source records

### Requirement: MCP tool names avoid semantic collisions
The system SHALL use consistent MCP tool naming conventions so ChatGPT can distinguish read, write, and discovery actions.

#### Scenario: Read tools use list and get verbs
- **WHEN** new collection or single-record read tools are added
- **THEN** collection tools use `list_*`, single-record tools use `get_*`, and cross-record discovery tools use `search_*`

#### Scenario: Existing write tools remain stable
- **WHEN** this change is implemented
- **THEN** existing write tools keep their current names and behavior so existing ChatGPT connector workflows remain compatible
