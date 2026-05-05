## ADDED Requirements

### Requirement: MCP resources expose flywheel context
The system SHALL expose a read-only `betfolio://flywheel` MCP resource backed by the shared flywheel read model.

#### Scenario: Discover flywheel resource
- **WHEN** an MCP client lists Betfolio resources
- **THEN** `betfolio://flywheel` appears with the other read-only portfolio resources

#### Scenario: Read flywheel resource
- **WHEN** ChatGPT reads `betfolio://flywheel`
- **THEN** the resource returns repeated tags, strong signals, failed hypotheses, reusable playbooks, recent applications, and summary counts using bounded public fields

#### Scenario: Flywheel resource preserves privacy
- **WHEN** ChatGPT reads `betfolio://flywheel`
- **THEN** the payload excludes raw internal IDs, join table metadata, secrets, and unrelated private rows
