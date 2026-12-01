# Calculator

An arithmetic filter: it reads one expression per line from standard input, writes each
result to standard output, and writes a single `error: ...` line to standard error for
every line it declines to evaluate. Python 3.11 target (any 3.9+ interpreter works),
standard library only, no build step.

## Invocation

Run it from the repository root:

```console
python3 calculator.py
```

No arguments, no command-line flags, no environment variables and no configuration file.
It reads expressions from standard input, one per line, until end of input:

```console
$ printf '2 + 3 * 4\n7 / 2\n' | python3 calculator.py
14
3.5
```

Every line is written as soon as it is computed, so the script composes inside shell
pipelines.

## Supported operations

- Binary operators `+`, `-`, `*`, `/`, `%`, exponentiation written `**`, and floor
  division `//`, which rounds toward minus infinity (`5//2` is `2`, `-7//2` is `-4`).
- Parentheses `(` and `)` for grouping.
- Unary `+` and `-`.
- Integer literals (`0`, `42`) and decimal literals (`3.5`), including a leading or
  trailing dot (`.5` is `0.5`, `5.` is `5.0`) when the line is otherwise a valid
  expression.
- Whitespace between tokens: spaces, tabs and form feeds. Other Unicode whitespace,
  such as a non-breaking space, is rejected with `error: invalid expression`.

A line qualifies only if every character is a digit `0-9`, a `.`, whitespace, or one of
`+ - * / % ( )`. Any line containing a character outside that set — letters, names,
variables, quotes, brackets — is rejected with `error: invalid expression` and never
reaches the evaluator.

## Input/output contract

**Standard output** carries exactly one line per evaluated expression: the `repr()` of the
`int` or `float` result, with a single trailing newline, flushed as it is produced.

| Expression | stdout |
| --- | --- |
| `2 + 3 * 4` | `14` |
| `(1+2)*3` | `9` |
| `7 / 2` | `3.5` |
| `2 ** 10` | `1024` |
| `10 % 3` | `1` |
| `-4 + 1` | `-3` |
| `.5` | `0.5` |
| `5.` | `5.0` |
| `4/2` | `2.0` |
| `-0.0` | `-0.0` |

Division yields a float, so `4/2` prints `2.0`, and a negatively signed zero prints as
`-0.0`.

**Standard error** carries the filter's verdict: one line per rejected or failed
expression, in the form `error: <reason>`, where `<reason>` is exactly
`invalid expression` or `division by zero`. That line is the only one the filter writes
for the expression. One class of character-legal line — a call of something that is not
a function, such as `2(3)` — can also make the interpreter write warning lines of its
own ahead of that line, as described under Known limitation.

| Expression | stderr |
| --- | --- |
| `1/0`, `1.0/0`, `1/(2-2)`, `1%0`, `0**-1` | `error: division by zero` |
| `2 +`, `5 5`, `__import__("os").system("id")`, `()` | `error: invalid expression` |

Division or modulo by zero, including the parenthesised and exponentiation forms above,
gives `error: division by zero`. Everything else — an illegal character, malformed
arithmetic such as `2 +` or `5 5`, a non-arithmetic result — gives
`error: invalid expression`.

Blank and whitespace-only lines are ignored: nothing is written to either stream for them.

The exit status is `0` whenever end of input is reached, however many lines failed,
including empty input, as long as every write succeeds.

Results and errors appear in input order. The filter writes only result lines and
`error: ...` lines: for every line it processes, no prompt, banner, echo of input,
progress text or traceback comes from it. Outside that per-line handling, a write that
fails is the interpreter's to report. A write fails when it reaches an output device that
accepts no more bytes, or a pipe whose reader has already exited, as happens when a
consumer stops reading before end of input. The pipe case needs the filter still to have
bytes to write after that reader is gone, so a stream short enough to be written in full
into the pipe buffer before the exit is noticed completes normally: every write succeeds,
the filter exits `0` and standard error stays empty. When a write does fail, the
interpreter leaves a `BrokenPipeError` or `OSError` traceback on standard error and the
filter exits with a non-zero status. A closed standard descriptor changes the streams as
described under Known limitation.

## Known limitation

Accepted limitations of a two-line filter, not defects:

- **Very large integer exponentiation is computed, not rejected.** There is no size guard,
  so an input on the scale of `9**9**9` can run for a very long time or exhaust memory.
