## ADDED Requirements

### Requirement: Bet detail manages build-log entries
The system SHALL provide private bet detail workflows for creating, editing, publishing, unpublishing, and inspecting build-log entries for the current bet.

#### Scenario: Create manual build-log entry from detail
- **WHEN** a user submits a build-log title and body from bet detail
- **THEN** the system stores a draft entry and shows it in the bet's build-log section

#### Scenario: Publish and unpublish from detail
- **WHEN** a user publishes or unpublishes a build-log entry from bet detail
- **THEN** the entry state changes and the detail page shows the updated state

#### Scenario: Build-log validation shown in detail
- **WHEN** a user submits an invalid build-log entry from detail
- **THEN** the detail view shows missing requirements without losing entered form data

### Requirement: Bet detail can publish source events
The system SHALL provide actions on recent exposures, signals, and decisions to create build-log entries from those source events.

#### Scenario: Create draft from exposure
- **WHEN** a user creates a build-log entry from a recent exposure in bet detail
- **THEN** the detail page shows a draft entry with a safe public summary linked to that exposure

#### Scenario: Create draft from signal
- **WHEN** a user creates a build-log entry from a recent signal in bet detail
- **THEN** the detail page shows a draft entry with a safe public summary linked to that signal

#### Scenario: Create draft from decision
- **WHEN** a user creates a build-log entry from a recent decision in bet detail
- **THEN** the detail page shows a draft entry with a safe public summary linked to that decision
