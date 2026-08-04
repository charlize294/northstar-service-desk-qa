import subprocess
import sys
from pathlib import Path
from shutil import copy2, copytree, ignore_patterns
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]


def test_built_wheel_contains_runtime_web_assets(tmp_path):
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
    wheelhouse = tmp_path / "wheelhouse"
    wheelhouse.mkdir()
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "wheel",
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
    expected_assets = {
        path.relative_to(ROOT).as_posix()
        for asset_directory in (ROOT / "app" / "static", ROOT / "app" / "templates")
        for path in asset_directory.rglob("*")
        if path.is_file()
    }
    assert expected_assets

    with ZipFile(wheel_paths[0]) as wheel:
        packaged_files = set(wheel.namelist())

    missing_assets = expected_assets - packaged_files
    assert not missing_assets, f"Wheel is missing runtime web assets: {sorted(missing_assets)}"
