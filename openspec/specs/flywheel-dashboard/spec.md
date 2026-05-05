# flywheel-dashboard Specification

## Purpose
TBD - created by archiving change add-flywheel-dashboard. Update Purpose after archive.
## Requirements
### Requirement: Flywheel read model summarizes reusable learning
The system SHALL provide a shared flywheel read model that summarizes reusable portfolio learning from existing bets, hypotheses, tags, signals, playbooks, decisions, and playbook applications.

#### Scenario: Summarize compounding evidence
- **WHEN** the portfolio contains tagged bets, high-weight signals, archived hypotheses, playbooks, and playbook applications
- **THEN** the flywheel read model returns sections for repeated tags, strong signals, failed hypotheses, reusable playbooks, recent applications, and summary counts

#### Scenario: Empty flywheel remains useful
- **WHEN** no user-created bets or evidence exist
- **THEN** the flywheel read model returns empty evidence sections and seeded playbooks without raising an error

### Requirement: Flywheel read model supports simple filters
The system SHALL allow flywheel reads to be filtered by taxonomy tag, bet stage, bet status or decision, and signal weight.

#### Scenario: Filter by tag
- **WHEN** a flywheel read is filtered by a tag slug
- **THEN** the returned sections only include bets, hypotheses, signals, playbooks, and applications associated with that tag where applicable

#### Scenario: Filter by stage
- **WHEN** a flywheel read is filtered by a bet stage
- **THEN** bet-scoped flywheel sections only include records connected to bets in that stage

#### Scenario: Filter by signal weight
- **WHEN** a flywheel read is filtered by signal weight
- **THEN** the strong signals section only includes signals with the selected weight while other sections remain consistent with the remaining filters

### Requirement: Flywheel output avoids database internals
The system SHALL return flywheel entries as user-facing summaries without raw internal identifiers, join table metadata, or unrelated private rows.

#### Scenario: Read model returns public fields
- **WHEN** a flywheel read model entry includes a bet, hypothesis, tag, signal, playbook, or application
- **THEN** the entry uses slugs, names, stage/status, version, kind, weight, value, notes, source summaries, and dates instead of internal IDs

### Requirement: Flywheel dashboard is read-only
The system SHALL make the flywheel dashboard a read-only synthesis surface in this wave.

#### Scenario: Dashboard does not mutate portfolio state
- **WHEN** a user or MCP client reads flywheel data
- **THEN** no bets, hypotheses, ledger entries, playbooks, tags, decisions, or applications are created, updated, or deleted

### Requirement: Flywheel dashboard includes recommendation nudges
The system SHALL include recommendation nudges in the flywheel dashboard so reusable
learning is connected to current active and parked bets.

#### Scenario: Flywheel returns recommendation section
- **WHEN** the flywheel read model has matching playbook or failed-hypothesis recommendations
- **THEN** `/flywheel` shows a recommendation section with target bets, source summaries, matched tags, scores, and suggested actions

#### Scenario: Flywheel filters apply to recommendations
- **WHEN** a user filters `/flywheel` by tag, stage, status, decision, or signal weight
- **THEN** the recommendation section only shows nudges consistent with the active filters where those filters apply

#### Scenario: Flywheel remains useful without recommendations
- **WHEN** no recommendation nudges match the current filters
- **THEN** `/flywheel` still renders the existing repeated tags, strong signals, failed hypotheses, reusable playbooks, and applications sections without error

### Requirement: Flywheel dashboard includes reusable assets
The system SHALL include reusable asset context in the shared flywheel read model and `/flywheel` dashboard so material that can speed future bets appears alongside playbooks and evidence.

#### Scenario: Flywheel returns asset section
- **WHEN** the portfolio contains active tagged assets
- **THEN** the flywheel read model returns a reusable assets section with kind, name, summary, tags, source summaries, and created or updated dates

#### Scenario: Flywheel asset filters apply
- **WHEN** a user filters `/flywheel` by tag, stage, status, decision, or signal weight
- **THEN** the reusable assets section only shows assets consistent with applicable source or tag filters

#### Scenario: Flywheel remains useful without assets
- **WHEN** no reusable assets match the current filters
- **THEN** `/flywheel` still renders existing repeated tags, strong signals, failed hypotheses, reusable playbooks, applications, and recommendations without error

### Requirement: Flywheel asset output avoids database internals
The system SHALL return flywheel asset entries as user-facing summaries without raw internal identifiers, join table metadata, unrelated private rows, or full asset content.

#### Scenario: Flywheel asset summaries are bounded
- **WHEN** a flywheel asset entry is returned
- **THEN** it includes slug, kind, name, summary, tags, source summaries, and timestamps instead of raw ids or full content
