import os
import subprocess
import sys
from pathlib import Path
from shutil import copy2, copytree, ignore_patterns
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]


def _build_wheel(tmp_path: Path) -> Path:
    tmp_path = tmp_path.resolve()
    source_root = tmp_path / "source"
    source_root.mkdir()
    copy2(ROOT / "pyproject.toml", source_root / "pyproject.toml")
    copy2(ROOT / "README.md", source_root / "README.md")
    copytree(
        ROOT / "app",
        source_root / "app",
        ignore=ignore_patterns("__pycache__", "*.py[co]"),
    )
    copytree(
        ROOT / "migrations",
        source_root / "migrations",
        ignore=ignore_patterns("__pycache__", "*.py[co]"),
    )
    wheelhouse = tmp_path / "wheelhouse"
    wheelhouse.mkdir()
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "wheel",
            "--no-cache-dir",
            "--no-build-isolation",
            "--no-deps",
            "--wheel-dir",
            str(wheelhouse),
            ".",
        ],
        cwd=source_root,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr

    wheel_paths = list(wheelhouse.glob("qafusion_service_desk-*.whl"))
    assert len(wheel_paths) == 1
    return wheel_paths[0]


def test_built_wheel_contains_runtime_web_assets(tmp_path):
    wheel_path = _build_wheel(tmp_path)
    expected_assets = {
        path.relative_to(ROOT).as_posix()
        for asset_directory in (ROOT / "app" / "static", ROOT / "app" / "templates")
        for path in asset_directory.rglob("*")
        if path.is_file()
    }
    assert expected_assets

    with ZipFile(wheel_path) as wheel:
        packaged_files = set(wheel.namelist())

    missing_assets = expected_assets - packaged_files
    assert not missing_assets, f"Wheel is missing runtime web assets: {sorted(missing_assets)}"


def test_wheel_only_install_can_run_database_migrations(tmp_path):
    wheel_path = _build_wheel(tmp_path)
    install_root = tmp_path / "installed"
    with ZipFile(wheel_path) as wheel:
        wheel.extractall(install_root)

    environment = os.environ.copy()
    environment.update(
        {
            "DATABASE_URL": "sqlite://",
            "PYTHONPATH": str(install_root),
            "SECRET_KEY": "t" * 32,
        }
    )
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "from sqlalchemy import create_engine, text; "
                "from app.database import create_schema; "
                "engine = create_engine('sqlite://'); "
                "create_schema(engine); "
                "connection = engine.connect(); "
                "assert connection.scalar(text('SELECT version_num FROM alembic_version')) "
                "== '20260827_add_ticket_service_area'"
            ),
        ],
        cwd=tmp_path,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
