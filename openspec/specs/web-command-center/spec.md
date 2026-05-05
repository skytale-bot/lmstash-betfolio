# web-command-center Specification

## Purpose
Defines the local web command center for daily triage, portfolio scanning, bet detail workflows, hypothesis pivots, and responsive UI quality.
## Requirements
### Requirement: Bet detail shows hypothesis history
The system SHALL show the active hypothesis, active hypothesis tags, and bounded pivot history on the bet detail view.

#### Scenario: Active hypothesis visible
- **WHEN** a user opens a bet detail view
- **THEN** the view shows the active hypothesis version, audience, pain, price hypothesis, primary channel, next marketing action, and active hypothesis tags

#### Scenario: Archived hypotheses visible
- **WHEN** a bet has archived hypotheses
- **THEN** the detail view shows their versions, pivot reasons, outcomes, archived dates, and archived hypothesis tags

### Requirement: Bet detail supports pivot workflow
The system SHALL provide a bet detail workflow for pivoting a bet into a new active hypothesis with optional replacement tags.

#### Scenario: Successful pivot from detail
- **WHEN** a user submits pivot reason and new hypothesis evidence from the detail view
- **THEN** the previous hypothesis is archived, the new hypothesis is active, and the detail view shows the new active hypothesis

#### Scenario: Pivot validation shown in detail
- **WHEN** a user submits an invalid pivot from the detail view
- **THEN** the view shows missing requirements without losing entered form data

#### Scenario: Pivot tags from detail
- **WHEN** a user submits replacement audience or channel tags during a pivot
- **THEN** the new active hypothesis shows the replacement tags and the archived hypothesis keeps its prior tags

### Requirement: Today view prioritizes action over inventory
The system SHALL provide a `/today` view that prioritizes bets needing marketing, pricing review, signal review, scope review, or decision based on active hypothesis evidence.

#### Scenario: Neglected marketing appears first
- **WHEN** a bet's active hypothesis has no recent exposure and another bet's active hypothesis has recent exposure
- **THEN** `/today` ranks the neglected marketing bet ahead of the recently exposed bet when other urgency is equal

#### Scenario: Scope creep warning appears
- **WHEN** a bet exceeds its build budget without sufficient active-hypothesis exposure or signal
- **THEN** `/today` shows a warning tied to the bet and its next marketing action

### Requirement: Portfolio board shows all active bets compactly
The system SHALL provide a `/bets` board that groups bets by stage and displays evidence-oriented status and active hypothesis tags instead of completion percentages.

#### Scenario: Board card displays evidence
- **WHEN** a bet appears on the portfolio board
- **THEN** its card shows stage, primary channel, last exposure, strongest signal, next marketing action, and active hypothesis tags

### Requirement: Bet detail supports focused updates
The system SHALL provide a bet detail view where users can edit active hypothesis evidence fields, edit active hypothesis tags, log exposure, record signals, advance stage, pivot hypotheses, and record decisions.

#### Scenario: Gate failure shown in detail view
- **WHEN** a user tries to advance a bet from the detail view and required active hypothesis evidence is missing
- **THEN** the view shows the missing requirements without losing entered form data

#### Scenario: Ledger entry appears after logging
- **WHEN** a user logs an exposure or signal from the detail view
- **THEN** the new ledger entry appears in the bet's recent active-hypothesis activity

#### Scenario: Tag update shown in detail
- **WHEN** a user updates audience or channel tags from the detail view
- **THEN** the active hypothesis section shows the updated tags

### Requirement: Web UI meets basic quality bar
The system SHALL present a polished, responsive interface with readable typography, consistent spacing, clear actions, and no overlapping text at common desktop and mobile widths.

#### Scenario: Mobile layout remains usable
- **WHEN** the `/today`, `/bets`, and bet detail views are rendered at a mobile viewport width
- **THEN** primary controls remain reachable, text remains readable, and content does not overlap

### Requirement: Web UI supports playbook extraction
The system SHALL provide a compact web workflow for extracting a reusable playbook from a bet's active hypothesis and evidence.

#### Scenario: Extract playbook from detail
- **WHEN** a user submits a playbook extraction form from bet detail with a name, steps, and rationale
- **THEN** the system creates the playbook and shows it in the playbook surface

