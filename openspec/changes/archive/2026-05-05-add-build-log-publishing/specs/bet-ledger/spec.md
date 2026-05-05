## ADDED Requirements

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
