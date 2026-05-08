## ADDED Requirements

### Requirement: Web users can register and sign in
The system SHALL provide first-party account registration, login, logout, and authenticated web sessions for private Betfolio use.

#### Scenario: Register new account
- **WHEN** a visitor submits a valid email, display name, and password on the registration page
- **THEN** the system creates a user account, starts an authenticated web session, and redirects to the private command center

#### Scenario: Reject duplicate registration
- **WHEN** a visitor submits a registration form with an email already assigned to an existing account
- **THEN** the system rejects the registration without revealing private account data or creating another user

#### Scenario: Login with valid credentials
- **WHEN** a registered user submits valid credentials on the login page
- **THEN** the system starts an authenticated web session and redirects to the private command center

#### Scenario: Reject invalid login
- **WHEN** a visitor submits invalid credentials on the login page
- **THEN** the system denies access and shows a generic authentication error

#### Scenario: Logout clears session
- **WHEN** an authenticated user logs out
- **THEN** the system invalidates the web session and prevents later private route access with that session cookie

### Requirement: Private data is scoped to the authenticated user
The system SHALL associate private Betfolio records with a user and MUST restrict private reads and writes to the authenticated user's records.

#### Scenario: User sees only own private bets
- **WHEN** a logged-in user opens the private bets board
- **THEN** the system lists only bets owned by that user

#### Scenario: User cannot mutate another user's bet
- **WHEN** a logged-in user submits a private update for a bet owned by another user
- **THEN** the system rejects the operation without mutating the other user's data

#### Scenario: Fresh authenticated database starts empty
- **WHEN** the authentication schema initializes for a new or reset database
- **THEN** the system starts with no private user data until a user registers and creates records

#### Scenario: Public routes remain bounded by public visibility
- **WHEN** an anonymous visitor opens a public portfolio route
- **THEN** the system returns only records allowed by the public visibility model and never exposes private records for any user

### Requirement: Registered users receive ChatGPT OAuth connection parameters
The system SHALL provide an authenticated web page that displays the current user's ChatGPT connection parameters and account identity.

#### Scenario: View ChatGPT connection page
- **WHEN** a logged-in user opens the ChatGPT connection page
- **THEN** the page shows the MCP server URL, protected resource identifier, issuer URL, requested scopes, and the Betfolio account that ChatGPT will link to

#### Scenario: Anonymous user cannot view personalized parameters
- **WHEN** an anonymous visitor opens the ChatGPT connection page
- **THEN** the system redirects to login before showing account-specific connection guidance

#### Scenario: Parameters match deployment settings
- **WHEN** the ChatGPT connection page renders
- **THEN** the MCP URL, resource identifier, issuer, and scopes match the OAuth metadata served by the application

### Requirement: OAuth metadata supports ChatGPT discovery
The system SHALL expose MCP protected-resource metadata and OAuth authorization-server metadata compatible with ChatGPT's MCP authorization flow.

#### Scenario: Protected resource metadata is available
- **WHEN** ChatGPT requests the protected-resource metadata endpoint
- **THEN** the system returns the canonical MCP resource identifier, authorization server issuer, and supported scopes

#### Scenario: OAuth server metadata is available
- **WHEN** ChatGPT requests OAuth authorization-server metadata
- **THEN** the system returns authorization, token, registration, and supported PKCE method information

#### Scenario: Unauthenticated MCP request returns discovery challenge
- **WHEN** an MCP request is missing a valid bearer token
- **THEN** the system returns an authentication challenge that points to the protected-resource metadata URL

### Requirement: OAuth flow binds ChatGPT to the logged-in Betfolio user
The system SHALL implement OAuth authorization-code flow with PKCE so ChatGPT receives tokens for the Betfolio user who approves authorization in the web app.

#### Scenario: Dynamic client registration succeeds
- **WHEN** ChatGPT registers a client with a valid redirect URI and metadata
- **THEN** the system stores the OAuth client and returns a client identifier usable for authorization

#### Scenario: Dynamic client registration rejects untrusted redirect hosts
- **WHEN** a client registers with a non-ChatGPT, non-local redirect URI
- **THEN** the system rejects the client metadata

#### Scenario: Authorization requires web login
- **WHEN** ChatGPT starts authorization and no Betfolio web session is active
- **THEN** the system prompts the user to log in before consent can continue

#### Scenario: Authorization consent creates code for current user
- **WHEN** a logged-in user approves a valid ChatGPT authorization request
- **THEN** the system creates a short-lived authorization code bound to that user, client, redirect URI, scope, resource, and PKCE challenge

#### Scenario: Authorization rejects client scope escalation
- **WHEN** a client requests scopes beyond its registered scope set
- **THEN** the system rejects the authorization request

#### Scenario: Token exchange enforces PKCE
- **WHEN** ChatGPT exchanges an authorization code with the correct code verifier
- **THEN** the system issues an access token bound to the approving user, OAuth client, scopes, issuer, audience/resource, and expiry

#### Scenario: Token exchange rejects invalid resource
- **WHEN** ChatGPT exchanges an authorization code with a missing or unexpected resource parameter
- **THEN** the system rejects the exchange and does not issue a token

### Requirement: MCP bearer tokens are verified on every request
The system SHALL verify OAuth bearer tokens before executing user-specific MCP resources or tools.

#### Scenario: Valid token resolves user context
- **WHEN** an MCP request includes a valid unexpired access token with expected issuer, audience/resource, and scope
- **THEN** the system resolves the linked Betfolio user and executes the request using that user context

#### Scenario: Expired token is rejected
- **WHEN** an MCP request includes an expired access token
- **THEN** the system rejects the request and returns an authentication challenge so ChatGPT can reauthorize

#### Scenario: Wrong audience token is rejected
- **WHEN** an MCP request includes a token not minted for the Betfolio MCP resource
- **THEN** the system rejects the request before any domain service executes

#### Scenario: Missing scope is rejected
- **WHEN** an MCP request includes a valid token that lacks the scope required for the requested capability
- **THEN** the system rejects the request with an insufficient-scope challenge

### Requirement: Users can revoke ChatGPT access
The system SHALL let a logged-in user revoke ChatGPT OAuth clients or tokens linked to their account.

#### Scenario: Revoke ChatGPT connection
- **WHEN** a logged-in user revokes a ChatGPT connection from account settings
- **THEN** the system invalidates the stored token grants for that user and client

#### Scenario: Revoked token cannot access MCP
- **WHEN** an MCP request uses a token from a revoked grant
- **THEN** the system rejects the request before any private data is read or written
