# build-log-publishing Specification

## Purpose
TBD - created by archiving change add-build-log-publishing. Update Purpose after archive.
## Requirements
### Requirement: Build-log entries are explicit public artifacts
The system SHALL persist build-log entries as public-facing artifacts linked to a bet, its active hypothesis at creation time, and optional source exposure, signal, or decision events.

#### Scenario: Create draft build-log entry
- **WHEN** a user creates a build-log entry for a bet with a title and body
- **THEN** the system stores the entry as a draft linked to the bet and active hypothesis

#### Scenario: Reject entry without title or body
- **WHEN** a user creates or updates a build-log entry without a title or body
- **THEN** the system rejects the operation with missing `title` or `body` requirements

#### Scenario: Source event is recorded
- **WHEN** a build-log entry is created from an exposure, signal, or decision event
- **THEN** the entry stores the source type and source id for traceability

### Requirement: Build-log publishing state is controlled
The system SHALL support draft, published, and unpublished build-log entry states without deleting entries.

#### Scenario: Publish build-log entry
- **WHEN** a user publishes a draft or unpublished build-log entry
- **THEN** the entry status becomes `published` and has a published timestamp

#### Scenario: Unpublish build-log entry
- **WHEN** a user unpublishes a published build-log entry
- **THEN** the entry status becomes `unpublished` and no longer appears on public profile reads

#### Scenario: List private build-log entries
- **WHEN** a user opens private bet detail
- **THEN** the system lists draft, published, and unpublished build-log entries for that bet

### Requirement: Source conversion avoids private leakage
The system SHALL create public build-log drafts or entries from source events using safe summaries rather than copying private operational notes or raw references by default.

#### Scenario: Exposure source summary
- **WHEN** a user creates a build-log entry from an exposure event
- **THEN** the generated draft may include channel and count but does not copy exposure notes or raw reference unless the user explicitly edits the public body

#### Scenario: Signal source summary
- **WHEN** a user creates a build-log entry from a signal event
- **THEN** the generated draft may include kind, weight, and value but does not copy signal notes or source text unless the user explicitly edits the public body

#### Scenario: Decision source summary
- **WHEN** a user creates a build-log entry from a decision event
- **THEN** the generated draft may include decision type but does not copy the private decision reason unless the user explicitly edits the public body

### Requirement: Build-log source validation protects bet boundaries
The system SHALL validate that source events used for build-log entries belong to the target bet.

#### Scenario: Reject source from another bet
- **WHEN** a user tries to create a build-log entry for one bet using another bet's exposure, signal, or decision id
- **THEN** the system rejects the operation with a source validation error

#### Scenario: Reject unknown source type
- **WHEN** a user tries to create a build-log entry with an unsupported source type
- **THEN** the system rejects the operation with a source type validation error

### Requirement: Public build-log read model is bounded
The system SHALL return only published build-log entries in public read models, ordered newest first and bounded per bet.

#### Scenario: Public read excludes drafts
- **WHEN** a bet has draft or unpublished build-log entries
- **THEN** public profile output does not include those entries

#### Scenario: Public read includes published entries
- **WHEN** a public-facing bet has published build-log entries
- **THEN** public profile output includes their title, body, source type, and published date without private source notes

