## ADDED Requirements

### Requirement: Bets maintain hypothesis versions
The system SHALL maintain hypothesis versions for each bet and SHALL keep exactly one active hypothesis per bet.

#### Scenario: New bet creates initial hypothesis
- **WHEN** a user creates a bet
- **THEN** the system creates version 1 as the active hypothesis for that bet

#### Scenario: Existing bet bootstrap creates active hypothesis
- **WHEN** the application bootstraps a database containing a bet with no hypotheses
- **THEN** the system creates an active version 1 hypothesis from the bet's current evidence fields

### Requirement: Pivot archives current hypothesis
The system SHALL provide a pivot operation that archives the current active hypothesis with reason and outcome, then creates a new active hypothesis.

#### Scenario: Successful pivot
- **WHEN** a user pivots a bet with a reason and new audience, pain, price hypothesis, or primary channel
- **THEN** the previous hypothesis is archived and the new hypothesis becomes the only active hypothesis

#### Scenario: Pivot requires reason
- **WHEN** a user pivots a bet without a pivot reason
- **THEN** the system rejects the pivot and returns the missing reason requirement

#### Scenario: Pivot requires changed evidence
- **WHEN** a user pivots a bet without any new hypothesis evidence
- **THEN** the system rejects the pivot and returns the missing evidence requirement

### Requirement: Evidence entries are scoped to hypotheses
The system SHALL associate new exposure and signal entries with the active hypothesis for the bet.

#### Scenario: Log exposure after pivot
- **WHEN** a user logs an exposure after pivoting a bet
- **THEN** the exposure is associated with the new active hypothesis and not the archived hypothesis

#### Scenario: Record signal after pivot
- **WHEN** a user records a signal after pivoting a bet
- **THEN** the signal is associated with the new active hypothesis and not the archived hypothesis

## MODIFIED Requirements

### Requirement: Bet records capture market evidence
The system SHALL persist bets with fields needed to track distribution-first progress: name, slug, stage, active hypothesis, audience, pain, price hypothesis, primary channel, next marketing action, next build action, build budget, and visibility.

#### Scenario: Create minimal bet
- **WHEN** a user creates a bet with a name and slug
- **THEN** the system stores the bet in the initial stage with empty active hypothesis fields ready to be completed

#### Scenario: Update evidence fields
- **WHEN** a user updates audience, pain, price hypothesis, channel, or next actions for a bet
- **THEN** the system persists those fields on the active hypothesis without changing archived hypotheses or unrelated ledger entries

### Requirement: Stage gates enforce distribution before build
The system SHALL validate stage advancement through shared domain logic and reject advancement when active hypothesis evidence is missing.

#### Scenario: Block build without price and channel
- **WHEN** a bet is advanced into a build-focused stage without a price hypothesis or primary channel on its active hypothesis
- **THEN** the system rejects the advancement and returns the missing gate requirements

#### Scenario: Allow build after required evidence
- **WHEN** a bet's active hypothesis has audience, pain, price hypothesis, primary channel, next marketing action, build budget, and hypothesis-scoped exposure evidence
- **THEN** the system allows advancement into the build-focused stage

### Requirement: Exposure activity is logged separately from bets
The system SHALL record exposure events as append-only entries linked to a bet and active hypothesis with channel, audience, reference, count, notes, and occurred date.

#### Scenario: Log exposure
- **WHEN** a user records an exposure for a bet
- **THEN** the system adds a new exposure entry linked to the active hypothesis and updates the bet's last exposure date used by triage

### Requirement: Signals use explicit weight
The system SHALL record signals linked to a bet and active hypothesis with a kind, source, notes, optional value, occurred date, and weight of low, medium, or high.

#### Scenario: Record paid signal
- **WHEN** a user records a revenue or preorder signal
- **THEN** the system stores it as a high-weight signal for the active hypothesis unless the user explicitly chooses another weight
