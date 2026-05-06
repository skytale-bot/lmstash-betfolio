## ADDED Requirements

### Requirement: Private command center requires web authentication
The system SHALL require an authenticated web session for private command-center routes and form actions.

#### Scenario: Anonymous visitor is redirected from today
- **WHEN** an anonymous visitor opens `/today`
- **THEN** the system redirects to login without rendering private triage data

#### Scenario: Logged-in user opens today
- **WHEN** a logged-in user opens `/today`
- **THEN** the system renders that user's private prioritized action queue

#### Scenario: Anonymous form post is rejected
- **WHEN** an anonymous visitor submits a private web form action
- **THEN** the system rejects or redirects the request without mutating private data

### Requirement: Web command center uses authenticated user scope
The system SHALL scope private web reads and writes to the logged-in user's Betfolio account.

#### Scenario: Bets board is user scoped
- **WHEN** a logged-in user opens `/bets`
- **THEN** the board shows only that user's private bets grouped by stage

#### Scenario: Bet detail is user scoped
- **WHEN** a logged-in user opens a bet detail route for a slug owned by another user
- **THEN** the system returns not found or forbidden without exposing the other user's bet details

#### Scenario: Web evidence logging is user scoped
- **WHEN** a logged-in user logs an exposure, signal, build session, build log, recommendation action, playbook action, or asset action
- **THEN** the system applies the mutation only to records owned by that user

### Requirement: Registration leads to ChatGPT connection guidance
The system SHALL make ChatGPT connection guidance available immediately after registration and from account settings.

#### Scenario: Registration shows next step
- **WHEN** a new user completes registration
- **THEN** the private UI offers a clear path to the ChatGPT connection page

#### Scenario: Account page shows OAuth parameters
- **WHEN** a logged-in user opens account settings
- **THEN** the page links to or embeds the user's ChatGPT connection parameters

#### Scenario: Connection page identifies current account
- **WHEN** the ChatGPT connection page renders
- **THEN** it shows the current Betfolio account identity so the user can confirm which account ChatGPT will access

### Requirement: Public portfolio routes remain anonymous and bounded
The system SHALL keep public portfolio routes accessible without login while preserving existing visibility rules and user ownership boundaries.

#### Scenario: Anonymous visitor opens public profile
- **WHEN** an anonymous visitor opens `/u/{handle}`
- **THEN** the page renders only public records for the profile owner according to existing visibility settings

#### Scenario: Private route links do not leak from public profile
- **WHEN** an anonymous visitor views a public profile
- **THEN** the page does not expose private command-center routes or private record identifiers for any user
