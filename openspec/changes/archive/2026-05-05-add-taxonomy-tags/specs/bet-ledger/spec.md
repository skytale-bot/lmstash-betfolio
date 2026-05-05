## MODIFIED Requirements

### Requirement: Bet records capture market evidence
The system SHALL persist bets with fields needed to track distribution-first progress: name, slug, stage, active hypothesis, audience, pain, price hypothesis, primary channel, next marketing action, next build action, build budget, visibility, and active hypothesis taxonomy tags.

#### Scenario: Create minimal bet
- **WHEN** a user creates a bet with a name and slug
- **THEN** the system stores the bet in the initial stage with empty active hypothesis fields ready to be completed

#### Scenario: Update evidence fields
- **WHEN** a user updates audience, pain, price hypothesis, channel, or next actions for a bet
- **THEN** the system persists those fields on the active hypothesis without changing archived hypotheses or unrelated ledger entries

#### Scenario: Update active hypothesis tags
- **WHEN** a user updates audience or channel tags for a bet
- **THEN** the system persists those tags on the active hypothesis without changing archived hypotheses or unrelated ledger entries

### Requirement: Exposure activity is logged separately from bets
The system SHALL record exposure events as append-only entries linked to a bet and active hypothesis with channel, audience, reference, count, notes, occurred date, and optional taxonomy tags.

#### Scenario: Log exposure
- **WHEN** a user records an exposure for a bet
- **THEN** the system adds a new exposure entry linked to the active hypothesis and updates the bet's last exposure date used by triage

#### Scenario: Log tagged exposure
- **WHEN** a user records an exposure with audience or channel tags
- **THEN** the system adds the exposure and attaches those tags to the exposure entry

### Requirement: Signals use explicit weight
The system SHALL record signals linked to a bet and active hypothesis with a kind, source, notes, optional value, occurred date, weight of low, medium, or high, and optional taxonomy tags.

#### Scenario: Record paid signal
- **WHEN** a user records a revenue or preorder signal
- **THEN** the system stores it as a high-weight signal for the active hypothesis unless the user explicitly chooses another weight

#### Scenario: Record tagged signal
- **WHEN** a user records a signal with audience or channel tags
- **THEN** the system stores the signal and attaches those tags to the signal entry

### Requirement: Default playbooks exist for empty state
The system SHALL seed default distribution playbooks for a new workspace and expose their audience and channel tags through the shared taxonomy.

#### Scenario: Fresh workspace playbooks
- **WHEN** the application starts with an empty database
- **THEN** the system makes at least three default playbooks available for use in MCP resources and the web UI

#### Scenario: Fresh workspace playbook tags
- **WHEN** the application starts with an empty database
- **THEN** default playbook audience and channel tags are available as reusable taxonomy tags
