import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"


def _read(relative_path: str) -> str:
    return (ROOT / relative_path).read_text(encoding="utf-8")


def test_recruiter_readme_leads_with_scope_evidence_and_safe_demo_guidance():
    readme = _read("README.md")
    first_screen = readme[:3000].lower()

    assert "northstar internal services is a fictional product" in first_screen
    assert "intentionally small" in first_screen
    assert "not a production help desk" in first_screen
    assert "qa automation portfolio" in first_screen
    assert "python" in first_screen and "pytest" in first_screen and "playwright" in first_screen
    assert "fastapi" in first_screen and "websocket" in first_screen and "openapi" in first_screen
    assert "architecture" in first_screen and "quick evidence" in first_screen
    assert "[architecture](docs/architecture.md)" in readme
    assert "https://<render-service>.onrender.com/" in readme
    assert "https://<render-service>.onrender.com/docs" in readme
    assert "https://<render-service>.onrender.com/api/health" in readme
    assert not re.search(r"https://(?!<render-service>)[^/\s]+\.onrender\.com", readme)
    assert "fictional" in readme.lower()
    assert (
        "qafusion remains as a legacy technical namespace across configuration "
        "and automation assets"
    ) in readme.lower()
    assert "`qafusion` remains only" not in readme.lower()
    assert "charlizepaw" in readme
    assert "https://www.linkedin.com/in/charlizepaw/" in readme


def test_recruiter_docs_map_northstar_product_behavior_to_executable_evidence():
    architecture = _read("docs/architecture.md").lower()
    assert "persisted `ticket.service_area`" in architecture
    assert "`auditevent` rows" in architecture
    assert "activity timeline" in architecture

    coverage = _read("docs/coverage-matrix.md").lower()
    for phrase in (
        "service-area create, filter, and update",
        "deterministic demo targets (4/8/16 hours)",
        "auditevent-sourced activity timeline",
        "desktop and mobile playwright",
        "tests/unit/test_ticket_presentation.py",
        "tests/database/test_ticket_audit.py",
        "tests/ui_playwright/test_mobile_smoke.py",
    ):
        assert phrase in coverage


def test_recruiter_docs_cover_required_portfolio_stories():
    required = {
        "docs/architecture.md": ("# Architecture", "```mermaid", "render", "secrets"),
        "docs/test-strategy.md": ("# Test Strategy", "risk", "test pyramid", "release"),
        "docs/coverage-matrix.md": ("# Coverage Matrix", "workflow", "accessibility", "cache"),
        "docs/sample-defects.md": ("# Sample Defects", "fictional", "severity", "recommendation"),
        "docs/demo-script.md": ("# 90-Second Demo Script", "00:00", "fictional", "artifacts"),
    }
    for path, phrases in required.items():
        content = _read(path).lower()
        for phrase in phrases:
            assert phrase.lower() in content, f"{path} is missing {phrase!r}"


def test_recruiter_docs_reference_existing_local_assets_and_are_not_placeholder_copy():
    local_links = re.compile(r"\[[^\]]+\]\((?!https?://|mailto:|#)([^)#]+)(?:#[^)]+)?\)")
    for document in [ROOT / "README.md", *DOCS.glob("*.md")]:
        content = document.read_text(encoding="utf-8")
        assert len(content.strip()) > 500, (
            f"{document.relative_to(ROOT)} is too thin for recruiter use"
        )
        for target in local_links.findall(content):
            assert (document.parent / target).resolve().exists(), (
                f"Broken local link in {document.relative_to(ROOT)}: {target}"
            )

    readme = _read("README.md")
    for path in (
        "postman/QAFusion.postman_collection.json",
        "postman/local.postman_environment.json",
        "performance/qafusion-baseline.jmx",
        "docker-compose.yml",
        ".github/workflows/ci.yml",
        "tests/ui_playwright",
    ):
        assert (ROOT / path).exists()
        assert path in readme


def test_mit_license_names_the_portfolio_author_and_year():
    license_text = _read("LICENSE")
    assert "MIT License" in license_text
    assert "Copyright (c) 2026 Charlize Jamila A. Paw" in license_text
