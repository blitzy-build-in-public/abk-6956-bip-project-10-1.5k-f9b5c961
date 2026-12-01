"""Proves calculator.py's stream behaviour by running it as a separate process.

Behavioural assertions compare the captured stdout, stderr and return code of
``calculator.py``, run under ``sys.executable``, against literal expected values, so a
regression cannot pass by being close and no test reimplements the filter's logic. Where
the contract is not a fixed byte string, the assertion states the property it fixes
instead: criterion 7's traceback probe, the unlimited branch of the huge-integer case,
and the non-callable case's comparison after the interpreter's own SyntaxWarning is
dropped. The ordering case merges both streams onto one pipe, so one literal covers them
together.
"""

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

# A filter regression that looped instead of terminating must surface as a failing
# test rather than stall the run, so every run of the filter is bounded. 60 s is far
# above the fraction of a second any payload in this suite takes.
TIMEOUT = 60


def run(text):
    """Run the shipped filter over ``text`` and return the completed process."""
    return subprocess.run(
        [sys.executable, "calculator.py"],
        input=text,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
        cwd=ROOT,
        timeout=TIMEOUT,
    )


def run_bytes(data):
    """Run the shipped filter over undecodable bytes, capturing raw byte streams."""
    return subprocess.run(
        [sys.executable, "calculator.py"],
        input=data,
        capture_output=True,
        check=False,
        cwd=ROOT,
        timeout=TIMEOUT,
    )


STATES = [
    pytest.param("2 + 3 * 4\n", "14\n", "", id="arithmetic-precedence"),
    pytest.param("(1+2)*3\n", "9\n", "", id="parenthesised-group"),
    pytest.param("7 / 2\n", "3.5\n", "", id="true-division"),
    pytest.param("2 ** 10\n", "1024\n", "", id="exponentiation"),
    pytest.param("10 % 3\n", "1\n", "", id="modulo"),
    pytest.param("-4 + 1\n", "-3\n", "", id="unary-minus"),
    pytest.param("+3 + -2\n", "1\n", "", id="unary-plus"),
    pytest.param("1 / 0\n", "", "error: division by zero\n", id="divide-by-zero"),
    pytest.param(
        "1.0 / 0\n",
        "",
        "error: division by zero\n",
        id="float-divide-by-zero",
    ),
    pytest.param(
        "1 / (2 - 2)\n",
        "",
        "error: division by zero\n",
        id="divide-by-zero-expression",
    ),
    pytest.param("1 % 0\n", "", "error: division by zero\n", id="modulo-by-zero"),
    pytest.param("2 +\n", "", "error: invalid expression\n", id="missing-operand"),
    pytest.param("5 5\n", "", "error: invalid expression\n", id="two-literals"),
    pytest.param(
        '__import__("os").system("id")\n',
        "",
        "error: invalid expression\n",
        id="injection-attempt",
    ),
    pytest.param("\n", "", "", id="empty-line"),
    pytest.param(" \n", "", "", id="whitespace-only-line"),
]


@pytest.mark.parametrize("payload,expected_stdout,expected_stderr", STATES)
def test_states(payload, expected_stdout, expected_stderr):
    result = run(payload)
    assert result.stdout == expected_stdout
    assert result.stderr == expected_stderr
    assert result.returncode == 0


def test_criterion_1_entry_point_arithmetic():
    result = run("2 + 3 * 4\n(1+2)*3\n7 / 2\n")
    assert result.stdout == "14\n9\n3.5\n"
    assert result.stderr == ""
    assert result.returncode == 0


def test_criterion_2_size_cap():
    # The criterion's grep splits on LF and treats a line as blank only when
    # every byte is POSIX whitespace, so the guard reads bytes and does
    # exactly that.
    count = sum(
        1
        for line in (ROOT / "calculator.py").read_bytes().split(b"\n")
        if line.strip(b" \t\r\v\f")
    )
    assert count <= 2, f"calculator.py holds {count} non-blank lines; the cap is 2"


