## ADDED Requirements

### Requirement: Web command center includes flywheel dashboard
The system SHALL provide a `/flywheel` web route and navigation entry that render the shared flywheel read model.

#### Scenario: Open flywheel dashboard
- **WHEN** a user opens `/flywheel`
- **THEN** the page shows reusable playbooks, repeated audience/channel tags, strong signals, failed hypotheses, and recent playbook applications

#### Scenario: Navigate to flywheel dashboard
- **WHEN** a user views the primary web navigation
- **THEN** a Flywheel navigation entry is available and marks active on `/flywheel`

### Requirement: Flywheel dashboard supports compact filters
The system SHALL let users filter `/flywheel` by tag, stage, status or decision, and signal weight using query parameters.

#### Scenario: Filter flywheel by tag in web UI
- **WHEN** a user opens `/flywheel?tag=seo`
- **THEN** the page renders flywheel sections scoped to the `seo` tag and preserves the active filter in the UI

#### Scenario: Filter flywheel by stage in web UI
- **WHEN** a user opens `/flywheel?stage=launch`
- **THEN** bet-scoped flywheel sections only show records connected to launch-stage bets
