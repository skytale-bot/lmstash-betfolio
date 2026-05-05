## ADDED Requirements

### Requirement: Bet visibility uses explicit public states
The system SHALL treat bet visibility as a validated domain value with allowed states `private`, `teaser`, `build-log`, and `public`.

#### Scenario: Valid visibility is stored
- **WHEN** a user creates or updates a bet with one of the allowed visibility states
- **THEN** the system stores that visibility value and returns it in private bet reads

#### Scenario: Invalid visibility is rejected
- **WHEN** a user creates or updates a bet with a visibility value outside the allowed states
- **THEN** the system rejects the operation with a validation error that identifies `visibility`

#### Scenario: Missing visibility defaults private
- **WHEN** a user creates a bet without a visibility value
- **THEN** the system stores the bet with `private` visibility

### Requirement: Private visibility is the safe fallback
The system SHALL treat unknown, empty, or legacy visibility values as private for public publishing decisions.

#### Scenario: Unknown legacy visibility does not publish
- **WHEN** a stored bet has an unknown visibility value from older data
- **THEN** public portfolio reads exclude the bet as if its visibility were `private`
