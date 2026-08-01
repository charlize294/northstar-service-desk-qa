# QAFusion Postman and Newman suite

This suite exercises the local demo API as a single stateful flow. It uses only the fictional `@qafusion.demo` users and the documented demo password. No production secret belongs in either JSON file.

## Start the API

From the repository root, initialize/reset the targeted demo records and start the app:

```powershell
.\.venv\Scripts\python.exe -m scripts.reset_demo --yes
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

On macOS/Linux, use `.venv/bin/python` in the same commands. If another local port is used, override `baseUrl` in Postman or with Newman's `--env-var baseUrl=http://127.0.0.1:PORT`.

## Run the REST suite

Import `QAFusion.postman_collection.json` and `local.postman_environment.json`, select the **QAFusion local demo** environment, and run the collection in order. The flow checks:

1. service health;
2. customer authentication and ticket creation;
3. agent authentication, admin-authorized assignment to that agent, and the agent's status update;
4. combined status/priority/search filtering;
5. invalid-password authentication; and
6. forbidden customer access to the admin user endpoint.

The scripts chain `customerToken`, `agentToken`, `adminToken`, `agentId`, and `ticketId`. QAFusion permits only an administrator to assign a ticket, while the agent is authorized to update its status, so the suite exercises both boundaries. Ticket titles receive a per-run search marker, which prevents assertions from selecting an older ticket. Every response checks the expected status, relevant body/schema fields, and a response-time threshold.

Run without a global Newman installation:

```powershell
npx --yes newman@6 run postman/QAFusion.postman_collection.json -e postman/local.postman_environment.json --reporters cli
```

The default response-time threshold is **2,000 ms per local request**. It is intentionally generous enough for a developer machine and cold SQLite startup, while still identifying hangs or major regressions. It is a portfolio smoke threshold, not an external-service SLA. Override it with `--env-var responseTimeThresholdMs=3000` when diagnosing a slower local environment; record any override with the result.

For a generated HTML report, use a temporary npm package context (still no global install):

```powershell
npx --yes --package newman@6 --package newman-reporter-htmlextra@1.23.1 newman run postman/QAFusion.postman_collection.json -e postman/local.postman_environment.json --reporters cli,htmlextra --reporter-htmlextra-export postman/results/qafusion-newman.html
```

Create `postman/results` first if needed. Keep generated reports out of source control if they contain local paths or runtime tokens.

## WebSocket subscription (Postman desktop)

Newman 6 does not execute WebSocket requests. The REST runner therefore contains no `ws://` request: silently skipping or pretending to test the subscription would give a false result. `QAFusion.websocket.postman_collection.json` is a separate, valid Postman v2.1 reference asset and is never passed to Newman.

To observe the real subscription in Postman desktop:

1. Run **Agent authentication** in the REST collection with the local environment selected; this writes `agentToken` into that environment.
2. Choose **New > WebSocket** and enter `ws://127.0.0.1:8000/ws/tickets?token={{agentToken}}`. The separate collection stores the same URL template for copying/versioning; v2.1 imports may display it as an HTTP request because the portable collection schema has no WebSocket request type.
3. Connect. No initial message is expected.
4. Run **Update ticket status** in the REST collection (change the body to `resolved` if the normal ordered run already set `in_progress`).
5. Confirm a message shaped like `{"event":"ticket.updated","ticket_id":4,"status":"resolved","updated_by":"agent@qafusion.demo","occurred_at":"..."}` arrives.
6. Disconnect. An invalid token should be closed by the server with code `4401`.

This is a manual WebSocket check, not Newman execution.

## Data and reset notes

Each complete REST run creates one customer-owned ticket; the forbidden-admin request creates nothing. Repeated runs are safe for assertions because ticket IDs and markers are captured at runtime, but they intentionally leave demo data for inspection. Reset only the known fictional demo identities and their data with:

```powershell
.\.venv\Scripts\python.exe -m scripts.reset_demo --yes
```

The `--yes` flag is explicit because the reset deletes and recreates the QAFusion demo records. Do not point this suite at a shared or production database. Tokens written into the selected Postman environment are short-lived local demo tokens; clear the environment's current values before exporting it.
