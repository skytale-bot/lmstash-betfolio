## ADDED Requirements

### Requirement: Public profile shows published build-log entries
The system SHALL show published build-log entries on public profile bet cards when the bet is public-facing and its visibility allows build-log display.

#### Scenario: Build-log visibility shows entries
- **WHEN** a bet has `build-log` visibility and published build-log entries
- **THEN** the public profile shows those entries on the bet card

#### Scenario: Public visibility shows entries
- **WHEN** a bet has `public` visibility and published build-log entries
- **THEN** the public profile shows those entries with the bet's other public details

#### Scenario: Teaser visibility hides entries
- **WHEN** a bet has `teaser` visibility and published build-log entries
- **THEN** the public profile does not show the build-log entries

### Requirement: Public profile preserves build-log privacy boundaries
The system SHALL render build-log entries from public entry fields only and MUST NOT expose private source event notes, raw references, next actions, or archived hypothesis history.

#### Scenario: Published entry hides source notes
- **WHEN** a published build-log entry was created from a source event with private notes or raw references
- **THEN** the public profile shows only the public build-log title and body, not the private source fields

#### Scenario: Unpublished entry is hidden
- **WHEN** a build-log entry is draft or unpublished
- **THEN** the public profile does not show the entry title or body
