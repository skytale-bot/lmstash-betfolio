## ADDED Requirements

### Requirement: MCP resources expose recommendation nudges
The system SHALL expose recommendation nudges through MCP-readable resources using the
same shared recommendation read model used by the web UI.

#### Scenario: Read recommendations resource
- **WHEN** ChatGPT reads `betfolio://recommendations`
- **THEN** the resource returns bounded recommendation nudges with stable keys, target bet summaries, nudge types, matched tags, scores, rationale, source summaries, and next actions

#### Scenario: Today resource includes recommendations
- **WHEN** ChatGPT reads `betfolio://today`
- **THEN** the resource includes recommendation nudges relevant to the prioritized today items without removing existing triage fields

#### Scenario: Recommendation resource preserves privacy
- **WHEN** ChatGPT reads recommendation nudges
- **THEN** the payload excludes raw internal IDs, join table metadata, secrets, and unrelated private rows

### Requirement: MCP tools support recommendation actions
The system SHALL expose MCP tools for dismissing recommendation nudges and applying
playbook recommendation nudges through shared domain services.

#### Scenario: Dismiss recommendation through ChatGPT
- **WHEN** ChatGPT calls `dismiss_recommendation_nudge` with a valid stable nudge key
- **THEN** the tool stores the dismissal and returns structured confirmation

#### Scenario: Apply recommendation through ChatGPT
- **WHEN** ChatGPT calls `apply_recommendation_nudge` for a valid playbook nudge with notes
- **THEN** the tool records the playbook application for the target active hypothesis, dismisses the nudge, and returns structured confirmation

#### Scenario: Reject invalid recommendation action through ChatGPT
- **WHEN** ChatGPT calls a recommendation action with an unknown key or tries to apply a non-applyable warning nudge
- **THEN** the tool rejects the operation and returns structured missing or invalid requirements
