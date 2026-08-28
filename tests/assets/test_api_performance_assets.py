import json
import os
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse
from xml.etree import ElementTree

import pytest

ROOT = Path(__file__).resolve().parents[2]
POSTMAN = ROOT / "postman"
PERFORMANCE = ROOT / "performance"


def _requests(items):
    for item in items:
        if "request" in item:
            yield item
        yield from _requests(item.get("item", []))


def _script(item, event_name):
    return "\n".join(
        line
        for event in item.get("event", [])
        if event.get("listen") == event_name
        for line in event.get("script", {}).get("exec", [])
    )


def _raw_url(item):
    url = item["request"]["url"]
    return url if isinstance(url, str) else url["raw"]


def test_postman_rest_collection_covers_chained_positive_and_negative_flows():
    collection = json.loads(
        (POSTMAN / "QAFusion.postman_collection.json").read_text(encoding="utf-8")
    )

    assert collection["info"]["schema"].endswith("collection/v2.1.0/collection.json")
    requests = {item["name"]: item for item in _requests(collection["item"])}
    expected = {
        "Service health",
        "Customer authentication",
        "Create customer ticket",
        "Agent authentication",
        "Admin authentication for assignment",
        "Assign ticket to agent",
        "Update ticket status",
        "List and filter tickets",
        "Reject invalid credentials",
        "Forbid customer admin access",
    }
    assert expected <= requests.keys()
    assert "Northstar Internal Services" in _script(requests["Service health"], "test")
    assert "QAFusion Service Desk" not in _script(requests["Service health"], "test")

    for item in requests.values():
        assert urlparse(_raw_url(item).replace("{{baseUrl}}", "http://localhost")).scheme in {
            "http",
            "https",
        }
        tests = _script(item, "test")
        assert "pm.response.to.have.status" in tests
        assert "pm.response.responseTime" in tests
        assert "jsonSchema" in tests

    assert 'set("customerToken"' in _script(requests["Customer authentication"], "test")
    assert "{{customerToken}}" in json.dumps(requests["Create customer ticket"])
    assert 'set("ticketId"' in _script(requests["Create customer ticket"], "test")
    assert 'set("agentToken"' in _script(requests["Agent authentication"], "test")
    assert 'set("agentId"' in _script(requests["Agent authentication"], "test")
    assert 'set("adminToken"' in _script(
        requests["Admin authentication for assignment"], "test"
    )
    assert "{{ticketId}}" in _raw_url(requests["Assign ticket to agent"])
    assert "{{agentId}}" in json.dumps(requests["Assign ticket to agent"])
    assert "{{adminToken}}" in json.dumps(requests["Assign ticket to agent"])
    assert "{{ticketId}}" in _raw_url(requests["Update ticket status"])
    assert requests["Reject invalid credentials"]["request"]["body"]["raw"].find(
        "DefinitelyWrong"
    ) >= 0
    assert "{{customerToken}}" in json.dumps(requests["Forbid customer admin access"])

    valid_service_areas = {
        "identity_access",
        "network_remote_work",
        "devices_peripherals",
        "collaboration_tools",
        "workplace_technology",
    }
    create_body = json.loads(requests["Create customer ticket"]["request"]["body"]["raw"])
    assert create_body["service_area"] in valid_service_areas
    assert "service_area=workplace_technology" in _raw_url(
        requests["List and filter tickets"]
    )


def test_postman_environment_and_websocket_example_are_safe_and_separate():
    environment = json.loads(
        (POSTMAN / "local.postman_environment.json").read_text(encoding="utf-8")
    )
    values = {entry["key"]: entry.get("value", "") for entry in environment["values"]}
    assert values["baseUrl"] == "http://127.0.0.1:8000"
    assert values["customerEmail"].endswith("@qafusion.demo")
    assert values["agentEmail"].endswith("@qafusion.demo")
    assert values["adminEmail"].endswith("@qafusion.demo")
    assert (
        values["customerPassword"]
        == values["agentPassword"]
        == values["adminPassword"]
        == "Demo123!"
    )
    assert (
        values["customerToken"]
        == values["agentToken"]
        == values["adminToken"]
        == values["ticketId"]
        == values["sessionCookie"]
        == ""
    )

    websocket = json.loads(
        (POSTMAN / "QAFusion.websocket.postman_collection.json").read_text(
            encoding="utf-8"
        )
    )
    assert websocket["info"]["schema"].endswith("collection/v2.1.0/collection.json")
    websocket_requests = list(_requests(websocket["item"]))
    assert len(websocket_requests) == 1
    request = websocket_requests[0]["request"]
    assert _raw_url(websocket_requests[0]) == "{{wsBaseUrl}}/ws/tickets"
    assert request.get("url", {}).get("query", []) == []
    assert {header["key"]: header["value"] for header in request["header"]} == {
        "Cookie": "qafusion_session={{sessionCookie}}",
        "Origin": "{{baseUrl}}",
    }
    assert not any(
        _raw_url(item).startswith(("ws://", "wss://"))
        for item in _requests(
            json.loads(
                (POSTMAN / "QAFusion.postman_collection.json").read_text(
                    encoding="utf-8"
                )
            )["item"]
        )
    )


