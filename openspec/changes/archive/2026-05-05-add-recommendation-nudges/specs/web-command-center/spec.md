## ADDED Requirements

### Requirement: Today view shows recommendation nudges
The system SHALL show bounded recommendation nudges on `/today` alongside existing
triage reasons so the founder can reuse past playbooks and avoid repeated failed
hypotheses while choosing the next market action.

#### Scenario: Today renders playbook nudge
- **WHEN** `/today` includes a bet with a matching playbook recommendation
- **THEN** the page shows the playbook nudge with matched tags, rationale, and an action to apply or inspect the playbook

#### Scenario: Today renders warning nudge
- **WHEN** `/today` includes a bet with a matching failed-hypothesis warning
- **THEN** the page shows the warning nudge with matched tags, source outcome, and suggested caution

### Requirement: Web UI supports recommendation actions
The system SHALL provide web actions for dismissing recommendation nudges and applying
playbook recommendation nudges without leaving the shared domain workflow.

#### Scenario: Dismiss nudge from web
- **WHEN** a user dismisses a recommendation nudge from `/today` or `/flywheel`
- **THEN** the nudge no longer appears in later web recommendation sections

#### Scenario: Apply playbook nudge from web
- **WHEN** a user applies a playbook recommendation nudge from the web UI with notes
- **THEN** the target bet records the playbook application and the applied nudge no longer appears

#### Scenario: Web shows invalid nudge action
- **WHEN** a user submits an invalid recommendation action from the web UI
- **THEN** the page shows the validation error without mutating bets, hypotheses, playbooks, or ledger entries
