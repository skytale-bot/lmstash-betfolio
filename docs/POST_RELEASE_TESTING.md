---
read_when: After each Betfolio deployment, auth change, MCP change, or Fly config change.
---

# Post-Release Testing

## Goal

Prove the deployed version is healthy, private data stays scoped to one user, and
ChatGPT-compatible OAuth still works.

## HTTP Health

```bash
curl -fsS https://betfolio-test.fly.dev/healthz
curl -fsS -I https://betfolio-test.fly.dev/today
curl -fsS https://betfolio-test.fly.dev/.well-known/oauth-protected-resource
curl -fsS https://betfolio-test.fly.dev/.well-known/oauth-authorization-server
```

Pass criteria:

- health check returns `ok`.
- anonymous `/today` redirects to login.
- metadata endpoints return JSON and point at the deployed HTTPS origin.

## Browser Web Flow

1. Open `https://betfolio-test.fly.dev/register`.
2. Register a test user.
3. Confirm `/chatgpt/connect` shows the current account email.
4. Create a test bet.
5. Log out.
6. Confirm `/today` redirects to login.
7. Log back in and confirm the test bet is visible.

Pass criteria:

- CSRF-protected forms submit successfully from the browser.
- anonymous private routes do not render private data.
- the ChatGPT connection page shows MCP URL, issuer, resource, scopes, and
  account identity.

## OAuth And MCP Inspector

Use MCP Inspector against:

```text
https://betfolio-test.fly.dev/mcp
```

Test:

1. Start OAuth linking from Inspector.
2. Complete the authorization-code + PKCE flow.
3. Read `betfolio://today`.
4. Call `create_bet`.
5. Read `betfolio://bets`.
6. Revoke the client from `/account`.
7. Confirm the old token no longer reads MCP resources.

Pass criteria:

- missing token returns `401` with `WWW-Authenticate`.
- token exchange requires `resource=https://betfolio-test.fly.dev/mcp`.
- valid tokens expose only the linked user's records.
- revoked tokens fail before domain services execute.

## ChatGPT Developer Mode

1. Create or update the connector with `https://betfolio-test.fly.dev/mcp`.
2. Confirm ChatGPT discovers OAuth metadata.
3. Link using the test Betfolio account.
4. Ask ChatGPT to list today's Betfolio queue.
5. Ask ChatGPT to create a test bet.
6. Confirm the new bet appears in the web UI for the same account.
7. Confirm the authorization screen shows a ChatGPT redirect origin before approval.

Pass criteria:

- ChatGPT starts the OAuth flow without manual token entry.
- ChatGPT sends bearer tokens on MCP calls.
- write tools require the `betfolio.write` scope.
- web and ChatGPT actions resolve to the same Betfolio user.

## Release Stability

Check logs after smoke and browser tests:

```bash
fly checks list --app betfolio-test
fly logs --app betfolio-test
```

Pass criteria:

- checks stay green.
- no repeated 500s.
- no database startup error.
- no unexpected auth bypass or token verification error.

## Cleanup

Archive or delete only test records created during verification. Do not delete
the Fly volume unless explicitly retiring the environment.