- **A result whose decimal form exceeds 4300 digits cannot be formatted.** On Python 3.11
  and on 3.9.14+ and 3.10.7+, such a result is reported as `error: invalid expression`,
  because the conversion raises `ValueError` inside the guarded region. On Python
  3.9.0–3.9.13 and 3.10.0–3.10.6 the full integer is printed instead, because those patch
  releases carry no conversion limit.
- **A call of something that is not a function makes CPython warn first.** A line such as
  `2(3)`, `2 (3)`, `(2)(3)`, `2( 3 )`, `()()` or `2.5(3)` passes the character check and
  is handed to the evaluator, and CPython then writes a warning line of its own to
  standard error for each such call the compiler can see in the line, ahead of the
  filter's single `error: invalid expression` line:
  `<string>:1: SyntaxWarning: 'int' object is not callable; perhaps you missed a comma?`
  for the integer forms, so `2(3)+2(3)` writes that line twice. The quoted type names
  the type of the value being called: `float` for `2.5(3)`, `tuple` for `()()`, and
  `int` for the integer forms; where the compiler folds `(-1)**0.5` to a complex
  constant, `complex` for `((-1)**0.5)(3)`. The warning appears on Python 3.8 and
  later, including the 3.9 and 3.10 interpreters this project supports. The filter
  still writes no byte to standard output, keeps going and exits `0`. The warning
  cannot be turned off here: suppressing it needs the `warnings` module, and the
  program imports only `sys` and `re`.
- **Closed standard descriptors change the streams.** The program takes the three standard
  streams as they are handed to it and never checks that one is open, so a closed
  descriptor becomes `None` and these effects follow: with standard input closed (`0<&-`)
  the program stops at start-up with an `AttributeError` traceback and a non-zero exit
  status instead of reading nothing; with standard error closed (`2>&-`) a rejected line's
  `error: ...` message is written to standard output; with standard output closed (`1>&-`)
  results are dropped silently.
- **A write that fails is reported by the interpreter.** A write fails when it reaches an
  output device that accepts no more bytes, as `> /dev/full` does on the first write, or a
  pipe whose reader has already exited, as happens when a consumer such as `head -1` stops
  reading before end of input. The pipe case needs the filter still to have bytes to write
  after that reader is gone, so a stream short enough to be written in full into the pipe
  buffer before the exit is noticed completes normally: every write lands in the buffer,
  the filter exits `0` and standard error stays empty. When a write does fail, the
  interpreter reports a `BrokenPipeError` or `OSError` traceback on standard error and the
  filter exits with a non-zero status. Handling it would need an `os` import or an open
  file for the failing stream, and the program imports only `sys` and `re` and opens
  nothing.

## Running the tests

From the repository root:

```console
python3 -m pytest -q
```

The project's single test-time dependency, from PyPI, is `pytest==8.4.2`:

```console
python3 -m pip install pytest==8.4.2
```

That pin is the newest pytest release whose `requires-python` still covers the project's
Python 3.9 floor; pytest 9.x requires Python 3.10 or newer. A newer 9.x that is already
installed runs the same suite unchanged, because the suite uses only
`pytest.mark.parametrize` and plain assertions. This README is where the pin lives
because the repository deliberately has no dependency manifest.

**The pinned release has a known temporary-directory advisory.** `pytest==8.4.2` is
affected by CVE-2025-71176 (also GHSA-6w46-j5rx-g56g and PYSEC-2026-1845): pytest
creates its temporary root in a predictable `pytest-of-<user>` directory, so another
local user on the same machine can interfere with it (CWE-379, CVSS 3.1 base score
6.8), which is a local denial of service and, where that directory is shared, a
possible privilege gain. The first release carrying the fix is 9.0.3, and every pytest
9.x release requires Python 3.10 or newer, so no fixed release can be installed on this
project's Python 3.9 floor and the pin above stays at 8.4.2.

Only a test run that uses pytest's temporary-directory fixtures — `tmp_path`,
`tmp_path_factory`, `tmpdir` or `tmpdir_factory` — creates that directory. This suite
uses none of them: every behavioural test drives `calculator.py` as a subprocess and the
two tests that read the file open nothing else, so running it creates no temporary
directory at all. For any test run that does use them, give pytest a private temporary
root that no other user can reach:

```console
PYTEST_DEBUG_TEMPROOT=$(mktemp -d) python3 -m pytest -q
```

`python3 -m pytest -q --basetemp=<dir>` relocates the temporary root the same way, at
the price of clearing `<dir>` before every run. On Python 3.10 or newer,
`python3 -m pip install "pytest>=9.0.3"` removes the exposure outright; the program
itself still runs on 3.9.
