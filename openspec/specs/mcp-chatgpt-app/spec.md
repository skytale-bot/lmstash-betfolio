# mcp-chatgpt-app Specification

## Purpose
Defines the FastMCP connector surface that lets ChatGPT read Betfolio context and update bets through shared domain services.
## Requirements
### Requirement: MCP endpoint exposes Betfolio to ChatGPT
The system SHALL provide a FastMCP-based MCP endpoint suitable for ChatGPT connector setup at `/mcp`.

#### Scenario: List MCP capabilities
- **WHEN** an MCP client connects to the `/mcp` endpoint
- **THEN** the client can discover Betfolio tools, resources, and prompts

### Requirement: MCP tools support pivots
The system SHALL expose a `pivot_bet` MCP tool that archives the current active hypothesis and creates a new active hypothesis through shared domain services.

#### Scenario: Pivot through ChatGPT
- **WHEN** ChatGPT calls `pivot_bet` with a bet slug, pivot reason, outcome, and new hypothesis evidence
- **THEN** the tool archives the previous hypothesis, creates the new active hypothesis, and returns structured confirmation

#### Scenario: Pivot validation through ChatGPT
- **WHEN** ChatGPT calls `pivot_bet` without a required pivot reason or new evidence
- **THEN** the tool rejects the operation and returns structured missing requirements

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

### Requirement: MCP prompts support founder rituals
The system SHALL expose reusable prompts for weekly retro, launch plan, and pricing review workflows.

#### Scenario: Weekly retro prompt
- **WHEN** ChatGPT requests the `weekly_retro` prompt
- **THEN** the prompt guides review of neglected marketing, stale bets, recent signals, and decisions due

### Requirement: MCP output avoids unnecessary private data
The system SHALL keep MCP responses focused on user-requested portfolio, hypothesis, taxonomy, and evidence data and avoid returning internal debug identifiers, secrets, join table identifiers, or unrelated personal data.

#### Scenario: Tool response privacy
- **WHEN** an MCP tool completes successfully
- **THEN** the response contains the affected bet, active hypothesis summary, user-visible result, tags when relevant, and next recommended action without exposing internal secrets

### Requirement: MCP tools support playbook creation
The system SHALL expose MCP tools that create reusable playbooks through shared domain services.

#### Scenario: Create standalone playbook through ChatGPT
- **WHEN** ChatGPT calls `create_playbook` with a playbook name, concrete steps, optional summary, and optional audience or channel tags
- **THEN** the tool creates a user-created playbook and returns structured confirmation with public playbook fields

#### Scenario: Reject incomplete standalone playbook through ChatGPT
- **WHEN** ChatGPT calls `create_playbook` without a name or without concrete steps
- **THEN** the tool rejects the operation and returns structured missing requirements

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

### Requirement: MCP resources expose flywheel context
The system SHALL expose a read-only `betfolio://flywheel` MCP resource backed by the shared flywheel read model.

#### Scenario: Discover flywheel resource
- **WHEN** an MCP client lists Betfolio resources
- **THEN** `betfolio://flywheel` appears with the other read-only portfolio resources

#### Scenario: Read flywheel resource
- **WHEN** ChatGPT reads `betfolio://flywheel`
- **THEN** the resource returns repeated tags, strong signals, failed hypotheses, reusable playbooks, recent applications, and summary counts using bounded public fields

#### Scenario: Flywheel resource preserves privacy
- **WHEN** ChatGPT reads `betfolio://flywheel`
- **THEN** the payload excludes raw internal IDs, join table metadata, secrets, and unrelated private rows

### Requirement: MCP resources expose recommendation nudges
The system SHALL expose recommendation nudges through MCP-readable resources using the
same shared recommendation read model used by the web UI.

#### Scenario: Read recommendations resource
- **WHEN** ChatGPT reads `betfolio://recommendations`
- **THEN** the resource returns bounded recommendation nudges with stable keys, target bet summaries, nudge types, matched tags, scores, rationale, source summaries, and next actions

