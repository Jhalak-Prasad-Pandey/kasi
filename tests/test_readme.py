"""Every command and every line of Python in the README does what the README says."""

import doctest
import re
import shlex
from pathlib import Path

import pytest

from kasi.cli import main

ROOT = Path(__file__).parent.parent


@pytest.fixture
def blocks(monkeypatch):
    """The code blocks of the README in one language, run from the folder of the README."""
    monkeypatch.chdir(ROOT)
    readme = Path("README.md").read_text(encoding="utf-8")
    return lambda language: re.findall(
        rf"^```{language}\n(.*?)^```", readme, re.DOTALL | re.MULTILINE
    )


def test_python_code(blocks):
    [code] = blocks("python")
    example = doctest.DocTestParser().get_doctest(code, {}, "README.md", None, 0)
    result = doctest.DocTestRunner().run(example)
    assert result.attempted == 6
    assert result.failed == 0


def test_commands(blocks, capsys):
    commands = blocks("console")
    assert len(commands) == 2
    for block in commands:
        command, _, output = block.partition("\n")
        main(shlex.split(command.removeprefix("$ kasi ")))
        assert capsys.readouterr().out == output


def test_formulas_survive_github():
    """GitHub drops a backslash before punctuation, which turns a thin space into a comma."""
    for page in (ROOT / "docs").glob("*.md"):
        assert not re.search(r"\\[,;:!]", page.read_text(encoding="utf-8")), page.name
