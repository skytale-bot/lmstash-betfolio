## ADDED Requirements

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
