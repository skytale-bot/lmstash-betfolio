## 1. Data Model And Configuration

- [x] 1.1 Add auth runtime settings for public base URL, OAuth issuer/resource, session signing, token signing, token lifetimes, and OAuth scopes.
- [x] 1.2 Add SQLite tables for users, password credentials, web sessions, OAuth clients, authorization codes, token grants, and token revocations.
- [x] 1.3 Add ownership columns and indexes for private domain tables that contain user-specific data.
- [x] 1.4 Implement a pre-production schema reset path or clear startup error for incompatible pre-auth SQLite databases.
- [x] 1.5 Add database tests for auth tables, ownership constraints, and empty fresh-database initialization.

## 2. Auth Services

- [x] 2.1 Create password hashing and verification helpers using a maintained password hashing library.
- [x] 2.2 Implement user registration, duplicate email validation, login credential validation, and logout/session invalidation services.
- [x] 2.3 Implement signed or stored web session creation, lookup, expiry, rotation, and secure cookie helpers.
- [x] 2.4 Implement OAuth client registration storage and validation for ChatGPT dynamic client registration.
- [x] 2.5 Implement authorization code creation, PKCE S256 verification, resource binding, token issuance, token verification, and revocation.
- [x] 2.6 Add unit tests for registration, login, sessions, DCR, PKCE, token verification, audience/resource checks, expiry, scope checks, and revocation.

## 3. User-Scoped Domain Services

- [x] 3.1 Add an authenticated user context to `BetfolioService` construction or method calls.
- [x] 3.2 Update bet, hypothesis, ledger, playbook, recommendation, asset, build-session, build-log, and profile queries to filter by user ownership.
- [x] 3.3 Update all private mutations to write the authenticated user's ownership fields.
- [x] 3.4 Preserve global seeded playbooks while scoping user-created playbooks and applications to the authenticated user.
- [x] 3.5 Keep public profile read models anonymous but bounded by the profile owner's public visibility settings.
- [x] 3.6 Add cross-user isolation regression tests for private reads, private mutations, public routes, and default seeded data.

## 4. Web Authentication UI

- [x] 4.1 Add registration, login, logout, account, and ChatGPT connection routes with CSRF-protected forms.
- [x] 4.2 Add Jinja templates and navigation states for auth pages while keeping the command-center UI compact.
- [x] 4.3 Add middleware or route guards that redirect anonymous users from private web routes to login.
- [x] 4.4 Show personalized ChatGPT connection parameters after registration and from account settings.
- [x] 4.5 Add web tests for registration, login, logout, private route redirects, CSRF behavior, connection page parameters, and anonymous public-profile access.

## 5. OAuth And MCP Integration

- [x] 5.1 Add protected-resource metadata and OAuth authorization-server metadata endpoints.
- [x] 5.2 Add dynamic client registration, authorization, token, and revocation endpoints compatible with ChatGPT OAuth 2.1 + PKCE.
- [x] 5.3 Add bearer-token authentication around `/mcp` that returns `WWW-Authenticate` protected-resource challenges when missing or invalid.
- [x] 5.4 Resolve the OAuth token to a Betfolio user context for every MCP tool and resource call.
- [x] 5.5 Add OAuth/security metadata to MCP tools where FastMCP supports per-tool security schemes.
- [x] 5.6 Add MCP tests for missing token, invalid token, valid user-scoped reads, valid user-scoped writes, cross-user rejection, and ChatGPT-style auth challenge metadata.

## 6. Deployment And Documentation

- [x] 6.1 Update Fly and container documentation for required auth/OAuth secrets, public base URL settings, and pre-production data reset expectations.
- [x] 6.2 Update README with the new web registration-first ChatGPT connection flow.
- [x] 6.3 Add a local OAuth/MCP Inspector testing runbook covering registration, OAuth linking, token refresh/revocation, and ChatGPT setup.
- [x] 6.4 Review OpenAI Apps SDK auth documentation against the implemented endpoints before handoff.

## 7. Verification

- [x] 7.1 Run `uv run ruff format --check .`.
- [x] 7.2 Run `uv run ruff check .`.
- [x] 7.3 Run `uv run mypy src tests`.
- [x] 7.4 Run `uv run pytest`.
- [x] 7.5 Run `uv run openspec validate add-web-mcp-authentication`.
- [x] 7.6 Verify with MCP Inspector Auth and ChatGPT Developer mode against the deployed HTTPS endpoint.
