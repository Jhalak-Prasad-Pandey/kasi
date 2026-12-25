import pytest

import kasi

READABLE = {
    "plain": ("score,correct\n0.9,yes\n0.2,no\n0.5,\n", [(0.9, True), (0.2, False)], [0.5]),
    "windows line ends and a byte order mark": (
        "\ufeffscore,correct\r\n0.9,yes\r\n0.2,no\r\n",
        [(0.9, True), (0.2, False)],
        [],
    ),
    "old mac line ends": (
        "score,correct\r0.9,yes\r0.2,no\r",
        [(0.9, True), (0.2, False)],
        [],
    ),
    "inch marks": (
        'score,correct,note\n0.9,yes,5" pipe\n0.2,no,ok\n0.8,yes,6" pipe\n',
        [(0.9, True), (0.2, False), (0.8, True)],
        [],
    ),
    "quoted cells with commas and line breaks": (
        'message,score,correct\n"a, ""b""\nc",0.9, "yes"\n',
        [(0.9, True)],
        [],
    ),
    "semicolons": (
        "score;correct;note\n0.9;yes;a,b\n0.2;no;\n",
        [(0.9, True), (0.2, False)],
        [],
    ),
    "tabs": ("score\tcorrect\n0.9\tyes\n", [(0.9, True)], []),
    "empty rows": (
        "score,correct\n\n0.9,yes\n  \n,,\n0.2,no",
        [(0.9, True), (0.2, False)],
        [],
    ),
    "answer and gold": (
        'answer,gold,score\n.5,0.5,0.9\n" B) ",b,0.8\nParis.,paris,0.7\nx,,0.6\n',
        [(0.9, False), (0.8, True), (0.7, True)],
        [0.6],
    ),
    "number formats": (
        "score,correct\n1e-3,yes\n+.5,no\n5.,yes\n",
        [(0.001, True), (0.5, False), (5.0, True)],
        [],
    ),
    "percent signs": ("score,correct\n93%,yes\n7.5 %,no\n", [(0.93, True), (0.075, False)], []),
    "decimal commas, as Excel writes them in many countries": (
        "score;correct\n0,93;yes\n0,5;no\n1;yes\n",
        [(0.93, True), (0.5, False), (1.0, True)],
        [],
    ),
    "whole numbers that pandas turned into decimals": (
        "score,correct\n0.9,1.0\n0.2,0.0\n0.5,\n",
        [(0.9, True), (0.2, False)],
        [0.5],
    ),
    "short row": ("score,correct\n0.9\n", [], [0.9]),
}

UNREADABLE = {
    "score,correct,score\n0.9,yes,0.1\n": "'score' appears more than once",
    "Score,correct,Correct \n0.9,yes,no\n": "'correct' appears more than once",
    "score,correct\n\n\n0.9,yes\nx,no\n": "Line 5: the score 'x' is not a number",
    'score,correct\n0.9,yes\n"0,5",no\n': "Line 3: the score '0,5' is not a number",
    "score;correct\n1.000,5;yes\n": "Line 2: the score '1.000,5' is not a number",
    "score,correct\n0.9,yes\n93%,no\n": "Line 3: some scores have a % sign and others do not",
    "score,correct\n0.9,oui\n": "Line 2: 'correct' must be yes or no",
    'score,correct,note\n0.9,yes,"abc\n0.2,no,x\n': "Line 2: a quotation mark is opened",
    "answer,gold,score\nx,?,0.9\n": "has no letters or digits",
    "answer,gold,score\ncaf\ufffd,caf\ufffd,0.9\n": "unreadable letters",
    "\ufffd\ufffds\0c\0o\0r\0e\0": "could not be read as text",
    "a,b\n1,2\n": "needs a 'score' column",
    "": "file is empty",
    "\n \n": "file is empty",
}
NOT_NUMBERS = [
    *("0x10", "0b11", "1_000", "०.९", "１.５", "nan", "inf", "Infinity", "1e999", ""),
    *("1/2", "%", "5%%", "1 000", "0.5\u200b", ".", "1e", "--1"),
]
UNREADABLE |= {f"score,correct\n{text},yes\n": "is not a number" for text in NOT_NUMBERS}

TABLE = "score;correct;note\n0.9;yes;café क\n"
ENCODED = {
    "utf-8": TABLE.encode("utf-8"),
    "utf-8 with mark": TABLE.encode("utf-8-sig"),
    "utf-16 little endian": b"\xff\xfe" + TABLE.encode("utf-16-le"),
    "utf-16 big endian": b"\xfe\xff" + TABLE.encode("utf-16-be"),
}


@pytest.mark.parametrize("name", READABLE)
def test_readable_files(name):
    text, labelled, unlabelled = READABLE[name]
    assert kasi.read_cases(text) == (labelled, unlabelled)


@pytest.mark.parametrize(("text", "message"), UNREADABLE.items())
def test_unreadable_files_give_a_clear_message(text, message):
    with pytest.raises(ValueError, match=message):
        kasi.read_cases(text)


@pytest.mark.parametrize("encoding", ENCODED)
def test_encodings(encoding):
    assert kasi.read_cases(ENCODED[encoding]) == ([(0.9, True)], [])


def test_utf16_without_a_mark_is_refused():
    with pytest.raises(ValueError, match="UTF-8"):
        kasi.read_cases(TABLE.encode("utf-16-le"))


def test_an_open_file_and_a_list_of_lines(tmp_path):
    path = tmp_path / "cases.csv"
    path.write_text("score,correct\n0.9,yes\n", encoding="utf-8")
    with path.open(encoding="utf-8") as file:
        assert kasi.read_cases(file).labelled == [(0.9, True)]
    assert kasi.read_cases(["score,correct", "0.9,yes"]).labelled == [(0.9, True)]
