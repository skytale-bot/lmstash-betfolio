## ADDED Requirements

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