#### Scenario: Today resource includes recommendations
- **WHEN** ChatGPT reads `betfolio://today`
- **THEN** the resource includes recommendation nudges relevant to the prioritized today items without removing existing triage fields

#### Scenario: Recommendation resource preserves privacy
- **WHEN** ChatGPT reads recommendation nudges
- **THEN** the payload excludes raw internal IDs, join table metadata, secrets, and unrelated private rows

### Requirement: MCP tools support recommendation actions
The system SHALL expose MCP tools for dismissing recommendation nudges and applying
playbook recommendation nudges through shared domain services.

#### Scenario: Dismiss recommendation through ChatGPT
- **WHEN** ChatGPT calls `dismiss_recommendation_nudge` with a valid stable nudge key
- **THEN** the tool stores the dismissal and returns structured confirmation

#### Scenario: Apply recommendation through ChatGPT
- **WHEN** ChatGPT calls `apply_recommendation_nudge` for a valid playbook nudge with notes
- **THEN** the tool records the playbook application for the target active hypothesis, dismisses the nudge, and returns structured confirmation

#### Scenario: Reject invalid recommendation action through ChatGPT
- **WHEN** ChatGPT calls a recommendation action with an unknown key or tries to apply a non-applyable warning nudge
- **THEN** the tool rejects the operation and returns structured missing or invalid requirements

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

### Requirement: MCP resources expose reusable assets
The system SHALL expose reusable assets through MCP resources backed by the shared asset read model.

#### Scenario: Read assets resource
- **WHEN** ChatGPT reads `betfolio://assets`
- **THEN** the resource returns bounded active asset summaries with slugs, names, kinds, summaries, tags, source summaries, and timestamps

#### Scenario: Read asset detail resource
- **WHEN** ChatGPT reads `betfolio://assets/{slug}`
- **THEN** the resource returns the asset's content, reference URL, tags, source summaries, and timestamps without raw internal ids or join metadata

#### Scenario: Bet resource includes assets
- **WHEN** ChatGPT reads `betfolio://bets/{slug}` for a bet with linked assets
- **THEN** the resource includes bounded asset summaries in the bet context

### Requirement: MCP tools manage reusable assets
The system SHALL expose MCP tools for creating, editing, archiving, and linking assets through shared domain services.

#### Scenario: Create asset through ChatGPT
- **WHEN** ChatGPT calls `create_asset` with a valid kind, name, summary or content, optional tags, and optional source links
- **THEN** the tool stores the asset and returns structured confirmation with bounded asset fields

#### Scenario: Edit asset through ChatGPT
- **WHEN** ChatGPT calls `edit_asset` for an existing asset slug with valid replacement fields
- **THEN** the tool updates the asset and returns structured confirmation

#### Scenario: Archive asset through ChatGPT
- **WHEN** ChatGPT calls `archive_asset` for an existing asset slug
- **THEN** the asset status becomes archived and the tool returns structured confirmation

#### Scenario: Reject invalid asset tool input
- **WHEN** ChatGPT calls an asset tool with missing required fields, an invalid kind, an unknown asset slug, or an invalid source link
- **THEN** the tool rejects the operation and returns structured missing or invalid requirements

### Requirement: MCP asset context preserves privacy
The system SHALL keep MCP asset outputs focused on reusable material and source summaries while excluding raw database ids, join metadata, unrelated rows, secrets, and public-profile-only data.

#### Scenario: Asset list excludes noisy content
- **WHEN** ChatGPT reads `betfolio://assets`
- **THEN** the payload excludes full asset content unless a single asset detail resource is requested

#### Scenario: Source summaries avoid private leakage
- **WHEN** an asset is linked to an exposure, signal, decision, or build-log entry
- **THEN** MCP output uses bounded source summaries and does not copy private notes or raw references from the source record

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
