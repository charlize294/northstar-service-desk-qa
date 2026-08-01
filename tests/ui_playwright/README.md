# Playwright UI tests

Run these commands from the repository root in PowerShell. Keeping browsers in the
project-local cache avoids the default Windows Playwright cache permissions issue.

```powershell
$env:PLAYWRIGHT_BROWSERS_PATH = Join-Path (Get-Location) ".playwright-browsers"
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe -m pytest tests\ui_playwright -q
```

Pytest saves screenshots for failed tests and retains failed-test video and traces under
`test-results/playwright/`. The directory and browser cache are ignored by Git.