def test_criterion_2_single_implementation_file():
    # The inventory is repository content, not the working tree: git's index names
    # what the repository holds, so an untracked .py such as a local virtualenv's or a
    # bytecode cache's cannot fail this test for an unrelated reason, and a second
    # implementation cannot hide in a hidden directory. tests/ holds this suite, which
    # is not implementation code. A checkout with no git index - an exported tree - is
    # inventoried from its visible files instead, with hidden directories and bytecode
    # caches skipped.
    try:
        tracked = subprocess.run(
            ["git", "ls-files", "-z", "--", "*.py"],
            capture_output=True,
            check=False,
            cwd=ROOT,
        )
    except OSError:
        tracked = None
    if tracked is not None and tracked.returncode == 0:
        names = tracked.stdout.decode("utf-8", "surrogateescape").split("\0")
        modules = [Path(name) for name in names if name]
    else:
        modules = [
            path.relative_to(ROOT)
            for path in ROOT.rglob("*.py")
            if not any(part.startswith(".") for part in path.relative_to(ROOT).parts)
            and "__pycache__" not in path.relative_to(ROOT).parts
        ]
    modules = [module for module in modules if "tests" not in module.parts]
    assert sorted(modules) == [Path("calculator.py")]


def test_criterion_3_injection_rejected():
    result = run('__import__("os").system("id")\n2+2\n')
    assert result.stdout == "4\n"
    assert result.stderr == "error: invalid expression\n"
    assert result.returncode == 0
    assert "uid=" not in result.stdout + result.stderr
    assert "gid=" not in result.stdout + result.stderr


@pytest.mark.parametrize(
    "payload",
    [
        pytest.param("1 if 2 else 3\n", id="conditional-expression"),
        pytest.param("[2+3][0]\n", id="subscript-expression"),
    ],
)
def test_out_of_allowlist_line_never_evaluated(payload):
    # Both payloads carry characters outside the allowlist and would print a result
    # if a line were evaluated before it was checked, so this case fails when the
    # allowlist gate is removed rather than when the evaluator happens to reject the
    # same text as the gate does.
    result = run(payload)
    assert result.stdout == ""
    assert result.stderr == "error: invalid expression\n"
    assert result.returncode == 0


def test_criterion_4_division_by_zero():
    result = run("1/0\n1.0/0\n1/(2-2)\n1%0\n")
    assert result.stdout == ""
    assert result.stderr == "error: division by zero\n" * 4
    assert result.returncode == 0


def test_criterion_5_malformed_and_blank():
    result = run("2 +\n5 5\n\n \n")
    assert result.stdout == ""
    assert result.stderr == "error: invalid expression\n" * 2
    assert result.returncode == 0


def test_criterion_6_empty_input():
    result = run("")
    assert result.stdout == ""
    assert result.stderr == ""
    assert result.returncode == 0


@pytest.mark.parametrize(
    "payload",
    [
        pytest.param('__import__("os").system("id")\n2+2\n', id="injection"),
        pytest.param("1/0\n1.0/0\n1/(2-2)\n1%0\n", id="division-by-zero"),
        pytest.param("2 +\n5 5\n\n \n", id="malformed-and-blank"),
        pytest.param("", id="empty-input"),
    ],
)
def test_criterion_7_no_traceback(payload):
    result = run(payload)
    assert "Traceback" not in result.stderr


def test_ordering_interleaved():
    # capture_output cannot be combined with stderr=STDOUT, so the merged run names
    # stdout and stderr explicitly to put both streams on one pipe.
    result = subprocess.run(
        [sys.executable, "calculator.py"],
        input="1+1\nbad\n2+2\n",
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        check=False,
        cwd=ROOT,
        timeout=TIMEOUT,
    )
    assert result.stdout == "2\nerror: invalid expression\n4\n"
    assert result.returncode == 0


def test_empty_tuple_result_rejected():
    result = run("()\n")
    assert result.stdout == ""
    assert result.stderr == "error: invalid expression\n"
    assert result.returncode == 0


def test_nested_empty_tuple_result_rejected():
    result = run("(()) \n")
    assert result.stdout == ""
    assert result.stderr == "error: invalid expression\n"
    assert result.returncode == 0


def test_redundant_parentheses_evaluated():
    result = run("((1))\n")
    assert result.stdout == "1\n"
    assert result.stderr == ""
    assert result.returncode == 0


