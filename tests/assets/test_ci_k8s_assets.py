from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def _yaml(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _yaml_documents(path: Path):
    return list(yaml.safe_load_all(path.read_text(encoding="utf-8")))


def test_github_actions_covers_quality_api_ui_reports_and_optional_migration_lab():
    workflow = _yaml(ROOT / ".github" / "workflows" / "ci.yml")
    jobs = workflow["jobs"]

    assert {"quality", "api", "ui", "newman", "migration-lab"} <= jobs.keys()
    assert {"push", "pull_request", "workflow_dispatch"} <= workflow[True].keys()
    assert "schedule" in workflow[True]

    quality_steps = jobs["quality"]["steps"]
    assert any(step.get("uses", "").startswith("actions/setup-python@") for step in quality_steps)
    assert any("ruff check" in step.get("run", "") for step in quality_steps)
    assert any(
        "pytest" in step.get("run", "") and "--alluredir" in step["run"]
        for step in quality_steps
    )
    assert any("--cov=app" in step.get("run", "") for step in quality_steps)

    api_steps = jobs["api"]["steps"]
    assert any("tests/api" in step.get("run", "") for step in api_steps)
    assert any("tests/contract" in step.get("run", "") for step in api_steps)
    assert any("tests/websocket" in step.get("run", "") for step in api_steps)
    assert any("tests/database" in step.get("run", "") for step in api_steps)

    ui_steps = jobs["ui"]["steps"]
    assert any("playwright install" in step.get("run", "") for step in ui_steps)
    assert any(
        "pytest" in step.get("run", "") and "tests/ui_playwright" in step["run"]
        for step in ui_steps
    )

    allure_artifacts = {
        step.get("with", {}).get("name")
        for job_name in ("quality", "api", "ui")
        for step in jobs[job_name]["steps"]
        if step.get("uses", "").startswith("actions/upload-artifact@")
    }
    assert {
        "allure-results-quality",
        "allure-results-api",
        "allure-results-ui",
    } <= allure_artifacts

    report_steps = jobs["report"]["steps"]
    allure_download = next(
        step
        for step in report_steps
        if step.get("name") == "Download Allure result artifacts"
    )
    assert allure_download["with"]["pattern"] == "allure-results-*"
    assert allure_download["with"]["merge-multiple"] is True
    result_guard = next(
        step
        for step in report_steps
        if step.get("name") == "Refuse to publish an empty Allure report"
    )
    assert "*-result.json" in result_guard["run"]
    assert "exit 1" in result_guard["run"]
    generate_report = next(
        step
        for step in report_steps
        if step.get("name") == "Generate public Allure report"
    )
    assert "allure-commandline@2.34.1" in generate_report["run"]
    pages_condition = (
        "github.ref == 'refs/heads/main' && github.event_name != 'pull_request'"
    )
    pages_upload = next(
        step
        for step in report_steps
        if step.get("name") == "Upload Allure report for GitHub Pages"
    )
    assert pages_upload["uses"] == "actions/upload-pages-artifact@v3"
    assert pages_upload["if"] == pages_condition

    pages_job = jobs["deploy-pages"]
    assert pages_job["needs"] == "report"
    assert pages_job["permissions"] == {"pages": "write", "id-token": "write"}
    assert pages_job["environment"]["name"] == "github-pages"
    assert pages_job["if"] == pages_condition
    configure_pages = next(
        step
        for step in pages_job["steps"]
        if step.get("name") == "Configure GitHub Pages"
    )
    assert configure_pages["uses"] == "actions/configure-pages@v5"
    deploy_pages = next(
        step
        for step in pages_job["steps"]
        if step.get("name") == "Deploy Allure report to GitHub Pages"
    )
    assert deploy_pages["uses"] == "actions/deploy-pages@v4"

    pytest_commands = [
        step["run"]
        for job_name in ("quality", "api", "ui")
        for step in jobs[job_name]["steps"]
        if "pytest" in step.get("run", "")
    ]
    assert len(pytest_commands) == 3
    assert all("python -m pytest" in command for command in pytest_commands)

    newman_steps = jobs["newman"]["steps"]
    assert len(jobs["newman"]["env"]["SECRET_KEY"]) >= 32
    newman_commands = "\n".join(step.get("run", "") for step in newman_steps)
    assert "QAFusion.postman_collection.json" in newman_commands
    assert "QAFusion.websocket.postman_collection.json" not in newman_commands

    artifacts = [
        step
        for job in jobs.values()
        for step in job.get("steps", [])
        if step.get("uses", "").startswith("actions/upload-artifact@")
    ]
    assert any(
        step.get("if") == "always()"
        and "allure-results" in step.get("with", {}).get("path", "")
        for step in artifacts
    )
    assert any(
        step.get("if") == "always()"
        and all(
            value in step.get("with", {}).get("path", "")
            for value in ("playwright", "test-results")
        )
        for step in artifacts
    )
    assert "workflow_dispatch" in jobs["migration-lab"].get("if", "")


def test_gitlab_pipeline_has_equivalent_stages_caches_and_always_artifacts():
    pipeline = _yaml(ROOT / ".gitlab-ci.yml")

    assert pipeline["stages"] == ["quality", "api", "ui", "report"]
    assert {"quality", "api", "ui", "report"} <= pipeline.keys()
    assert pipeline["variables"]["PIP_CACHE_DIR"] == "$CI_PROJECT_DIR/.cache/pip"
    assert pipeline["cache"]["paths"]
    assert "ruff check" in pipeline["quality"]["script"]
    assert "--alluredir=allure-results" in pipeline["quality"]["script"]
    assert "--cov=app" in pipeline["quality"]["script"]
    assert "tests/api" in pipeline["api"]["script"]
    assert "tests/contract" in pipeline["api"]["script"]
    assert "tests/websocket" in pipeline["api"]["script"]
    assert "tests/database" in pipeline["api"]["script"]
    assert "playwright install" in pipeline["ui"]["script"]
    assert "tests/ui_playwright" in pipeline["ui"]["script"]
    assert all(
        "python -m pytest" in pipeline[job_name]["script"]
        for job_name in ("quality", "api", "ui")
    )

    for job in (pipeline["quality"], pipeline["ui"], pipeline["report"]):
        assert job["artifacts"]["when"] == "always"
    assert "allure-results" in pipeline["quality"]["artifacts"]["paths"]
    assert "coverage.xml" in pipeline["quality"]["artifacts"]["paths"]
    assert any("test-results" in path for path in pipeline["ui"]["artifacts"]["paths"])


def test_kubernetes_manifests_are_non_production_and_hardened():
    config_map = _yaml(ROOT / "k8s" / "configmap.yaml")
    deployment = _yaml(ROOT / "k8s" / "deployment.yaml")
    service = _yaml(ROOT / "k8s" / "service.yaml")

    assert config_map["kind"] == "ConfigMap"
    assert {"APP_ENV", "DATABASE_URL", "DEMO_DATA_RESET_ON_START"} <= config_map["data"].keys()
    assert not any(
        "secret" in key.lower() or "password" in key.lower()
        for key in config_map["data"]
    )

    assert deployment["kind"] == "Deployment"
    assert deployment["spec"]["replicas"] == 1
    pod_spec = deployment["spec"]["template"]["spec"]
    assert pod_spec["securityContext"]["runAsNonRoot"] is True
    container = pod_spec["containers"][0]
    assert "REPLACE_WITH_YOUR_REGISTRY" in container["image"]
    assert container["securityContext"]["allowPrivilegeEscalation"] is False
    assert container["securityContext"]["readOnlyRootFilesystem"] is True
    assert container["securityContext"]["capabilities"]["drop"] == ["ALL"]
    assert container["resources"]["requests"] and container["resources"]["limits"]
    assert container["readinessProbe"]["httpGet"]["path"] == "/api/health"
    assert container["livenessProbe"]["httpGet"]["path"] == "/api/health"
    assert any(
        entry["valueFrom"]["configMapKeyRef"]["name"]
        == config_map["metadata"]["name"]
        for entry in container["env"]
    )
    secret_key = next(entry for entry in container["env"] if entry["name"] == "SECRET_KEY")
    assert secret_key["valueFrom"]["secretKeyRef"] == {
        "name": "qafusion-service-desk-secrets",
        "key": "SECRET_KEY",
    }

    assert service["kind"] == "Service"
    assert service["spec"]["ports"][0]["port"] == 80
    assert service["spec"]["ports"][0]["targetPort"] == 8000


def test_kubernetes_readme_documents_placeholder_and_validation_limits():
    readme = (ROOT / "k8s" / "README.md").read_text(encoding="utf-8").lower()

    for phrase in (
        "replace_with_your_registry",
        "non-production",
        "not deployed",
        "kubectl",
        "docker",
        "actionlint",
        "yaml/semantic asset tests",
        "validation",
    ):
        assert phrase in readme


def test_local_secret_configuration_requires_an_external_value():
    gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    compose = _yaml(ROOT / "docker-compose.yml")

    assert {".env", ".env.*", "!.env.example"} <= set(gitignore)
    assert (ROOT / ".env.example").read_text(encoding="utf-8").count("SECRET_KEY=") == 1
    assert (
        compose["services"]["app"]["environment"]["SECRET_KEY"]
        == "${SECRET_KEY:?Set SECRET_KEY before starting Compose}"
    )
