# Sample Defects

These are **fictional, reproducible portfolio examples**. They are not assertions that the current repository has live defects or that any real organization, customer, or employer was involved.

## QF-SD-001 — Customer ticket search exposes another customer’s record

- **Environment:** Fictional staging build, SQLite demo data, Chrome 126.
- **Steps:** 1. Sign in as `customer@qafusion.demo`. 2. Create ticket “Printer jam”. 3. Sign out. 4. Sign in as a second fictional customer. 5. Search for “Printer jam”.
- **Expected:** The second customer sees no ticket owned by the first customer.
- **Actual:** The first customer’s title and status appear in the result list.
- **Severity / priority:** Critical / P0.
- **Evidence:** Fictional HAR excerpt and screenshot would show the second customer token receiving another owner’s ticket ID.
- **Recommendation:** Enforce owner filtering in the service query, add an API authorization regression test, and verify the UI never renders records returned outside that scope.

## QF-SD-002 — Status update does not produce a WebSocket notification after reconnect

- **Environment:** Fictional local Compose run with Redis, Chromium, agent subscription.
- **Steps:** 1. Sign in as the fictional agent and open the ticket queue. 2. Briefly disable network access. 3. Restore access. 4. Update an assigned ticket through the API.
- **Expected:** The reconnected agent receives one `ticket.updated` event and the UI refreshes.
- **Actual:** The API returns success, but the open queue remains stale until manual reload.
- **Severity / priority:** Major / P1.
- **Evidence:** Fictional Playwright trace plus WebSocket frames: update response present, reconnect present, event absent.
- **Recommendation:** Define reconnection/subscription behavior, emit an observable reconnect state, and add a deterministic WebSocket/UI regression test before retry logic is introduced.

## QF-SD-003 — Mobile filter control loses visible focus after validation error

- **Environment:** Fictional mobile viewport (390 × 844), Chromium, keyboard navigation.
- **Steps:** 1. Open ticket queue. 2. Tab to the filter controls. 3. Submit an invalid filter value. 4. Continue tabbing after the validation message.
- **Expected:** Focus remains visible, the error is announced, and controls retain a 44px target.
- **Actual:** Focus outline blends into the background on the status selector.
- **Severity / priority:** Moderate / P2.
- **Evidence:** Fictional screenshot and accessibility-tree capture at 390px width.
- **Recommendation:** Restore a contrast-compliant `:focus-visible` rule, add the narrow viewport accessibility assertion, and include keyboard regression evidence in CI artifacts.
