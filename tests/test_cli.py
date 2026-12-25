import pytest

from kasi.cli import main

GOOD_ROWS = "".join(f"{0.5 + i / 1000},yes,café\n" for i in range(400))


@pytest.fixture
def run(capsys, tmp_path):
    """Runs a command. A bytes argument is saved to a file, and its path is passed instead."""

    def run(*arguments):
        for i, argument in enumerate(arguments):
            if isinstance(argument, bytes):
                (tmp_path / f"{i}.txt").write_bytes(argument)
        paths = [
            str(tmp_path / f"{i}.txt") if isinstance(argument, bytes) else str(argument)
            for i, argument in enumerate(arguments)
        ]
        code = main(paths)
        output = capsys.readouterr()
        return code, output.out + output.err

    return run


def test_the_commands_in_the_readme(run, examples):
    code, text = run("check", examples / "bank_messages.csv", "--limit", "3%")
    assert code == 0
    assert "Certified" in text
    code, text = run("size", "--limit", "3%", "--expected", "1%")
    assert code == 0
    assert "checked answers" in text
    code, text = run("audit", examples / "spot_checks.txt", "--limit", "3%")
    assert code == 0
    assert "No alarm" in text


def test_no_certificate(run, examples):
    code, text = run("check", examples / "reading_nepali.csv", "--limit", "3%")
    assert code == 1
    assert "No certificate" in text
    assert "That is more than the limit of 3.0%" in text


def test_a_very_long_cell(run):
    table = "score,correct,note\n0.9,yes," + "a" * 140_000 + "\n" + GOOD_ROWS
    assert run("check", table.encode(), "--limit", "0.03")[0] == 0


def test_an_old_encoding_only_matters_where_it_is_read(run):
    notes = ("score,correct,note\n" + GOOD_ROWS).encode("cp1252")
    assert run("check", notes, "--limit", "0.03")[0] == 0
    answers = ("score,answer,gold\n" + "0.9,café,cafè\n" * 20).encode("cp1252")
    code, text = run("check", answers, "--limit", "0.03")
    assert code == 2
    assert "UTF-8" in text


def test_alarm(run):
    code, text = run("audit", b"right\n" * 10 + b"wrong\n" * 9, "--limit", "0.03")
    assert code == 1
    assert "ALARM" in text


@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        (("check", "missing.csv", "--limit", "0.03"), "missing.csv"),
        (("audit", b"right\nmaybe\n", "--limit", "0.03"), "Line 2: expected 'right' or 'wrong'"),
        (("size", "--limit", "0.03", "--expected", "0.05"), "expected < limit"),
    ],
)
def test_errors_are_explained(run, arguments, message):
    code, text = run(*arguments)
    assert code == 2
    assert message in text


def test_a_limit_of_3_instead_of_3_percent(run, capsys):
    with pytest.raises(SystemExit):
        run("size", "--limit", "3")
    assert "0.03 or 3%" in capsys.readouterr().err


def test_too_many_answers_needed(run):
    code, text = run("size", "--limit", "0.03", "--expected", "0.0299")
    assert code == 1
    assert "too close to the limit" in text