def test_complex_result_rejected():
    result = run("(-9)**0.5\n")
    assert result.stdout == ""
    assert result.stderr == "error: invalid expression\n"
    assert result.returncode == 0


@pytest.mark.parametrize(
    "payload,expected_stdout",
    [
        pytest.param(".5\n", "0.5\n", id="leading-dot"),
        pytest.param("5.\n", "5.0\n", id="trailing-dot"),
    ],
)
def test_decimal_literal_forms(payload, expected_stdout):
    result = run(payload)
    assert result.stdout == expected_stdout
    assert result.stderr == ""
    assert result.returncode == 0


@pytest.mark.parametrize(
    "payload",
    [
        pytest.param(".\n", id="dot-only"),
        pytest.param("*3\n", id="leading-operator"),
        pytest.param("2**\n", id="dangling-operator"),
        pytest.param("1..2\n", id="double-dot"),
        pytest.param("1 2 + 3\n", id="adjacent-literals"),
    ],
)
def test_grammar_illegal_lines(payload):
    result = run(payload)
    assert result.stdout == ""
    assert result.stderr == "error: invalid expression\n"
    assert result.returncode == 0


def test_division_yields_float():
    result = run("4/2\n")
    assert result.stdout == "2.0\n"
    assert result.stderr == ""
    assert result.returncode == 0


def test_negative_zero_preserved():
    result = run("-0.0\n")
    assert result.stdout == "-0.0\n"
    assert result.stderr == ""
    assert result.returncode == 0


def test_zero_to_negative_power():
    result = run("0**-1\n")
    assert result.stdout == ""
    assert result.stderr == "error: division by zero\n"
    assert result.returncode == 0


def test_float_overflow():
    result = run("2.0**10000\n")
    assert result.stdout == ""
    assert result.stderr == "error: invalid expression\n"
    assert result.returncode == 0


def test_huge_integer_result():
    # An interpreter with the integer-to-string conversion limit cannot format the
    # result, so the line is reported as invalid; earlier patch releases print it whole.
    limited = (
        hasattr(sys, "get_int_max_str_digits") and sys.get_int_max_str_digits() != 0
    )
    result = run("2**20000\n")
    assert result.returncode == 0
    if limited:
        assert result.stdout == ""
        assert result.stderr == "error: invalid expression\n"
    else:
        assert result.stderr == ""
        assert result.stdout.endswith("\n")
        assert len(result.stdout.splitlines()) == 1
        assert result.stdout.strip().isdigit()
        assert len(result.stdout.strip()) > 4300


def test_non_breaking_space_rejected():
    result = run("1\u00a02\n")
    assert result.stdout == ""
    assert result.stderr == "error: invalid expression\n"
    assert result.returncode == 0


def test_crlf_and_missing_final_newline():
    result = run("2+2\r\n3+3")
    assert result.stdout == "4\n6\n"
    assert result.stderr == ""
    assert result.returncode == 0


def test_whitespace_only_lines_ignored():
    result = run("\t\f\n")
    assert result.stdout == ""
    assert result.stderr == ""
    assert result.returncode == 0


def test_deeply_nested_parentheses_rejected():
    result = run("(" * 1000 + "1" + ")" * 1000 + "\n")
    assert result.stdout == ""
    assert result.stderr == "error: invalid expression\n"
    assert result.returncode == 0


def test_non_utf8_byte_rejected():
    result = run_bytes(b"\xff\n2+2\n")
    assert result.stdout == b"4\n"
    assert result.stderr == b"error: invalid expression\n"
    assert result.returncode == 0


def test_call_of_non_callable_rejected():
    # CPython's compiler emits a SyntaxWarning for the call of an int literal on
    # stderr, ahead of the calculator's own line, on every interpreter measured here
    # (3.11.18, 3.13 and 3.14), and no line at all where it does not, so the warning
    # is filtered out and the remaining stderr must be exactly one error line.
    result = run("2(3)\n")
    assert result.returncode == 0
    assert result.stdout == ""
    assert "Traceback" not in result.stderr
    lines = [
        line
        for line in result.stderr.splitlines()
        if not line.startswith("<string>:1: SyntaxWarning:")
    ]
    assert lines == ["error: invalid expression"]
