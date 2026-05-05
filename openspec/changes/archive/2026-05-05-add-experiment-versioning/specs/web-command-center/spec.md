## ADDED Requirements

### Requirement: Bet detail shows hypothesis history
The system SHALL show the active hypothesis and bounded pivot history on the bet detail view.

#### Scenario: Active hypothesis visible
- **WHEN** a user opens a bet detail view
- **THEN** the view shows the active hypothesis version, audience, pain, price hypothesis, primary channel, and next marketing action

#### Scenario: Archived hypotheses visible
- **WHEN** a bet has archived hypotheses
- **THEN** the detail view shows their versions, pivot reasons, outcomes, and archived dates

### Requirement: Bet detail supports pivot workflow
The system SHALL provide a bet detail workflow for pivoting a bet into a new active hypothesis.

#### Scenario: Successful pivot from detail
- **WHEN** a user submits pivot reason and new hypothesis evidence from the detail view
- **THEN** the previous hypothesis is archived, the new hypothesis is active, and the detail view shows the new active hypothesis

#### Scenario: Pivot validation shown in detail
- **WHEN** a user submits an invalid pivot from the detail view
- **THEN** the view shows missing requirements without losing entered form data

## MODIFIED Requirements

### Requirement: Today view prioritizes action over inventory
The system SHALL provide a `/today` view that prioritizes bets needing marketing, pricing review, signal review, scope review, or decision based on active hypothesis evidence.

#### Scenario: Neglected marketing appears first
- **WHEN** a bet's active hypothesis has no recent exposure and another bet's active hypothesis has recent exposure
- **THEN** `/today` ranks the neglected marketing bet ahead of the recently exposed bet when other urgency is equal

#### Scenario: Scope creep warning appears
- **WHEN** a bet exceeds its build budget without sufficient active-hypothesis exposure or signal
- **THEN** `/today` shows a warning tied to the bet and its next marketing action

### Requirement: Bet detail supports focused updates
The system SHALL provide a bet detail view where users can edit active hypothesis evidence fields, log exposure, record signals, advance stage, pivot hypotheses, and record decisions.

#### Scenario: Gate failure shown in detail view
- **WHEN** a user tries to advance a bet from the detail view and required active hypothesis evidence is missing
- **THEN** the view shows the missing requirements without losing entered form data

#### Scenario: Ledger entry appears after logging
- **WHEN** a user logs an exposure or signal from the detail view
- **THEN** the new ledger entry appears in the bet's recent active-hypothesis activity
