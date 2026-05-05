## ADDED Requirements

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
