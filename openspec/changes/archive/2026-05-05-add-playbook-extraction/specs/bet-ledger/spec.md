## ADDED Requirements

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
