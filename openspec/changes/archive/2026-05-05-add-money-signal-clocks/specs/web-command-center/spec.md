## ADDED Requirements

### Requirement: Today view shows money signal clocks
The system SHALL show money signal clock status on `/today` alongside existing triage, recommendation, and build/marketing ratio context.

#### Scenario: Today renders stale money clock
- **WHEN** `/today` includes a bet whose active-hypothesis money signal clock is `stale`
- **THEN** the page shows the stale status, days since last money signal, rationale, and next action

#### Scenario: Today renders missing money clock
- **WHEN** `/today` includes a bet with no active-hypothesis money signal
- **THEN** the page shows the missing status and a next action to seek paid proof

#### Scenario: Today preserves existing triage context
- **WHEN** `/today` renders money signal clocks
- **THEN** existing triage reasons, recommendation nudges, and build/marketing ratio warnings remain visible when present

### Requirement: Bet detail shows money signal clock context
The system SHALL show the current money signal clock on bet detail using the shared money-clock read model.

#### Scenario: Detail shows latest money signal
- **WHEN** a user opens bet detail for a bet with an active-hypothesis money signal
- **THEN** the page shows the money clock status, last paid signal summary, days since the signal, and next action

#### Scenario: Detail shows missing active money evidence
- **WHEN** a user opens bet detail for a bet whose active hypothesis has no money signal
- **THEN** the page shows missing money evidence guidance without treating archived-hypothesis paid signals as active

#### Scenario: Mobile layout remains usable with money clocks
- **WHEN** `/today` and bet detail render at a mobile viewport width
- **THEN** money clock labels, actions, and existing controls remain readable and do not overlap
