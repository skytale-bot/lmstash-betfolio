## MODIFIED Requirements

### Requirement: Bet detail shows hypothesis history
The system SHALL show the active hypothesis, active hypothesis tags, and bounded pivot history on the bet detail view.

#### Scenario: Active hypothesis visible
- **WHEN** a user opens a bet detail view
- **THEN** the view shows the active hypothesis version, audience, pain, price hypothesis, primary channel, next marketing action, and active hypothesis tags

#### Scenario: Archived hypotheses visible
- **WHEN** a bet has archived hypotheses
- **THEN** the detail view shows their versions, pivot reasons, outcomes, archived dates, and archived hypothesis tags

### Requirement: Bet detail supports pivot workflow
The system SHALL provide a bet detail workflow for pivoting a bet into a new active hypothesis with optional replacement tags.

#### Scenario: Successful pivot from detail
- **WHEN** a user submits pivot reason and new hypothesis evidence from the detail view
- **THEN** the previous hypothesis is archived, the new hypothesis is active, and the detail view shows the new active hypothesis

#### Scenario: Pivot validation shown in detail
- **WHEN** a user submits an invalid pivot from the detail view
- **THEN** the view shows missing requirements without losing entered form data

#### Scenario: Pivot tags from detail
- **WHEN** a user submits replacement audience or channel tags during a pivot
- **THEN** the new active hypothesis shows the replacement tags and the archived hypothesis keeps its prior tags

### Requirement: Portfolio board shows all active bets compactly
The system SHALL provide a `/bets` board that groups bets by stage and displays evidence-oriented status and active hypothesis tags instead of completion percentages.

#### Scenario: Board card displays evidence
- **WHEN** a bet appears on the portfolio board
- **THEN** its card shows stage, primary channel, last exposure, strongest signal, next marketing action, and active hypothesis tags

### Requirement: Bet detail supports focused updates
The system SHALL provide a bet detail view where users can edit active hypothesis evidence fields, edit active hypothesis tags, log exposure, record signals, advance stage, pivot hypotheses, and record decisions.

#### Scenario: Gate failure shown in detail view
- **WHEN** a user tries to advance a bet from the detail view and required active hypothesis evidence is missing
- **THEN** the view shows the missing requirements without losing entered form data

#### Scenario: Ledger entry appears after logging
- **WHEN** a user logs an exposure or signal from the detail view
- **THEN** the new ledger entry appears in the bet's recent active-hypothesis activity

#### Scenario: Tag update shown in detail
- **WHEN** a user updates audience or channel tags from the detail view
- **THEN** the active hypothesis section shows the updated tags
