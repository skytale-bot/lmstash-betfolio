## ADDED Requirements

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
