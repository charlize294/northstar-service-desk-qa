import re
from pathlib import Path

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"
PUBLIC_ALLURE_REPORT = "https://charlize294.github.io/northstar-service-desk-qa/"
PORTFOLIO_SCREENSHOTS = (
    "docs/images/service-queue-desktop.png",
    "docs/images/request-detail-desktop.png",
    "docs/images/request-detail-mobile.png",
)
EXPECTED_SCREENSHOT_DIMENSIONS = {
    "docs/images/service-queue-desktop.png": (1280, 720),
    "docs/images/request-detail-desktop.png": (1265, 712),
    "docs/images/request-detail-mobile.png": (375, 812),
}
RENDER_DEPLOYMENT_URL = re.compile(
    r"https?://(?!<render-service>)[^/\s]+\.onrender\.com",
    flags=re.IGNORECASE,
)


def _read(relative_path: str) -> str:
    return (ROOT / relative_path).read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "url",
    (
        "http://real-service.onrender.com",
        "HTTP://real-service.onrender.com",
        "HTTPS://real-service.onrender.com",
        "HtTpS://Real-Service.OnRender.Com",
    ),
)
def test_render_deployment_url_guard_recognizes_real_service_urls(url: str):
    assert RENDER_DEPLOYMENT_URL.search(url)


@pytest.mark.parametrize(
    "url",
    (
        "https://<render-service>.onrender.com/",
        "HTTP://<render-service>.ONRENDER.COM/",
    ),
)
def test_render_deployment_url_guard_allows_documented_placeholder(url: str):
    assert not RENDER_DEPLOYMENT_URL.search(url)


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
    assert not RENDER_DEPLOYMENT_URL.search(readme)
    assert "fictional" in readme.lower()
    assert "northstar internal services is the only product name" in readme.lower()
    assert "legacy `qafusion` namespace remains only" in readme.lower()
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


def test_product_and_design_docs_authorize_northstar_request_language():
    design_system = _read("docs/ui-design-system.md")
    for phrase in (
        "# Northstar Internal Services UI Design System",
        "Create a support request",
        "Title",
        "Description",
        "Business impact",
        "Requester",
        "Owner",
        "Update request",
    ):
        assert phrase in design_system

    assert "Brand: `QAFusion`" not in design_system
    assert "Ticket queue" not in design_system
    assert "Create a support ticket" not in design_system


def test_recruiter_docs_explain_technical_ticket_priority_and_qafusion_namespaces():
    readme = _read("README.md").lower()
    postman = _read("postman/README.md").lower()

    assert "technical `ticket` namespace" in readme
    assert "product copy uses **request**" in readme
    assert "`priority` maps directly to **business impact**" in readme
    assert "legacy `qafusion` namespace" in readme
    assert "`priority` maps directly to **business impact**" in postman

    for relative_path in (
        "docs/architecture.md",
        "docs/demo-script.md",
        "docs/test-strategy.md",
        "docs/coverage-matrix.md",
        "k8s/README.md",
        "performance/README.md",
    ):
        content = _read(relative_path)
        assert "Northstar Internal Services" in content


def test_fresh_clone_guides_configure_the_required_secret_key():
    readme = _read("README.md")
    postman = _read("postman/README.md")
    performance = _read("performance/README.md")

    for guide in (readme, postman, performance):
        assert "SECRET_KEY" in guide
        assert ".env.example" in guide

    assert "Copy-Item .env.example .env" in readme
    assert "docker compose --env-file .env up --build" in readme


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

    readme_path = ROOT / "README.md"
    readme = readme_path.read_text(encoding="utf-8")
    linked_targets = {
        (readme_path.parent / target).resolve() for target in local_links.findall(readme)
    }
    for path in (
        "postman/QAFusion.postman_collection.json",
        "postman/local.postman_environment.json",
        "performance/qafusion-baseline.jmx",
        "docker-compose.yml",
        ".github/workflows/ci.yml",
        "tests/ui_playwright",
    ):
        required_path = (ROOT / path).resolve()
        assert required_path.exists()
        assert required_path in linked_targets, f"README must link to {path}"


def test_readme_links_public_allure_report_and_committed_portfolio_screenshots():
    readme = _read("README.md")

    assert PUBLIC_ALLURE_REPORT in readme
    assert "portfolio preview" in readme.lower()
    for relative_path in PORTFOLIO_SCREENSHOTS:
        screenshot = ROOT / relative_path
        assert screenshot.exists()
        assert screenshot.stat().st_size > 10_000
        assert relative_path in readme


def test_portfolio_screenshots_are_valid_pngs_with_expected_dimensions():
    for relative_path, expected_dimensions in EXPECTED_SCREENSHOT_DIMENSIONS.items():
        screenshot = ROOT / relative_path
        with Image.open(screenshot) as image:
            image.verify()

        with Image.open(screenshot) as image:
            image.load()
            assert image.format == "PNG"
            assert image.size == expected_dimensions


def test_readme_describes_playwright_and_allure_outputs_as_separate_ci_artifacts():
    readme = _read("README.md")

    assert (
        "CI uploads that directory and its Allure results as separate artifacts."
        in readme
    )


def test_mit_license_names_the_portfolio_author_and_year():
    license_text = _read("LICENSE")
    assert "MIT License" in license_text
    assert "Copyright (c) 2026 Charlize Jamila A. Paw" in license_text
