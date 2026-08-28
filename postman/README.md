# Northstar Internal Services Postman and Newman suite

This suite exercises the fictional Northstar Internal Services API locally as a single stateful flow. It uses only the fictional `@qafusion.demo` users and the documented demo password. `QAFusion` is retained in asset file names and the environment label as a technical namespace; the health-service identifier is Northstar Internal Services. It is not an employer or customer name. No production secret belongs in either JSON file.

## Start the API

From the repository root, initialize/reset the targeted demo records and start the app:

```powershell
Copy-Item .env.example .env
$secret = .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
(Get-Content .env) -replace '^SECRET_KEY=.*$', "SECRET_KEY=$secret" | Set-Content .env
.\.venv\Scripts\python.exe -m scripts.reset_demo --yes
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

On a fresh clone, copying `.env.example` and replacing its `SECRET_KEY` placeholder is required before reset or startup; keep `.env` local and never export that key with Postman assets. On macOS/Linux, use `.venv/bin/python`, `cp .env.example .env`, and the equivalent shell assignment. If another local port is used, override `baseUrl` in Postman or with Newman's `--env-var baseUrl=http://127.0.0.1:PORT`.

## Run the REST suite

Import `QAFusion.postman_collection.json` and `local.postman_environment.json`, select the **QAFusion local demo** environment, and run the collection in order. The flow checks:

1. service health;
2. customer authentication and ticket creation;
3. agent authentication, admin-authorized assignment to that agent, and the agent's status update;
4. combined status/priority/service-area/search filtering;
5. invalid-password authentication; and
6. forbidden customer access to the admin user endpoint.

The create request sends the valid service area `workplace_technology`; the final list request applies the same service area and verifies every returned record matches it. The scripts chain `customerToken`, `agentToken`, `adminToken`, `agentId`, and `ticketId`. The Northstar API permits only an administrator to assign a request, while the agent is authorized to update its status, so the suite exercises both boundaries. Ticket titles receive a per-run search marker, which prevents assertions from selecting an older request. Every response checks the expected status, relevant body/schema fields, and a response-time threshold.

The JSON contract continues to call the low/medium/high field `priority`; `priority` maps directly to **Business impact** in the Northstar UI. This is a naming translation, not a second field. Collection item names and variables such as `ticketId` retain the technical `ticket` namespace because they exercise the existing API contract; users create and update requests. The UI's separate 4/8/16-hour Demo target is deterministic portfolio data and not an SLA; the REST collection does not present it as a service promise.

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

1. With the local environment selected, run the REST collection in order through **Agent authentication**. This includes **Customer authentication** and **Create customer ticket**, so a freshly imported environment receives both `ticketId` and `agentToken` before the update.
2. In a browser, sign in as the demo agent at the selected environment's `baseUrl` with `/login` appended. In the browser developer tools, open the cookies for that same `baseUrl` host and port, copy the `qafusion_session` value, and save it as `sessionCookie` in the selected Postman environment. Treat this short-lived value as a secret and do not export it.
3. Choose **New > WebSocket**. Start with the selected environment's `baseUrl`, change only its scheme from `http` to `ws` (for example, `http://HOST:PORT` becomes `ws://HOST:PORT`), and append `/ws/tickets`. Add `Cookie: qafusion_session={{sessionCookie}}` and `Origin: {{baseUrl}}` before connecting. The separate collection stores the URL template as `{{wsBaseUrl}}/ws/tickets`; set `wsBaseUrl` to the same host and port as `baseUrl`, with the scheme changed from `http` to `ws`, before copying/versioning. This explicit pairing keeps WebSocket checks aligned when `baseUrl` is overridden. v2.1 imports may display it as an HTTP request because the portable collection schema has no WebSocket request type.
4. Connect. No initial message is expected.
5. Run **Update ticket status** in the REST collection. On the fresh path above, leave its default `in_progress` body unchanged; when deliberately testing another valid update, note the value sent.
6. Confirm the message has `event` set to `ticket.updated`, `ticket_id` equal to the captured collection value, `updated_by` set to `agent@qafusion.demo`, and an `occurred_at` timestamp. Its status matches the value sent; the default fresh path is `in_progress`.
7. Disconnect. A missing or invalid session cookie is closed with code `4401`; a missing or mismatched Origin is closed with code `4403`.

This is a manual WebSocket check, not Newman execution.

## Data and reset notes

Each complete REST run creates one customer-owned ticket; the forbidden-admin request creates nothing. Repeated runs are safe for assertions because ticket IDs and markers are captured at runtime, but they intentionally leave demo data for inspection. Reset only the known fictional demo identities and their data with:

```powershell
.\.venv\Scripts\python.exe -m scripts.reset_demo --yes
```

The `--yes` flag is explicit because the reset deletes and recreates the known fictional demo records. Do not point this suite at a shared or production database. Tokens written into the selected Postman environment are short-lived local demo tokens; clear the environment's current values before exporting it.
