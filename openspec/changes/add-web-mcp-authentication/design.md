## Context

Betfolio currently runs as a single-user app with CSRF-protected web forms and an unauthenticated Streamable HTTP MCP endpoint. The Fly deployment proved that ChatGPT can reach `/mcp`, but that also means any caller that knows the URL can read or mutate the same SQLite-backed portfolio.

The target flow is:
1. The user registers and logs in through the Betfolio web app.
2. The web app shows a ChatGPT connection page with the user's MCP URL, issuer/resource metadata, scopes, and setup guidance.
3. ChatGPT connects to the remote MCP server and discovers OAuth metadata.
4. When authorization is required, ChatGPT runs OAuth authorization-code + PKCE against Betfolio.
5. Betfolio binds the authorization code and tokens to the currently logged-in Betfolio user.
6. MCP tools and resources execute only against that linked user's account.

OpenAI's Apps SDK auth documentation requires an OAuth 2.1/MCP authorization implementation with protected-resource metadata, authorization-server metadata, dynamic client registration, PKCE, `resource` audience binding, bearer tokens on MCP requests, and token verification on each request.

## Goals / Non-Goals

**Goals:**
- Add first-party web registration/login/logout using secure server-rendered forms.
- Scope private Betfolio data to a user account across web routes and MCP tools/resources.
- Add a Betfolio-hosted OAuth 2.1 authorization surface compatible with ChatGPT Apps SDK MCP auth.
- Make ChatGPT authorization explicitly user-bound by requiring an existing web login before approving OAuth.
- Keep public profile routes unauthenticated while preventing private data leakage.
- Keep the implementation modular so a future external identity provider can replace the first-party OAuth server.

**Non-Goals:**
- No organization/team accounts.
- No billing, subscriptions, or public app publishing workflow.
- No third-party social login in this change.
- No backward-compatible migration for current local/test data; existing SQLite data may be reset.
- No multi-Machine session persistence or high availability beyond the current single-Machine Fly test target.
- No mTLS enforcement in the app process; Fly terminates TLS before Python, so mTLS would require a different edge/proxy plan.

## Decisions

1. **Use Betfolio as the initial authorization server.**
   - Rationale: The required product flow starts with Betfolio web registration and must bind ChatGPT to that exact local account. A first-party OAuth server keeps the account mapping direct and avoids requiring an external tenant before the product shape settles.
   - Alternative considered: Auth0/Stytch/Okta. These are stronger production defaults and align with OpenAI's recommendation to prefer established identity providers, but they add tenant setup and user-model integration before the core Betfolio account boundary exists.
   - Follow-up path: Keep issuer/resource/token verification behind small modules so a later external IdP can own authorization while Betfolio keeps user mapping.

2. **Add explicit `users` ownership to private domain tables.**
   - Rationale: User-bound OAuth only matters if domain queries cannot cross accounts. The service layer should receive an authenticated user context and apply `user_id` filters when reading or mutating private rows.
   - Alternative considered: One database per user. That simplifies isolation but complicates deployment, migrations, OAuth token mapping, and public profile lookup.

3. **Keep web sessions cookie-based and separate from OAuth bearer tokens.**
   - Rationale: Browser sessions need CSRF-safe form workflows; MCP requests need bearer-token verification. Sharing one credential shape would blur threat models.
   - Alternative considered: Bearer tokens for web UI. That is awkward for server-rendered forms and less compatible with existing CSRF middleware.

4. **Use short-lived authorization codes with PKCE and audience-bound access tokens.**
   - Rationale: ChatGPT expects authorization code + PKCE and sends the `resource` parameter through authorization and token requests. Tokens must be minted for the Betfolio MCP resource and rejected elsewhere.
   - Alternative considered: Static API keys pasted into ChatGPT. OpenAI docs state ChatGPT does not present custom API keys for connector auth; this would also fail user-specific linking.

5. **Expose personalized connection parameters from an authenticated web page, not as secret per-user URLs.**
   - Rationale: ChatGPT can discover OAuth metadata from the public MCP URL and protected-resource metadata. The "personalized" part is the logged-in account that approves OAuth, plus the page showing the exact deployment URL, issuer, resource identifier, scopes, and current account identity for setup/debugging.
   - Alternative considered: Per-user MCP paths. They would leak identity in URLs and are unnecessary once OAuth binds tokens to users.

6. **Fail closed on MCP auth.**
   - Rationale: Private tools/resources must either receive a valid bearer token with issuer, audience, expiry, and scope checks or return `401`/MCP auth metadata that triggers ChatGPT linking. Anonymous MCP access is not kept for private Betfolio data.
   - Alternative considered: Optional auth for read-only tools. This is useful for public demos, but the aim is user-specific account access and write actions.

## Risks / Trade-offs

- **Custom OAuth bugs** -> Keep scope minimal, test discovery/DCR/PKCE/token verification end to end, and isolate auth modules for later IdP replacement.
- **Data loss during auth rollout** -> Treat this as an intentional pre-production reset, document it clearly, and require backup/export only if someone wants to preserve local experiments manually.
- **ChatGPT OAuth compatibility drift** -> Follow OpenAI Apps SDK/MCP auth requirements, test with MCP Inspector Auth, and document required metadata fields.
- **Session confusion between web and MCP** -> Require web login at authorization time and display the account being connected before consent.
- **Bearer token leakage** -> Store only hashed refresh/token identifiers where possible, use short access-token expiry, sign tokens with deployment secrets, and support revocation.
- **Fly single-Machine limitation** -> Keep `min_machines_running = 1` for test deployments; defer multi-Machine shared session/token stores until needed.

## Rollout Plan

1. Add auth tables, user-owned schema shape, and settings in one schema revision.
2. Reset or replace the current development/test SQLite database if it contains incompatible pre-auth data.
3. Add service-layer user context and update private queries/mutations to require it.
4. Gate web private routes behind login while keeping public portfolio routes anonymous.
5. Add OAuth metadata, dynamic client registration, authorization, token, and revocation/introspection support needed for ChatGPT.
6. Require OAuth bearer tokens for `/mcp`, returning protected-resource challenges when missing or invalid.
7. Deploy behind HTTPS, configure stable signing/session secrets, register through the web UI, connect ChatGPT, and verify each MCP tool/resource returns only that user's data.

Rollback: restore the prior deployment image and, if needed, recreate the SQLite database from a manual backup. No automated downgrade migration is required for this pre-production change.

## Open Questions

- Exact password policy: minimal solo-user policy versus stronger configurable requirements.
- Whether refresh tokens are required for ChatGPT's current connector behavior or whether short-lived access tokens plus reauthorization are enough for the first pass.
- Whether to add read-only public/demo MCP tools later with `noauth` security schemes; this change treats private Betfolio MCP access as auth-required.
