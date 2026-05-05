## ADDED Requirements

### Requirement: Web UI supports playbook extraction
The system SHALL provide a compact web workflow for extracting a reusable playbook from a bet's active hypothesis and evidence.

#### Scenario: Extract playbook from detail
- **WHEN** a user submits a playbook extraction form from bet detail with a name, steps, and rationale
- **THEN** the system creates the playbook and shows it in the playbook surface

#### Scenario: Extraction validation shown in detail
- **WHEN** a user submits an invalid playbook extraction form
- **THEN** the detail view shows missing requirements without losing entered form data

### Requirement: Web UI lists and edits playbooks
The system SHALL provide a web playbook surface that lists seeded and user-created playbooks and allows editing user-created playbooks.

#### Scenario: View playbooks page
- **WHEN** a user opens the playbooks page
- **THEN** the page shows seeded and user-created playbooks with tags, steps, and source summaries

#### Scenario: Edit user-created playbook
- **WHEN** a user edits a user-created playbook from the playbook surface
- **THEN** the page persists the edits and shows the updated playbook

### Requirement: Web UI supports applying playbooks to bets
The system SHALL provide a bet detail workflow for applying a playbook to the bet's active hypothesis with notes.

#### Scenario: Apply playbook from detail
- **WHEN** a user applies a playbook from bet detail with notes
- **THEN** the detail view shows the applied playbook in the bet context

#### Scenario: Apply validation shown in detail
- **WHEN** a user applies a missing or unknown playbook
- **THEN** the detail view shows the missing requirement without losing entered notes
