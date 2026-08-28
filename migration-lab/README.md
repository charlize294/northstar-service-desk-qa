# Login migration lab

This compact lab proves the same agent sign-in acceptance behavior in a legacy Java Selenium stack and a modern C# Playwright stack. It is intentionally separate from the production Python suite: **Python Playwright remains primary** for QAFusion's maintained UI coverage, while these samples demonstrate Charlize's migration range across Java Selenium and C# Playwright.

## Shared acceptance criteria

Both tests open `/login`, sign in as `agent@qafusion.demo` with `Demo123!`, reach `/dashboard`, see the **Service queue** heading, and verify the signed-in identity **Agent Demo**. Override the target or demo credentials without editing either sample:

```powershell
$env:QAFUSION_BASE_URL = "http://127.0.0.1:8000"
$env:QAFUSION_AGENT_EMAIL = "agent@qafusion.demo"
$env:QAFUSION_AGENT_PASSWORD = "Demo123!"
# Headless is the default. Set false only when debugging locally.
$env:QAFUSION_HEADLESS = "false"
```

## Start the app

From the repository root, use a disposable SQLite database and keep this terminal running:

```powershell
$env:DATABASE_URL = "sqlite:///./qafusion-migration-lab.db"
$env:DEMO_DATA_RESET_ON_START = "true"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

The smoke tests default to that address. Remove the disposable database when the local experiment ends.

## Java 21 + Selenium

Prerequisites: Java 21, Maven, and a locally usable Chrome or Chromium installation. Selenium Manager resolves the compatible driver at runtime, so no driver executable is committed. The test uses `WebDriverWait` and `ExpectedConditions` instead of timing sleeps, labeled/id/name-based locators for the form, and a `finally` block for guaranteed browser cleanup.

```powershell
Set-Location .\migration-lab\selenium-java
mvn test
```

`QAFUSION_HEADLESS` defaults to `true`; set it to `false` for visible browser diagnosis. Maven is not installed locally in this workspace, so the Java sample is statically validated here with XML inspection and `javac -version`, but cannot be compiled or run until Maven is available.

## .NET 9 + Playwright

Prerequisites: .NET 9 SDK and network access on the first restore/browser installation. Keep browser downloads project-local rather than using a global Playwright cache:

```powershell
Set-Location .\migration-lab\playwright-csharp
$env:PLAYWRIGHT_BROWSERS_PATH = (Join-Path (Get-Location) ".playwright-browsers")
dotnet restore --configfile NuGet.Config
dotnet build --no-restore
& .\bin\Debug\net9.0\playwright.ps1 install chromium
dotnet test --no-build
```

The generated script runs Playwright's `playwright install chromium` command with the project-local browser path above.

The NUnit `PageTest` base creates an isolated context and page for the test. Its semantic `GetByLabel` and `GetByRole` operations plus web-first `Expect` assertions auto-wait for the UI; there are no arbitrary delays. Headless is also the default for CI and can be disabled with `QAFUSION_HEADLESS=false` while investigating a failure.

## Validation in this workspace

.NET SDK 9.0.302 is available, but `dotnet restore` is blocked by NuGet `NU1301` at `api.nuget.org` because Windows TLS/security-package credentials are unavailable. C# build/test/browser execution were not run. Maven is absent, so Java Maven compile/test were not run; validation is limited to `javac 21.0.4` and static/XML checks only.

## Side-by-side migration view

| Concern | Java Selenium (legacy sample) | C# Playwright (modern sample) |
| --- | --- | --- |
| Code size | A compact single test plus explicit setup/teardown | A compact single `PageTest` class with lifecycle supplied by NUnit integration |
| Waiting | Explicit `WebDriverWait` conditions make synchronization visible | Auto-waiting locators and assertions keep synchronization close to intent |
| Locators | Labels are checked and form controls are anchored by stable id/name attributes | Accessibility-first `GetByLabel` and `GetByRole` queries mirror user-visible semantics |
| Setup and diagnostics | Maven coordinates dependencies; Selenium Manager finds the driver and visible mode aids browser debugging | `dotnet restore/build`, Playwright browser install, trace-friendly test runner, and local browser path make CI setup repeatable |
| Reliability | Correct only when every interaction is explicitly guarded by a condition | Web-first assertions reduce timing boilerplate while retaining isolated page/context state |

The Java sample preserves the explicit-wait discipline expected in an established Selenium estate. The C# sample shows the same acceptance contract with Playwright's modern locator and auto-wait model. Neither replaces the repository's Python Playwright suite; together they make the migration story concrete.
