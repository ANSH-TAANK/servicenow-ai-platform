# ServiceNow AI ITSM Platform 0.7
Independent local API workspace for Ansh Taank's ServiceNow AI ITSM Platform. No affiliation with ServiceNow.

## Run from the repository root

Start the [FastAPI backend](../README.md#getting-started) first. Use Node.js 20 or newer in a second terminal. No npm install is required.

    node frontend/server.mjs

Open [the local workspace](http://127.0.0.1:5177). On Windows you can also double-click `frontend/START.cmd`. Stop an existing standalone workspace on the same port first. Press Ctrl+C in the UI terminal to stop it.

To use other ports, run these commands in PowerShell from the repository root.

    $env:BACKEND_URL = "http://127.0.0.1:8080"
    $env:UI_PORT = "5174"
    node frontend/server.mjs

Open the printed URL. Refresh the specification after restarting the backend. If discovery fails, check the API address and that /openapi.json is enabled.

## What changes
Starting the UI loads local assets and requests the API schema. No project edits, .env access, database migrations, package installs or PDI imports. The bridge listens on loopback only. Use a trusted development backend on your own computer. Never expose the bridge via a tunnel.

Requests are live. Signing in creates a real session. The operation runner asks for confirmation before writes. Requests may change records, send emails or incur provider costs. Removing this UI cannot undo them. Prefer test data. Keep credentials out of screenshots and avoid sharing raw responses. Session tokens stay in tab memory. Reloading clears UI state but does not revoke backend tokens.

## Coverage
Navigation and forms depend on FastAPI's published OpenAPI operations. Counts describe endpoints and this tab's activity. Native PDI pages and undisclosed routes are outside this workspace. Use the documented OAuth password flow where available or supply a bearer token. Complex unions, custom serialization, cookies, streaming and binary payloads may require a separate client.

Run `node --test frontend/test.mjs` for isolated checks. Browser flows and included previews use a mock API. Live instance compatibility has not been verified. Bundled font and icons have licenses alongside this file.

## Public domain and deployment
This package is local development only. Owning a domain does not make the loopback API reachable safely from the internet. A public deployment needs a separate architecture review, HTTPS, authenticated backend access, secret handling, access control, and a review of callback exposure. Do not expose the supplied bridge publicly or forward its port.

## What's new in v0.7

- Sign in once. Account loads the current user from the discovered auth/me endpoint. Sign out calls the backend logout endpoint. If the server is offline, clearing the local session only removes data from this tab.
- Account → Developer tools lets you reveal or copy each token separately. Treat clipboard contents as credentials. Refresh session uses the current refresh token and stores the rotated credentials.
- After a session-authenticated request returns HTTP 401, the workspace attempts one refresh when available. It retries reads once. Review writes manually before resubmitting. A permissions error (403) does not trigger a login loop.
- Tools → Request history opens saved JSON responses without repeating the request. Search by name, route or status and filter by outcome. History is limited to 50 entries and 65,536 characters per preview. Plain-text bodies, request headers and request payloads are omitted. Known secret fields are masked. Free text and personal data can still be sensitive.
- Tools → API explorer supports search and HTTP method filtering. Authentication follows OpenAPI and known platform routes. Check the Bearer option here for manual testing. Developer callbacks require explicit enablement and a webhook key. Use these only with authorized test data.
- Tools → Settings → Reload OpenAPI refreshes the operation count without reloading the browser.

## Quick acceptance check

1. Reload OpenAPI, filter API explorer to GET and search health. Check the root and versioned paths.
2. Sign in, check the profile and refresh the session. Run the current-user operation. Confirm it still returns your profile.
3. Open the response in Request history. Check the copy action with non-sensitive test data only.
4. Sign out. Verify that the header says Sign in and the history is empty. Stop the UI with Ctrl+C.


## Screenshots

These examples use simulated API responses.

[Home](preview/home.png) · [Account](preview/account.png) · [Incident form](preview/incident.png) · [Tablet](preview/tablet.png) · [Phone](preview/mobile.png)

### API explorer

Filter by method and path. The explorer allows explicit unauthenticated requests for testing. The backend enforces permissions.

![Health endpoints filtered by GET](preview/explorer.png)

### Request history

Expand a row to inspect its saved response without sending another request.

![Request history with an expanded example response](preview/history.png)
