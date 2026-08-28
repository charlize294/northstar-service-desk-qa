from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / "migration-lab"
JAVA_PROJECT = LAB / "selenium-java" / "pom.xml"
JAVA_TEST = LAB / "selenium-java" / "src" / "test" / "java" / "demo" / "LoginSmokeTest.java"
DOTNET_PROJECT = LAB / "playwright-csharp" / "QAFusion.Playwright.csproj"
DOTNET_TEST = LAB / "playwright-csharp" / "LoginSmokeTests.cs"


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_migration_lab_projects_pin_supported_runtimes_and_test_dependencies():
    java_root = ElementTree.parse(JAVA_PROJECT).getroot()
    java = _text(JAVA_PROJECT)
    dotnet_root = ElementTree.parse(DOTNET_PROJECT).getroot()

    assert java_root.findtext("{*}properties/{*}maven.compiler.release") == "21"
    assert "org.seleniumhq.selenium" in java
    assert "junit-jupiter" in java
    assert "maven-surefire-plugin" in java

    assert dotnet_root.findtext(".//TargetFramework") == "net9.0"
    packages = {
        package.attrib["Include"]: package.attrib.get("Version", "")
        for package in dotnet_root.findall(".//PackageReference")
    }
    assert packages["Microsoft.Playwright.NUnit"]
    assert packages["NUnit"]
    assert packages["NUnit3TestAdapter"]


def test_migration_lab_login_smokes_share_acceptance_contract_without_sleeping():
    java = _text(JAVA_TEST)
    dotnet = _text(DOTNET_TEST)

    for source in (java, dotnet):
        assert "QAFUSION_BASE_URL" in source
        assert "agent@qafusion.demo" in source
        assert "Demo123!" in source
        assert "/dashboard" in source
        assert "Service queue" in source
        assert "Agent Demo" in source
        assert "Thread.Sleep" not in source
        assert "Task.Delay" not in source

    assert "WebDriverWait" in java
    assert "ExpectedConditions" in java
    assert "label[for='email']" in java
    assert "input#email[name='email']" in java
    assert "driver.quit" in java
    assert "--headless=new" in java

    assert "PageTest" in dotnet
    assert "GetByLabel" in dotnet
    assert "GetByRole" in dotnet
    assert "Expect(" in dotnet
    assert "Headless" in dotnet


def test_migration_lab_readme_documents_local_execution_and_comparison():
    readme = _text(LAB / "README.md").lower()

    for phrase in (
        "mvn test",
        "dotnet restore",
        "dotnet build",
        "dotnet test",
        "playwright install",
        "qafusion_base_url",
        "headless",
        "python playwright remains primary",
        "maven is not installed locally",
    ):
        assert phrase in readme


def test_migration_lab_readme_honestly_records_local_validation_limits():
    readme = _text(LAB / "README.md").lower()

    for phrase in (
        "validation in this workspace",
        ".net sdk 9.0.302",
        "nu1301",
        "api.nuget.org",
        "tls/security-package credentials",
        "c# build/test/browser execution were not run",
        "maven is absent",
        "java maven compile/test were not run",
        "javac 21.0.4",
        "static/xml checks only",
    ):
        assert phrase in readme
