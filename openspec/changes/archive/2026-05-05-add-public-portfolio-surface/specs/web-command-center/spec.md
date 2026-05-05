## ADDED Requirements

### Requirement: Web command center manages public profile settings
The system SHALL provide a private web workflow for editing the local public profile settings used by `/u/{handle}`.

#### Scenario: Open profile settings
- **WHEN** a user opens the profile settings page from the private navigation
- **THEN** the page shows editable fields for handle, display name, bio, links, and public enabled state

#### Scenario: Save valid profile settings
- **WHEN** a user submits valid profile settings
- **THEN** the system persists the settings and shows the public profile path for the configured handle

#### Scenario: Reject invalid profile handle
- **WHEN** a user submits a missing or invalid profile handle
- **THEN** the settings page shows the validation error without losing entered form data

### Requirement: Web command center preserves bet visibility editing
The system SHALL keep bet visibility editable from the bet detail evidence workflow using only valid public states.

#### Scenario: Detail shows visibility choices
- **WHEN** a user opens a bet detail page
- **THEN** the visibility control offers `private`, `teaser`, `build-log`, and `public`

#### Scenario: Invalid visibility shown in detail
- **WHEN** a user submits an invalid visibility value from the detail workflow
- **THEN** the detail page shows the validation error and does not publish the bet
