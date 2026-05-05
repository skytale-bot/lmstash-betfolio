# taxonomy-tags Specification

## Purpose
TBD - created by archiving change add-taxonomy-tags. Update Purpose after archive.
## Requirements
### Requirement: Taxonomy tags are reusable by kind
The system SHALL persist reusable taxonomy tags with a kind of audience or channel, a normalized slug, and a user-visible name.

#### Scenario: Create tag from label
- **WHEN** a user or MCP client provides a new audience tag label
- **THEN** the system stores one audience tag with a normalized slug and display name

#### Scenario: Reuse existing tag
- **WHEN** a user or MCP client provides a tag label whose normalized slug and kind already exist
- **THEN** the system reuses the existing tag instead of creating a duplicate

#### Scenario: Reject unknown kind
- **WHEN** a user or MCP client attempts to create a tag with a kind other than audience or channel
- **THEN** the system rejects the tag and returns the missing or invalid kind requirement

### Requirement: Hypotheses carry audience and channel tags
The system SHALL allow the active hypothesis for a bet to have audience tags and channel tags without replacing the free-text evidence fields.

#### Scenario: Set active hypothesis tags
- **WHEN** a user or MCP client sets audience and channel tags for a bet
- **THEN** the system attaches those tags to the active hypothesis and leaves archived hypotheses unchanged

#### Scenario: Pivot starts with copied tags unless changed
- **WHEN** a user pivots a bet without providing replacement tags
- **THEN** the new active hypothesis retains the previous active hypothesis tags

#### Scenario: Pivot accepts replacement tags
- **WHEN** a user pivots a bet with replacement audience or channel tags
- **THEN** the new active hypothesis receives the replacement tags and the archived hypothesis keeps its prior tags

### Requirement: Ledger evidence can carry tags
The system SHALL allow exposure and signal entries to carry audience and channel tags tied to the evidence event.

#### Scenario: Log tagged exposure
- **WHEN** a user or MCP client logs an exposure with channel tags
- **THEN** the system stores the exposure and attaches the channel tags to that exposure

#### Scenario: Record tagged signal
- **WHEN** a user or MCP client records a signal with audience or channel tags
- **THEN** the system stores the signal and attaches those tags to that signal

### Requirement: Playbook tags use the taxonomy
The system SHALL expose playbook audience and channel tags through the shared taxonomy vocabulary.

#### Scenario: Seed playbook taxonomy tags
- **WHEN** the application bootstraps a new workspace
- **THEN** default playbook audience and channel tags are available as reusable taxonomy tags

#### Scenario: Read playbook tags
- **WHEN** playbooks are listed
- **THEN** each playbook includes its audience and channel tags as normalized taxonomy tag objects

