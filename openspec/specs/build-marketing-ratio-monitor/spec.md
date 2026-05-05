# build-marketing-ratio-monitor Specification

## Purpose
TBD - created by archiving change add-build-marketing-ratio-monitor. Update Purpose after archive.
## Requirements
### Requirement: Build sessions are logged explicitly
The system SHALL persist build sessions as explicit records linked to a bet and the active hypothesis at the time they are logged.

#### Scenario: Log build session
- **WHEN** a user logs build minutes with a summary for a bet
- **THEN** the system stores a build session linked to the bet and active hypothesis

#### Scenario: Reject build session without minutes
- **WHEN** a user logs a build session without positive minutes
- **THEN** the system rejects the operation with a missing or invalid `minutes` requirement

#### Scenario: Reject build session without summary
- **WHEN** a user logs a build session without a summary
- **THEN** the system rejects the operation with a missing `summary` requirement

### Requirement: Build sessions preserve pivot boundaries
The system SHALL keep build sessions linked to the hypothesis that was active when they were recorded.

#### Scenario: Pivot preserves prior build session
- **WHEN** a bet is pivoted after a build session was logged
- **THEN** the build session remains linked to the archived hypothesis and does not count against the new active hypothesis ratio

### Requirement: Build marketing ratio is computed from recent active work
The system SHALL compute build/marketing ratio status from recent active-hypothesis build sessions and exposure events.

#### Scenario: No build work is ok
- **WHEN** a bet has no recent build sessions for the active hypothesis
- **THEN** the ratio status is `ok`

#### Scenario: Build work without exposure warns
- **WHEN** a bet has recent build minutes above the warning threshold and no recent exposure events for the active hypothesis
- **THEN** the ratio status is `warning` and explains that build work is outpacing marketing

#### Scenario: Build work with enough exposure is ok
- **WHEN** a bet has recent build sessions and enough recent exposure events for the active hypothesis
- **THEN** the ratio status is `ok`

#### Scenario: Ratio exposes explainable metrics
- **WHEN** build/marketing ratio status is requested
- **THEN** the result includes recent build minutes, recent exposure count, minutes per exposure when available, status, and a human-readable reason

### Requirement: Build marketing ratio read model is bounded
The system SHALL return bounded recent build-session data for private bet context without exposing unrelated private records.

#### Scenario: Private bet context lists recent build sessions
- **WHEN** a user opens private bet context
- **THEN** the system lists recent build sessions for that bet ordered newest first

#### Scenario: Build sessions from other bets are excluded
- **WHEN** build sessions exist for multiple bets
- **THEN** a bet's ratio and recent build-session list include only sessions for that bet

