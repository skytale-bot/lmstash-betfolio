## ADDED Requirements

### Requirement: Today view shows build marketing ratio warnings
The system SHALL show build/marketing ratio warnings on `/today` when active bets have recent build work outpacing recent exposure activity.

#### Scenario: Today renders ratio warning
- **WHEN** `/today` includes a bet whose build/marketing ratio status is `warning`
- **THEN** the page shows the warning with recent build minutes, recent exposure count, and a next marketing action

#### Scenario: Today keeps balanced bets lower urgency
- **WHEN** one bet has a ratio warning and another bet has balanced recent build and exposure activity
- **THEN** `/today` ranks or labels the warning bet as needing distribution attention

### Requirement: Bet detail manages build sessions
The system SHALL provide a private bet detail workflow for logging build sessions and inspecting recent build/marketing ratio status.

#### Scenario: Log build session from detail
- **WHEN** a user submits build minutes and summary from bet detail
- **THEN** the system stores the build session and shows it in the bet's recent activity

#### Scenario: Build session validation shown in detail
- **WHEN** a user submits an invalid build session from bet detail
- **THEN** the detail view shows missing requirements without losing entered form data

#### Scenario: Bet detail shows ratio status
- **WHEN** a user opens bet detail for a bet with recent build sessions
- **THEN** the page shows the current build/marketing ratio status and explainable metrics
