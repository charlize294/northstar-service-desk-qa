# Northstar Internal Services JMeter local baseline

`qafusion-baseline.jmx` is a small, repeatable local portfolio baseline for Northstar Internal Services. Ten virtual users ramp up over ten seconds and perform two iterations each. Every iteration authenticates the fictional customer, creates a request with high Business impact and a UUID marker, and finds that request with status/priority/search filters. The filename, `@qafusion.demo` account, API `ticket` resources, and `priority` query parameter are retained technical compatibility namespaces; product language uses requests and Business impact.

This is a **local portfolio baseline**, not a capacity test, production load model, or evidence of production scalability.

## Prerequisites

- Apache JMeter 5.6.3 (or a compatible JMeter 5.6.x) available as `jmeter`/`jmeter.bat`.
- A supported Java runtime; Java 17 is a sensible local default.
- The Northstar Internal Services app running with its seeded fictional customer.

On a fresh Windows clone, create the virtual environment and install the
application plus test dependencies before using its Python executable:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -e '.[test]'
```

On macOS/Linux, use the equivalent bootstrap before the commands below:

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -e '.[test]'
```

### Windows PowerShell

From the repository root, after that bootstrap:

```powershell
Copy-Item .env.example .env
$secret = .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
(Get-Content .env) -replace '^SECRET_KEY=.*$', "SECRET_KEY=$secret" | Set-Content .env
.\.venv\Scripts\python.exe -m scripts.reset_demo --yes
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### macOS/Linux (POSIX shell)

From the repository root, after the POSIX bootstrap above:

```sh
cp .env.example .env
secret="$(.venv/bin/python -c 'import secrets; print(secrets.token_urlsafe(48))')"
SECRET_KEY="$secret" .venv/bin/python - <<'PY'
from pathlib import Path
import os

env_path = Path(".env")
with env_path.open("r", encoding="utf-8", newline="") as env_file:
    text = env_file.read()
lines = text.splitlines(keepends=True)
matches = [index for index, line in enumerate(lines) if line.startswith("SECRET_KEY=")]
if len(matches) != 1:
    raise SystemExit(".env must contain exactly one SECRET_KEY= entry")
secret_line = lines[matches[0]]
if secret_line.endswith("\r\n"):
    line_ending = "\r\n"
elif secret_line.endswith("\n"):
    line_ending = "\n"
else:
    line_ending = ""
lines[matches[0]] = f"SECRET_KEY={os.environ['SECRET_KEY']}{line_ending}"
with env_path.open("w", encoding="utf-8", newline="") as env_file:
    env_file.write("".join(lines))
PY
.venv/bin/python -m scripts.reset_demo --yes
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

On a fresh clone, copy `.env.example` and replace its `SECRET_KEY` placeholder before resetting or starting the app; never commit the resulting `.env`.

## Non-GUI execution and HTML report

JMeter load runs must use non-GUI mode. Create a new, empty result location for each run; JMeter refuses to generate an HTML report into a populated directory.

```powershell
$runTimestamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$runDirectory = "performance/results/run-$runTimestamp"
New-Item -ItemType Directory -Path $runDirectory | Out-Null
jmeter.bat -n -t performance/qafusion-baseline.jmx -Jprotocol=http -Jhost=127.0.0.1 -Jport=8000 -l "$runDirectory/qafusion.jtl" -e -o "$runDirectory/html"
```

On macOS/Linux, create an equivalent timestamped directory and run the same plan:

```sh
runDirectory="performance/results/run-$(date +%Y%m%d-%H%M%S)"
mkdir "$runDirectory"
jmeter -n -t performance/qafusion-baseline.jmx -Jprotocol=http -Jhost=127.0.0.1 -Jport=8000 -l "$runDirectory/qafusion.jtl" -e -o "$runDirectory/html"
```

Open the `html/index.html` beneath that run's unique directory for the generated HTML report. The plan defaults to the same protocol, host, and port, so the `-J` arguments are shown mainly to make overrides explicit. Optional fictional credential overrides are `-Jcustomer_email=customer@qafusion.demo` and `-Jcustomer_password=Demo123!`; do not place real credentials in shell history or reports.

The request defaults apply a 5-second connection timeout and 10-second response timeout. There are deliberately no GUI result listeners in the JMX because listeners can distort a load run; the CLI `.jtl` and generated dashboard are the result sources.

## Local success thresholds

For the default app and SQLite setup on a development machine, the initial portfolio baseline is:

- **0% error rate**, including all status/body response assertions;
- **p95 response time below 1,000 ms** for each of the three samplers; and
- **maximum response time below 2,000 ms** unless a cold local startup is explicitly recorded.

These thresholds detect regressions in this fixed, light local scenario. They are not a capacity or production claim. Record the machine, database, application revision, JMeter version, and any `-J` overrides when comparing results; establish a new reviewed baseline rather than weakening a threshold to make a run pass.

## Metrics to inspect

In the HTML report, review the error rate and assertion failure messages first. Then inspect response-time percentiles (median, p90, p95, p99, and max), throughput, active threads over time, latency versus connect time, and response sizes. Compare the authentication, request-creation, and filtered-search transactions separately: an aggregate alone can hide a slow write or query.

If errors occur, inspect the `.jtl` response code/message and `jmeter.log` before changing load or thresholds. A `TOKEN_NOT_FOUND` or `TICKET_NOT_FOUND` variable means the preceding response did not match its JSON extractor and should be diagnosed at that sampler.

## Test data and cleanup

The plan uses the one seeded fictional customer. Each run creates 20 requests (10 users × 2 loops), and UUID search markers avoid cross-thread selection even when older load requests remain. It does not delete data while threads are running, because cleanup traffic would change the measured workflow.

After retaining any evidence you need, reset only the known fictional Northstar identities, requests, and audit records:

```powershell
.\.venv\Scripts\python.exe -m scripts.reset_demo --yes
```

On macOS/Linux, use the virtual environment's POSIX path:

```sh
.venv/bin/python -m scripts.reset_demo --yes
```

The explicit `--yes` acknowledges that demo records are replaced. Use a disposable local database, never a shared or production target. Result files can also contain request/response metadata; review them before sharing and keep generated `.jtl`, HTML report, and log output out of source control.