def test_jmeter_baseline_has_expected_load_model_flow_and_checks():
    root = ElementTree.parse(PERFORMANCE / "qafusion-baseline.jmx").getroot()

    thread_group = root.find(".//ThreadGroup")
    assert thread_group is not None
    properties = {
        prop.attrib["name"]: (prop.text or "")
        for prop in thread_group
        if prop.tag.endswith("Prop") and "name" in prop.attrib
    }
    assert properties["ThreadGroup.num_threads"] == "10"
    assert properties["ThreadGroup.ramp_time"] == "10"
    loop_count = thread_group.find(
        ".//stringProp[@name='LoopController.loops']"
    )
    assert loop_count is not None and loop_count.text == "2"

    samplers = {
        sampler.attrib["testname"]: sampler
        for sampler in root.findall(".//HTTPSamplerProxy")
    }
    assert {
        "Acquire customer token",
        "Create unique ticket",
        "Search high priority tickets",
    } <= samplers.keys()
    paths = {
        sampler.find("./stringProp[@name='HTTPSampler.path']").text
        for sampler in samplers.values()
    }
    assert {"/api/auth/token", "/api/tickets"} <= paths

    extractors = {
        extractor.find("./stringProp[@name='JSONPostProcessor.referenceNames']").text
        for extractor in root.findall(".//JSONPostProcessor")
    }
    assert {"access_token", "ticket_id"} <= extractors
    assert len(root.findall(".//ResponseAssertion")) >= 6
    assert not root.findall(".//ResultCollector")

    defaults = root.find(".//ConfigTestElement[@testname='HTTP Request Defaults']")
    assert defaults is not None
    defaults_xml = ElementTree.tostring(defaults, encoding="unicode")
    assert "${protocol}" in defaults_xml
    assert "${host}" in defaults_xml
    assert "${port}" in defaults_xml
    assert "connect_timeout" in defaults_xml
    assert "response_timeout" in defaults_xml

    jmx = (PERFORMANCE / "qafusion-baseline.jmx").read_text(encoding="utf-8")
    assert "${__UUID()}" in jmx
    assert "${__UUID(search_marker)}" not in jmx
    assert 'vars.put("search_marker", "${__UUID()}")' in jmx
    assert '&quot;title&quot;:&quot;Load ${search_marker}&quot;' in jmx
    assert '<stringProp name="Argument.value">${search_marker}</stringProp>' in jmx


def test_performance_instructions_create_unique_result_directory_per_run():
    readme = (PERFORMANCE / "README.md").read_text(encoding="utf-8")

    assert "$runDirectory = \"performance/results/run-$runTimestamp\"" in readme
    assert "Get-Date -Format 'yyyyMMdd-HHmmss'" in readme
    assert 'runDirectory="performance/results/run-$(date +%Y%m%d-%H%M%S)"' in readme
    assert "run-001" not in readme


def test_asset_readmes_document_execution_limits_thresholds_and_cleanup():
    postman_readme = (POSTMAN / "README.md").read_text(encoding="utf-8").lower()
    assert all(
        phrase in postman_readme
        for phrase in ("newman", "websocket", "response-time", "reset", "html")
    )
    assert "service area" in postman_readme
    assert "`workplace_technology`" in postman_readme

    performance_readme = (PERFORMANCE / "README.md").read_text(encoding="utf-8").lower()
    assert all(
        phrase in performance_readme
        for phrase in (
            "non-gui",
            "html report",
            "local portfolio baseline",
            "not a capacity",
            "reset",
            "error rate",
        )
    )


def test_postman_websocket_steps_initialize_ticket_before_update():
    readme = (POSTMAN / "README.md").read_text(encoding="utf-8").lower()
    websocket_steps = readme.split("## websocket subscription", maxsplit=1)[1]

    assert "run the rest collection in order through **agent authentication**" in (
        websocket_steps
    )
    assert "**customer authentication** and **create customer ticket**" in (
        websocket_steps
    )
    assert websocket_steps.index("create customer ticket") < websocket_steps.index(
        "update ticket status"
    )
    assert "status matches the value sent" in websocket_steps
    assert "default fresh path is `in_progress`" in websocket_steps
    assert "`status` set to `resolved`" not in websocket_steps
    assert "browser" in websocket_steps
    assert "/login" in websocket_steps
    assert "qafusion_session" in websocket_steps
    assert "change only its scheme from `http` to `ws`" in websocket_steps
    assert "same host and port as `baseurl`" in websocket_steps
    assert "ws://127.0.0.1:8000/ws/tickets" not in websocket_steps


@pytest.mark.parametrize(
    ("original", "expected"),
    [
        pytest.param(
            b"FIRST=one\r\nSECRET_KEY=old\r\nMIXED=two\nTRAIL=three\r\n",
            b"FIRST=one\r\nSECRET_KEY=new-secret-value\r\nMIXED=two\nTRAIL=three\r\n",
            id="secret-line-uses-crlf",
        ),
        pytest.param(
            b"FIRST=one\r\nSECRET_KEY=old\nMIXED=two\r\nTRAIL=three\r\n",
            b"FIRST=one\r\nSECRET_KEY=new-secret-value\nMIXED=two\r\nTRAIL=three\r\n",
            id="secret-line-uses-lf",
        ),
        pytest.param(
            b"FIRST=one\r\nTRAIL=three\r\nSECRET_KEY=old",
            b"FIRST=one\r\nTRAIL=three\r\nSECRET_KEY=new-secret-value",
            id="secret-line-has-no-terminator",
        ),
    ],
)
def test_unix_env_setup_heredoc_preserves_secret_key_line_ending(
    tmp_path,
    original,
    expected,
):
    readme = (PERFORMANCE / "README.md").read_bytes()
    heredoc_marker = b"<<'PY'"
    marker_start = readme.index(heredoc_marker) + len(heredoc_marker)
    script_start = readme.index(b"\n", marker_start) + 1
    script_end = readme.index(b"\nPY", script_start)
    script = readme[script_start:script_end].decode("utf-8")

    (tmp_path / ".env").write_bytes(original)
    environment = {**os.environ, "SECRET_KEY": "new-secret-value"}

    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=tmp_path,
        env=environment,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr
    assert (tmp_path / ".env").read_bytes() == expected
