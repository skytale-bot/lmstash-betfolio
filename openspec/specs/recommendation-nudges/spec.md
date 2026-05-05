# recommendation-nudges Specification

## Purpose
Defines deterministic reusable-learning suggestions that connect active and parked bets
to matching playbooks and archived failed hypotheses.

## Requirements
### Requirement: Recommendation read model generates nudges
The system SHALL provide a shared recommendation read model that generates bounded,
deterministic nudges for active and parked bets from existing tags, playbooks, playbook
applications, weighted signals, and archived hypotheses.

#### Scenario: Generate playbook nudge from overlapping tags
- **WHEN** an active bet shares audience or channel tags with a reusable playbook
- **THEN** the recommendation read model returns a playbook nudge for that bet with the matched tags, source playbook summary, score, and suggested action

#### Scenario: Generate warning nudge from failed hypothesis
- **WHEN** an active or parked bet shares audience or channel tags with an archived failed hypothesis from another bet
- **THEN** the recommendation read model returns a warning nudge with the matched tags, pivot reason, outcome, score, and suggested caution

#### Scenario: Exclude closed bets
- **WHEN** a bet is closed
- **THEN** the recommendation read model does not generate nudges for that bet

### Requirement: Recommendation nudges are explainable and bounded
The system SHALL return recommendation nudges as user-facing summaries with stable keys,
types, scores, matched tags, source summaries, rationale strings, and next actions, while
excluding raw internal database identifiers.

#### Scenario: Nudge payload avoids internals
- **WHEN** a recommendation nudge is returned
- **THEN** it contains a stable key, nudge type, target bet slug/name, matched tags, score, rationale, next action, and source summary without raw internal IDs or join metadata

#### Scenario: Nudge list is bounded
- **WHEN** many possible recommendations match a bet
- **THEN** the read model returns only the highest-ranked bounded set for that bet and overall request

### Requirement: Recommendation ranking is deterministic
The system SHALL rank recommendation nudges deterministically using transparent rule
weights for matched tag count, source signal strength, source playbook provenance, prior
application count, and failed-hypothesis outcome completeness.

#### Scenario: Stronger evidence ranks first
- **WHEN** two playbook nudges match the same bet with equal tag overlap but only one has high-weight source signal evidence
- **THEN** the high-signal nudge ranks ahead of the other nudge

#### Scenario: More tag overlap ranks first
- **WHEN** two nudges have the same source evidence strength but one matches more target hypothesis tags
- **THEN** the nudge with more matched tags ranks ahead of the other nudge

### Requirement: Recommendation nudges can be dismissed
The system SHALL allow users and MCP clients to dismiss a recommendation nudge by stable
nudge key so the dismissed nudge is excluded from later recommendation reads.

#### Scenario: Dismiss nudge
- **WHEN** a user dismisses a recommendation nudge by stable key
- **THEN** later recommendation reads exclude that nudge and return structured confirmation

#### Scenario: Reject unknown dismissal
- **WHEN** a user dismisses an unknown or malformed recommendation nudge key
- **THEN** the system rejects the operation with a clear missing or invalid requirement

### Requirement: Playbook nudges can be applied
The system SHALL allow playbook recommendation nudges to be applied through the existing
playbook application workflow for the target bet's active hypothesis.

#### Scenario: Apply playbook nudge
- **WHEN** a user applies a playbook recommendation nudge with notes
- **THEN** the system records the playbook application for the target active hypothesis and dismisses the applied nudge

#### Scenario: Do not apply warning nudge
- **WHEN** a user attempts to apply a warning recommendation nudge
- **THEN** the system rejects the operation because warning nudges are informational only

#### Scenario: Exclude already applied playbook
- **WHEN** a playbook is already applied to a bet's active hypothesis
- **THEN** the recommendation read model does not return another applyable nudge for that same playbook and hypothesis
