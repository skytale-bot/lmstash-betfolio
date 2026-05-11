# playbook-extraction Specification

## Purpose
TBD - created by archiving change add-playbook-extraction. Update Purpose after archive.
## Requirements
### Requirement: Users can create reusable playbooks
The system SHALL allow users to create reusable playbooks with a name, summary, concrete steps, optional audience/channel taxonomy tags, and default/user-created provenance.

#### Scenario: Create user playbook
- **WHEN** a user or MCP client calls the playbook creation flow with a name and at least one step
- **THEN** the system stores the playbook as user-created and returns its public slug, name, steps, and tags

#### Scenario: Reject incomplete playbook
- **WHEN** a user or MCP client creates a playbook without a name or without concrete steps
- **THEN** the system rejects the playbook and returns the missing requirements

### Requirement: Wins can be extracted into playbooks
The system SHALL provide an extraction workflow that creates a playbook from a source bet, active hypothesis, and optional exposure or signal evidence.

#### Scenario: Extract win from bet evidence
- **WHEN** a user extracts a win from a bet with a name, steps, and source rationale
- **THEN** the system creates a playbook linked to the source bet and active hypothesis

#### Scenario: Extract win from signal
- **WHEN** a user extracts a win from a bet and references a signal
- **THEN** the system creates a playbook linked to the source bet, active hypothesis, and referenced signal

#### Scenario: Reject extraction for unknown source
- **WHEN** a user extracts a win from a bet, exposure, or signal that does not exist
- **THEN** the system rejects the extraction and returns the missing source requirement

### Requirement: Extracted playbooks preserve taxonomy context
The system SHALL attach audience and channel taxonomy tags to extracted playbooks, defaulting to the source active hypothesis tags unless replacement tags are provided.

#### Scenario: Extract copies source tags
- **WHEN** a user extracts a playbook without replacement tags
- **THEN** the new playbook receives the source active hypothesis audience and channel tags

#### Scenario: Extract accepts replacement tags
- **WHEN** a user extracts a playbook with replacement audience or channel tags
- **THEN** the new playbook receives the replacement tags without changing the source hypothesis tags

### Requirement: Playbooks can be applied to bets
The system SHALL allow users to record that a playbook is being applied to a bet with application notes and the target active hypothesis.

#### Scenario: Apply playbook to bet
- **WHEN** a user applies a playbook to a bet with notes
- **THEN** the system records the playbook application linked to the bet and active hypothesis

#### Scenario: Bet context shows applied playbook
- **WHEN** a bet has an applied playbook
- **THEN** the bet context includes the applied playbook name, notes, tags, and application date

### Requirement: User-created playbooks can be edited
The system SHALL allow user-created playbooks to be edited while preserving source links and application history.

#### Scenario: Edit user playbook
- **WHEN** a user edits a user-created playbook's name, summary, steps, or tags
- **THEN** the system persists the changes without changing source links or prior applications

#### Scenario: Preserve seeded defaults
- **WHEN** a user attempts to edit a seeded default playbook directly
- **THEN** the system rejects the edit or creates a user-owned copy without mutating the seeded default
