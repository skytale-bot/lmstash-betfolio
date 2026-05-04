## ADDED Requirements

### Requirement: Today view prioritizes action over inventory
The system SHALL provide a `/today` view that prioritizes bets needing marketing, pricing review, signal review, scope review, or decision.

#### Scenario: Neglected marketing appears first
- **WHEN** a bet has no recent exposure and another bet has recent exposure
- **THEN** `/today` ranks the neglected marketing bet ahead of the recently exposed bet when other urgency is equal

#### Scenario: Scope creep warning appears
- **WHEN** a bet exceeds its build budget without sufficient exposure or signal
- **THEN** `/today` shows a warning tied to the bet and its next marketing action

### Requirement: Portfolio board shows all active bets compactly
The system SHALL provide a `/bets` board that groups bets by stage and displays evidence-oriented status instead of completion percentages.

#### Scenario: Board card displays evidence
- **WHEN** a bet appears on the portfolio board
- **THEN** its card shows stage, primary channel, last exposure, strongest signal, and next marketing action

### Requirement: Bet detail supports focused updates
The system SHALL provide a bet detail view where users can edit evidence fields, log exposure, record signals, advance stage, and record decisions.

#### Scenario: Gate failure shown in detail view
- **WHEN** a user tries to advance a bet from the detail view and required gate evidence is missing
- **THEN** the view shows the missing requirements without losing entered form data

#### Scenario: Ledger entry appears after logging
- **WHEN** a user logs an exposure or signal from the detail view
- **THEN** the new ledger entry appears in the bet's recent activity

### Requirement: Web UI meets basic quality bar
The system SHALL present a polished, responsive interface with readable typography, consistent spacing, clear actions, and no overlapping text at common desktop and mobile widths.

#### Scenario: Mobile layout remains usable
- **WHEN** the `/today`, `/bets`, and bet detail views are rendered at a mobile viewport width
- **THEN** primary controls remain reachable, text remains readable, and content does not overlap
