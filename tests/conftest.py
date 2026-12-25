import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent


@pytest.fixture(scope="session")
def examples() -> Path:
    return ROOT / "examples"


@pytest.fixture(scope="session")
def web():
    """Calls functions of web/kasi.js in Node. Takes and returns a list, one entry per call."""
    node = shutil.which("node")
    if node is None:
        if os.environ.get("CI"):
            pytest.fail("Node is missing, so the web page cannot be compared with Python")
        pytest.skip("Node is not installed")

    def call(calls: list[tuple]) -> list:
        result = subprocess.run(
            [node, str(ROOT / "tests" / "web_runner.js")],
            input=json.dumps(calls),
            capture_output=True,
            encoding="utf-8",
            check=False,
        )
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)

    return call