#### Scenario: Extraction validation shown in detail
- **WHEN** a user submits an invalid playbook extraction form
- **THEN** the detail view shows missing requirements without losing entered form data

### Requirement: Web UI lists and edits playbooks
The system SHALL provide a web playbook surface that lists seeded and user-created playbooks and allows editing user-created playbooks.

#### Scenario: View playbooks page
- **WHEN** a user opens the playbooks page
- **THEN** the page shows seeded and user-created playbooks with tags, steps, and source summaries

#### Scenario: Edit user-created playbook
- **WHEN** a user edits a user-created playbook from the playbook surface
- **THEN** the page persists the edits and shows the updated playbook

### Requirement: Web UI supports applying playbooks to bets
The system SHALL provide a bet detail workflow for applying a playbook to the bet's active hypothesis with notes.

#### Scenario: Apply playbook from detail
- **WHEN** a user applies a playbook from bet detail with notes
- **THEN** the detail view shows the applied playbook in the bet context

#### Scenario: Apply validation shown in detail
- **WHEN** a user applies a missing or unknown playbook
- **THEN** the detail view shows the missing requirement without losing entered notes

### Requirement: Web command center includes flywheel dashboard
The system SHALL provide a `/flywheel` web route and navigation entry that render the shared flywheel read model.

#### Scenario: Open flywheel dashboard
- **WHEN** a user opens `/flywheel`
- **THEN** the page shows reusable playbooks, repeated audience/channel tags, strong signals, failed hypotheses, and recent playbook applications

#### Scenario: Navigate to flywheel dashboard
- **WHEN** a user views the primary web navigation
- **THEN** a Flywheel navigation entry is available and marks active on `/flywheel`

### Requirement: Flywheel dashboard supports compact filters
The system SHALL let users filter `/flywheel` by tag, stage, status or decision, and signal weight using query parameters.

#### Scenario: Filter flywheel by tag in web UI
- **WHEN** a user opens `/flywheel?tag=seo`
- **THEN** the page renders flywheel sections scoped to the `seo` tag and preserves the active filter in the UI

#### Scenario: Filter flywheel by stage in web UI
- **WHEN** a user opens `/flywheel?stage=launch`
- **THEN** bet-scoped flywheel sections only show records connected to launch-stage bets

### Requirement: Today view shows recommendation nudges
The system SHALL show bounded recommendation nudges on `/today` alongside existing
triage reasons so the founder can reuse past playbooks and avoid repeated failed
hypotheses while choosing the next market action.

#### Scenario: Today renders playbook nudge
- **WHEN** `/today` includes a bet with a matching playbook recommendation
- **THEN** the page shows the playbook nudge with matched tags, rationale, and an action to apply or inspect the playbook

#### Scenario: Today renders warning nudge
- **WHEN** `/today` includes a bet with a matching failed-hypothesis warning
- **THEN** the page shows the warning nudge with matched tags, source outcome, and suggested caution

### Requirement: Web UI supports recommendation actions
The system SHALL provide web actions for dismissing recommendation nudges and applying
playbook recommendation nudges without leaving the shared domain workflow.

#### Scenario: Dismiss nudge from web
- **WHEN** a user dismisses a recommendation nudge from `/today` or `/flywheel`
- **THEN** the nudge no longer appears in later web recommendation sections

#### Scenario: Apply playbook nudge from web
- **WHEN** a user applies a playbook recommendation nudge from the web UI with notes
- **THEN** the target bet records the playbook application and the applied nudge no longer appears

#### Scenario: Web shows invalid nudge action
- **WHEN** a user submits an invalid recommendation action from the web UI
- **THEN** the page shows the validation error without mutating bets, hypotheses, playbooks, or ledger entries

### Requirement: Web command center manages public profile settings
The system SHALL provide a private web workflow for editing the local public profile settings used by `/u/{handle}`.

#### Scenario: Open profile settings
- **WHEN** a user opens the profile settings page from the private navigation
- **THEN** the page shows editable fields for handle, display name, bio, links, and public enabled state

