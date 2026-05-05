# public-portfolio-surface Specification

## Purpose
Defines public profile settings, public portfolio rendering, bet visibility filtering, and privacy-safe public read models.
## Requirements
### Requirement: Public profile settings control publication
The system SHALL persist a single local public profile with handle, display name, bio, links, and an enabled flag used by the public profile route.

#### Scenario: Disabled profile is not public
- **WHEN** a visitor opens `/u/{handle}` for a profile whose public enabled flag is false
- **THEN** the system returns a not-found response and does not render private portfolio data

#### Scenario: Enabled profile renders public identity
- **WHEN** a visitor opens `/u/{handle}` for an enabled profile with a matching handle
- **THEN** the page shows the profile display name, bio, links, and public portfolio sections

#### Scenario: Unknown handle is not public
- **WHEN** a visitor opens `/u/{handle}` that does not match the configured profile handle
- **THEN** the system returns a not-found response

### Requirement: Public portfolio filters bets by visibility
The system SHALL include only bets with public-facing visibility values on the public profile and SHALL exclude private bets.

#### Scenario: Private bet is hidden
- **WHEN** a bet has `private` visibility
- **THEN** the public profile does not include the bet name, hypothesis text, evidence, tags, or decision data

#### Scenario: Teaser bet is shown as limited card
- **WHEN** a bet has `teaser` visibility
- **THEN** the public profile shows a limited card with the bet name, stage or status, and a short public-safe summary without private evidence details

#### Scenario: Public bet is shown with allowed detail
- **WHEN** a bet has `public` visibility
- **THEN** the public profile shows the bet name, stage, status, active audience, active pain, primary channel, price hypothesis, public tags, and public-safe latest decision summary

### Requirement: Public output redacts private operational evidence
The system SHALL build public profile data from an allowlist of public fields and MUST exclude private operating details unless a later capability explicitly publishes them.

#### Scenario: Exposure and signal details are redacted
- **WHEN** a public profile renders a bet with logged exposures or signals
- **THEN** the page does not show private exposure notes, signal notes, raw references, next marketing actions, next build actions, or internal evidence ledger rows

#### Scenario: Archived hypotheses are redacted
- **WHEN** a public bet has archived hypotheses from pivots
- **THEN** the public profile does not show archived hypothesis pivot reasons, outcomes, or private history

#### Scenario: Build-log visibility remains bounded
- **WHEN** a bet has `build-log` visibility before build-log publishing exists
- **THEN** the public profile may show the bet as public-facing but does not invent or expose build-log entries

### Requirement: Public portfolio groups visible bets
The system SHALL group public-facing bets into portfolio sections that make the founder's current small-bets state scannable.

#### Scenario: Launched bets group
- **WHEN** public-facing bets are in launch, signal, or decision stages and are not closed
- **THEN** the public profile shows them in a launched or live section

#### Scenario: Building bets group
- **WHEN** public-facing bets are active and in problem, offer, price, exposure, or tiny-build stages
- **THEN** the public profile shows them in a building section

#### Scenario: Parked bets group
- **WHEN** public-facing bets have parked status
- **THEN** the public profile shows them in a parked section

### Requirement: Public profile shows published build-log entries
The system SHALL show published build-log entries on public profile bet cards when the bet is public-facing and its visibility allows build-log display.

#### Scenario: Build-log visibility shows entries
- **WHEN** a bet has `build-log` visibility and published build-log entries
- **THEN** the public profile shows those entries on the bet card

#### Scenario: Public visibility shows entries
- **WHEN** a bet has `public` visibility and published build-log entries
- **THEN** the public profile shows those entries with the bet's other public details

#### Scenario: Teaser visibility hides entries
- **WHEN** a bet has `teaser` visibility and published build-log entries
- **THEN** the public profile does not show the build-log entries

### Requirement: Public profile preserves build-log privacy boundaries
The system SHALL render build-log entries from public entry fields only and MUST NOT expose private source event notes, raw references, next actions, or archived hypothesis history.

#### Scenario: Published entry hides source notes
- **WHEN** a published build-log entry was created from a source event with private notes or raw references
- **THEN** the public profile shows only the public build-log title and body, not the private source fields

#### Scenario: Unpublished entry is hidden
- **WHEN** a build-log entry is draft or unpublished
- **THEN** the public profile does not show the entry title or body

