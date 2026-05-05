# asset-library Specification

## Purpose
Defines reusable portfolio assets: text/link material that can be tagged, sourced, discovered, and reused across bets.
## Requirements
### Requirement: Assets are persisted as reusable portfolio material
The system SHALL persist reusable assets with stable slugs, names, kinds, summaries, optional content, optional reference URLs, status, source context, timestamps, and audience/channel taxonomy tags.

#### Scenario: Create text asset
- **WHEN** a user or MCP client creates an asset with a valid kind, name, and summary or content
- **THEN** the system stores the asset and returns its slug, name, kind, summary, content presence, tags, source summaries, and timestamps

#### Scenario: Reject incomplete asset
- **WHEN** a user or MCP client creates an asset without a name or without both summary and content
- **THEN** the system rejects the asset and returns the missing requirements

#### Scenario: Reject invalid asset kind
- **WHEN** a user or MCP client creates an asset with an unsupported kind
- **THEN** the system rejects the asset and returns the invalid `kind` requirement

### Requirement: Assets support explicit source links
The system SHALL allow assets to link to valid source bets, hypotheses, playbooks, exposures, signals, decisions, and build-log entries without copying private source notes by default.

#### Scenario: Link asset to bet context
- **WHEN** an asset is created or updated with source links to a bet and its active hypothesis
- **THEN** the asset read model includes bounded source summaries for the bet and hypothesis

#### Scenario: Link asset to evidence source
- **WHEN** an asset is linked to an exposure, signal, decision, build-log entry, or playbook
- **THEN** the system validates that the source exists and stores the link for traceability

#### Scenario: Reject unknown source link
- **WHEN** an asset is linked to an unsupported source type or missing source id
- **THEN** the system rejects the link and returns source validation requirements

### Requirement: Assets preserve taxonomy context
The system SHALL attach audience and channel taxonomy tags to assets and allow those tags to be replaced without mutating source bets, hypotheses, playbooks, exposures, or signals.

#### Scenario: Asset receives tags
- **WHEN** a user or MCP client creates an asset with audience and channel tags
- **THEN** the system creates or reuses those tags and attaches them to the asset

#### Scenario: Asset tags are edited
- **WHEN** a user edits an asset's audience or channel tags
- **THEN** the asset shows the replacement tags and linked source records keep their prior tags

### Requirement: Asset read models support focused discovery
The system SHALL provide bounded asset list and detail read models filterable by kind, status, tag, source bet, and source playbook.

#### Scenario: List assets with filters
- **WHEN** a user or MCP client lists assets with kind, tag, status, source bet, or source playbook filters
- **THEN** the returned assets match the filters and include bounded summaries rather than raw join metadata

#### Scenario: Read asset detail
- **WHEN** a user or MCP client reads one asset by slug
- **THEN** the result includes the asset content, reference URL, tags, source summaries, and timestamps without raw internal ids

#### Scenario: Empty asset library remains useful
- **WHEN** no assets exist
- **THEN** the asset list read model returns an empty list and available filter metadata without raising an error

### Requirement: Assets can be archived without deleting history
The system SHALL support active and archived asset statuses so reusable material can be hidden from default discovery without deleting source context.

#### Scenario: Archive asset
- **WHEN** a user archives an asset
- **THEN** the asset status becomes `archived` and it is excluded from default active asset lists

#### Scenario: Include archived assets explicitly
- **WHEN** a user or MCP client lists assets with archived status selected
- **THEN** archived assets appear with their source summaries and archived status