#### Scenario: Save valid profile settings
- **WHEN** a user submits valid profile settings
- **THEN** the system persists the settings and shows the public profile path for the configured handle

#### Scenario: Reject invalid profile handle
- **WHEN** a user submits a missing or invalid profile handle
- **THEN** the settings page shows the validation error without losing entered form data

### Requirement: Web command center preserves bet visibility editing
The system SHALL keep bet visibility editable from the bet detail evidence workflow using only valid public states.

#### Scenario: Detail shows visibility choices
- **WHEN** a user opens a bet detail page
- **THEN** the visibility control offers `private`, `teaser`, `build-log`, and `public`

#### Scenario: Invalid visibility shown in detail
- **WHEN** a user submits an invalid visibility value from the detail workflow
- **THEN** the detail page shows the validation error and does not publish the bet

### Requirement: Bet detail manages build-log entries
The system SHALL provide private bet detail workflows for creating, editing, publishing, unpublishing, and inspecting build-log entries for the current bet.

#### Scenario: Create manual build-log entry from detail
- **WHEN** a user submits a build-log title and body from bet detail
- **THEN** the system stores a draft entry and shows it in the bet's build-log section

#### Scenario: Publish and unpublish from detail
- **WHEN** a user publishes or unpublishes a build-log entry from bet detail
- **THEN** the entry state changes and the detail page shows the updated state

#### Scenario: Build-log validation shown in detail
- **WHEN** a user submits an invalid build-log entry from detail
- **THEN** the detail view shows missing requirements without losing entered form data

### Requirement: Bet detail can publish source events
The system SHALL provide actions on recent exposures, signals, and decisions to create build-log entries from those source events.

#### Scenario: Create draft from exposure
- **WHEN** a user creates a build-log entry from a recent exposure in bet detail
- **THEN** the detail page shows a draft entry with a safe public summary linked to that exposure

#### Scenario: Create draft from signal
- **WHEN** a user creates a build-log entry from a recent signal in bet detail
- **THEN** the detail page shows a draft entry with a safe public summary linked to that signal

#### Scenario: Create draft from decision
- **WHEN** a user creates a build-log entry from a recent decision in bet detail
- **THEN** the detail page shows a draft entry with a safe public summary linked to that decision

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

### Requirement: Web command center lists reusable assets
The system SHALL provide a private `/assets` route and navigation entry for listing reusable assets with compact filters.

#### Scenario: Open assets page
- **WHEN** a user opens `/assets`
- **THEN** the page shows active assets with kind, name, summary, tags, source summaries, and links to inspect or edit each asset

#### Scenario: Navigate to assets page
- **WHEN** a user views the primary web navigation
- **THEN** an Assets navigation entry is available and marks active on `/assets`

#### Scenario: Filter assets page
- **WHEN** a user opens `/assets?kind=copy&tag=seo`
- **THEN** the page shows only matching assets and preserves the active filters in the UI

### Requirement: Web command center manages assets
The system SHALL provide private web workflows for creating, editing, archiving, and inspecting assets through shared domain services.

#### Scenario: Create asset from assets page
- **WHEN** a user submits a valid asset form from `/assets`
- **THEN** the system creates the asset and shows it in the asset list

#### Scenario: Edit asset from assets page
- **WHEN** a user edits an existing asset's name, kind, summary, content, reference URL, status, or tags
- **THEN** the system persists the edits and shows the updated asset

#### Scenario: Asset validation shown in web UI
- **WHEN** a user submits an invalid asset form
- **THEN** the page shows missing requirements without losing entered form data

### Requirement: Bet detail shows and creates linked assets
The system SHALL show assets linked to the current bet on bet detail and allow creating a new asset from the bet context.

#### Scenario: Detail shows linked assets
- **WHEN** a user opens bet detail for a bet with linked assets
- **THEN** the page shows those assets with kind, summary, tags, and source context

#### Scenario: Create linked asset from detail
- **WHEN** a user creates an asset from bet detail
- **THEN** the system links the asset to the bet and active hypothesis and returns to the detail view with the asset visible

#### Scenario: Linked asset validation shown in detail
- **WHEN** a user submits an invalid linked asset from bet detail
- **THEN** the detail view shows missing requirements without losing entered asset form data
