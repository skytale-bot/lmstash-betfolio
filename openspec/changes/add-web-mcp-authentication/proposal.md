## Why

Betfolio is now reachable from ChatGPT over a public MCP endpoint, but the current app has no account boundary. To use real portfolio data safely, web access and ChatGPT MCP access must both resolve to the same registered Betfolio user instead of a shared anonymous database.

## What Changes

- Add first-party web registration, login, logout, and authenticated sessions for the Betfolio web command center.
- Add per-user persistence boundaries so private bets, evidence, playbooks, assets, profile settings, and MCP reads/writes are scoped to the authenticated user.
- Add an OAuth 2.1 authorization-server surface for ChatGPT MCP linking after the user has registered in the web app.
- Add personalized OAuth parameters shown in the web UI so a registered user can configure/link the correct Betfolio account from ChatGPT.
- Protect the MCP endpoint with bearer-token verification, resource metadata, OAuth discovery metadata, dynamic client registration support, PKCE authorization code flow, and `resource` audience binding.
- Keep public portfolio routes available without login where the existing public visibility model allows it.
- Allow the auth rollout to reset or overwrite existing local/test SQLite data; no compatibility migration is required because Betfolio has not reached production.
- Defer third-party identity providers, billing, organization/team accounts, and multi-Machine high availability.

## Capabilities

### New Capabilities
- `user-authentication`: Web accounts, sessions, OAuth authorization, token issuance, and user-scoped access control for Betfolio data.

### Modified Capabilities
- `mcp-chatgpt-app`: MCP requests must authenticate through ChatGPT OAuth and execute only against the linked Betfolio user account.
- `web-command-center`: Private web routes must require a logged-in user, and registration must surface the user's ChatGPT OAuth connection parameters.

## Impact

- Affected code: `src/betfolio/app.py`, `src/betfolio/config.py`, `src/betfolio/db.py`, shared domain services, MCP tool/resource registration modules, web route modules, templates, and tests.
- Affected APIs: `/mcp`, OAuth well-known metadata, authorization, token, dynamic client registration, login, registration, logout, and account/settings routes.
- Data model impact: users, credentials/session records, OAuth clients, authorization codes, access/refresh tokens or token records, and user ownership columns for private domain tables.
- Security impact: password hashing, secure cookies, CSRF-preserving form flows, bearer token verification, scope checks, audience checks, and replacement of single-user assumptions with user-scoped queries.
- Deployment impact: new secrets for cookie/session signing and OAuth token signing/encryption; HTTPS remains required for ChatGPT OAuth.
- Data compatibility impact: existing development/test SQLite data may be discarded or rebuilt during implementation.
