# money-signal-clocks Specification

## Purpose
TBD - created by archiving change add-money-signal-clocks. Update Purpose after archive.
## Requirements
### Requirement: Money signal clocks derive from active-hypothesis paid signals
The system SHALL compute money signal clocks from explicit paid signal kinds linked to a bet's active hypothesis.

#### Scenario: Revenue signal resets clock
- **WHEN** a bet's active hypothesis has a `revenue` signal with an occurred date
- **THEN** the money signal clock uses that signal as paid evidence and calculates days since that date

#### Scenario: Preorder signal resets clock
- **WHEN** a bet's active hypothesis has a `preorder` signal with an occurred date
- **THEN** the money signal clock uses that signal as paid evidence and calculates days since that date

#### Scenario: Non-money signal does not reset clock
- **WHEN** a bet's active hypothesis has only non-money signals such as interviews, waitlist joins, or qualitative feedback
- **THEN** the money signal clock remains `missing` for that active hypothesis

### Requirement: Money signal clocks preserve pivot boundaries
The system SHALL ignore paid signals from archived hypotheses when computing the active money signal clock.

#### Scenario: Pivot clears active money freshness
- **WHEN** a bet is pivoted after a paid signal was recorded on the previous hypothesis
- **THEN** the new active hypothesis money signal clock does not use the archived paid signal

#### Scenario: New hypothesis paid signal starts new clock
- **WHEN** a paid signal is recorded after a pivot
- **THEN** the money signal clock uses the paid signal linked to the new active hypothesis

### Requirement: Money signal clocks classify freshness deterministically
The system SHALL classify money signal clocks with deterministic statuses and explainable threshold fields.

#### Scenario: Fresh money signal
- **WHEN** the latest active-hypothesis money signal occurred inside the fresh threshold
- **THEN** the clock status is `fresh` and includes days since last money signal

#### Scenario: Cooling money signal
- **WHEN** the latest active-hypothesis money signal is older than the fresh threshold and inside the cooling threshold
- **THEN** the clock status is `cooling` and includes a next action to follow up or run a pricing test

#### Scenario: Stale money signal
- **WHEN** the latest active-hypothesis money signal is older than the cooling threshold
- **THEN** the clock status is `stale` and includes a next action to seek paid proof or make a decision

#### Scenario: Missing money signal
- **WHEN** a bet's active hypothesis has no money signal
- **THEN** the clock status is `missing` and includes a next action to ask for payment, preorder, or paid pilot evidence

### Requirement: Money signal clock read model is bounded and explainable
The system SHALL return user-facing money signal clock summaries without internal database identifiers or unrelated private records.

#### Scenario: Clock payload includes explainable fields
- **WHEN** money signal clock status is requested
- **THEN** the result includes bet slug, bet name, status, threshold days, days since last money signal when present, last money signal summary when present, rationale, and next action

#### Scenario: Clock payload excludes unrelated records
- **WHEN** multiple bets have money signals
- **THEN** a bet's money signal clock includes only signals linked to that bet and active hypothesis

#### Scenario: Clock list is bounded
- **WHEN** money signal clocks are requested for portfolio triage
- **THEN** the system returns a bounded list ordered by urgency and existing triage priority

