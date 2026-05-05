# bet-ledger Specification

## Purpose
Defines the core Betfolio ledger: bets, active hypothesis versions, evidence entries, stage gates, decisions, and default playbooks.
## Requirements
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

### Requirement: Stage gates enforce distribution before build
The system SHALL validate stage advancement through shared domain logic and reject advancement when active hypothesis evidence is missing.

#### Scenario: Block build without price and channel
- **WHEN** a bet is advanced into a build-focused stage without a price hypothesis or primary channel on its active hypothesis
- **THEN** the system rejects the advancement and returns the missing gate requirements

#### Scenario: Allow build after required evidence
- **WHEN** a bet's active hypothesis has audience, pain, price hypothesis, primary channel, next marketing action, build budget, and hypothesis-scoped exposure evidence
- **THEN** the system allows advancement into the build-focused stage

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

### Requirement: Decisions close or redirect bets
The system SHALL allow bets to be decided as kill, park, iterate, double-down, turn-public, or merge-into-ecosystem with a required reason.

#### Scenario: Decide a bet
- **WHEN** a user records a decision with a valid decision type and reason
- **THEN** the system stores the decision and updates the bet status consistently with the decision

### Requirement: Default playbooks exist for empty state
The system SHALL seed default distribution playbooks for a new workspace and expose their audience and channel tags through the shared taxonomy.

#### Scenario: Fresh workspace playbooks
- **WHEN** the application starts with an empty database
- **THEN** the system makes at least three default playbooks available for use in MCP resources and the web UI

#### Scenario: Fresh workspace playbook tags
- **WHEN** the application starts with an empty database
- **THEN** default playbook audience and channel tags are available as reusable taxonomy tags

### Requirement: Playbooks capture reusable wins
The system SHALL persist reusable playbooks with source links to bets, active hypotheses, and optional evidence entries while preserving existing default playbooks.

#### Scenario: Extracted playbook has source bet
- **WHEN** a playbook is extracted from a bet
- **THEN** the playbook stores the source bet and source active hypothesis references

#### Scenario: Default playbooks remain available
- **WHEN** the application boots after adding user-created playbooks
- **THEN** seeded default playbooks remain available and are not duplicated

### Requirement: Bet ledger records playbook applications
The system SHALL persist playbook application entries linked to a bet and active hypothesis without replacing exposure, signal, decision, or pivot history.

#### Scenario: Apply playbook preserves evidence history
- **WHEN** a playbook is applied to a bet
- **THEN** the application is recorded without modifying existing exposures, signals, decisions, or archived hypotheses

#### Scenario: Pivot preserves prior application
- **WHEN** a bet is pivoted after a playbook was applied
- **THEN** the prior playbook application remains linked to the hypothesis that was active when it was recorded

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

### Requirement: Bet ledger records build-log entries
The system SHALL persist build-log entries linked to bets and hypotheses without mutating exposure, signal, decision, or pivot history.

#### Scenario: Build-log entry preserves source ledger
- **WHEN** a build-log entry is created from an exposure, signal, or decision
- **THEN** the source ledger event remains unchanged and the build-log entry stores a traceable source reference

#### Scenario: Pivot preserves prior build-log entry
- **WHEN** a bet is pivoted after a build-log entry was created
- **THEN** the build-log entry remains linked to the hypothesis that was active when it was created

#### Scenario: Closed bet keeps build-log history
- **WHEN** a bet is closed after publishing build-log entries
- **THEN** the entries remain available in private bet context and public visibility rules decide whether they are shown publicly

### Requirement: Bet ledger records build sessions
The system SHALL persist build-session entries linked to bets and hypotheses without mutating exposure, signal, decision, build-log, or pivot history.

#### Scenario: Build session preserves market evidence history
- **WHEN** a build session is logged for a bet
- **THEN** existing exposures, signals, decisions, build-log entries, and archived hypotheses remain unchanged

#### Scenario: Closed bet keeps build-session history
- **WHEN** a bet is closed after build sessions were logged
- **THEN** the build sessions remain available in private bet context

#### Scenario: Build session uses active hypothesis
- **WHEN** a build session is logged after a pivot
- **THEN** the new build session is linked to the current active hypothesis

