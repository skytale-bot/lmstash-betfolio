## ADDED Requirements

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
