## ADDED Requirements

### Requirement: Bet records capture market evidence
The system SHALL persist bets with fields needed to track distribution-first progress: name, slug, stage, audience, pain, price hypothesis, primary channel, next marketing action, next build action, build budget, and visibility.

#### Scenario: Create minimal bet
- **WHEN** a user creates a bet with a name and slug
- **THEN** the system stores the bet in the initial stage with empty evidence fields ready to be completed

#### Scenario: Update evidence fields
- **WHEN** a user updates audience, pain, price hypothesis, channel, or next actions for a bet
- **THEN** the system persists those fields without changing unrelated evidence or ledger entries

### Requirement: Stage gates enforce distribution before build
The system SHALL validate stage advancement through shared domain logic and reject advancement when required evidence is missing.

#### Scenario: Block build without price and channel
- **WHEN** a bet is advanced into a build-focused stage without a price hypothesis or primary channel
- **THEN** the system rejects the advancement and returns the missing gate requirements

#### Scenario: Allow build after required evidence
- **WHEN** a bet has audience, pain, price hypothesis, primary channel, next marketing action, build budget, and exposure evidence
- **THEN** the system allows advancement into the build-focused stage

### Requirement: Exposure activity is logged separately from bets
The system SHALL record exposure events as append-only entries linked to a bet with channel, audience, reference, count, notes, and occurred date.

#### Scenario: Log exposure
- **WHEN** a user records an exposure for a bet
- **THEN** the system adds a new exposure entry and updates the bet's last exposure date used by triage

### Requirement: Signals use explicit weight
The system SHALL record signals with a kind, source, notes, optional value, occurred date, and weight of low, medium, or high.

#### Scenario: Record paid signal
- **WHEN** a user records a revenue or preorder signal
- **THEN** the system stores it as a high-weight signal unless the user explicitly chooses another weight

### Requirement: Decisions close or redirect bets
The system SHALL allow bets to be decided as kill, park, iterate, double-down, turn-public, or merge-into-ecosystem with a required reason.

#### Scenario: Decide a bet
- **WHEN** a user records a decision with a valid decision type and reason
- **THEN** the system stores the decision and updates the bet status consistently with the decision

### Requirement: Default playbooks exist for empty state
The system SHALL seed default distribution playbooks for a new workspace.

#### Scenario: Fresh workspace playbooks
- **WHEN** the application starts with an empty database
- **THEN** the system makes at least three default playbooks available for use in MCP resources and the web UI
