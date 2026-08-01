# QAFusion JMeter local baseline

`qafusion-baseline.jmx` is a small, repeatable local portfolio baseline. Ten virtual users ramp up over ten seconds and perform two iterations each. Every iteration authenticates the fictional customer, creates a high-priority ticket with a UUID marker, and finds that ticket with status/priority/search filters.

This is a **local portfolio baseline**, not a capacity test, production load model, or evidence of production scalability.

## Prerequisites

- Apache JMeter 5.6.3 (or a compatible JMeter 5.6.x) available as `jmeter`/`jmeter.bat`.
- A supported Java runtime; Java 17 is a sensible local default.
- The QAFusion app running with its seeded fictional demo customer.

From the repository root:

```powershell
.\.venv\Scripts\python.exe -m scripts.reset_demo --yes
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Use `.venv/bin/python` instead on macOS/Linux.

## Non-GUI execution and HTML report

JMeter load runs must use non-GUI mode. Create a new, empty result location for each run; JMeter refuses to generate an HTML report into a populated directory.

```powershell
New-Item -ItemType Directory -Force performance/results/run-001 | Out-Null
jmeter.bat -n -t performance/qafusion-baseline.jmx -Jprotocol=http -Jhost=127.0.0.1 -Jport=8000 -l performance/results/run-001/qafusion.jtl -e -o performance/results/run-001/html
```

On macOS/Linux, use `jmeter` instead of `jmeter.bat`. Open `performance/results/run-001/html/index.html` for the generated HTML report. The plan defaults to the same protocol, host, and port, so the `-J` arguments are shown mainly to make overrides explicit. Optional fictional credential overrides are `-Jcustomer_email=customer@qafusion.demo` and `-Jcustomer_password=Demo123!`; do not place real credentials in shell history or reports.

The request defaults apply a 5-second connection timeout and 10-second response timeout. There are deliberately no GUI result listeners in the JMX because listeners can distort a load run; the CLI `.jtl` and generated dashboard are the result sources.

## Local success thresholds

For the default app and SQLite setup on a development machine, the initial portfolio baseline is:

- **0% error rate**, including all status/body response assertions;
- **p95 response time below 1,000 ms** for each of the three samplers; and
- **maximum response time below 2,000 ms** unless a cold local startup is explicitly recorded.

These thresholds detect regressions in this fixed, light local scenario. They are not a capacity or production claim. Record the machine, database, application revision, JMeter version, and any `-J` overrides when comparing results; establish a new reviewed baseline rather than weakening a threshold to make a run pass.

## Metrics to inspect

In the HTML report, review the error rate and assertion failure messages first. Then inspect response-time percentiles (median, p90, p95, p99, and max), throughput, active threads over time, latency versus connect time, and response sizes. Compare the authentication, ticket-creation, and filtered-search transactions separately: an aggregate alone can hide a slow write or query.

If errors occur, inspect the `.jtl` response code/message and `jmeter.log` before changing load or thresholds. A `TOKEN_NOT_FOUND` or `TICKET_NOT_FOUND` variable means the preceding response did not match its JSON extractor and should be diagnosed at that sampler.

## Test data and cleanup

The plan uses the one seeded fictional customer. Each run creates 20 tickets (10 users × 2 loops), and UUID search markers avoid cross-thread selection even when older load tickets remain. It does not delete data while threads are running, because cleanup traffic would change the measured workflow.

After retaining any evidence you need, reset only the known QAFusion demo identities, tickets, and audit records:

```powershell
.\.venv\Scripts\python.exe -m scripts.reset_demo --yes
```

The explicit `--yes` acknowledges that demo records are replaced. Use a disposable local database, never a shared or production target. Result files can also contain request/response metadata; review them before sharing and keep generated `.jtl`, HTML report, and log output out of source control.
