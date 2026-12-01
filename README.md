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

- Binary operators `+`, `-`, `*`, `/`, `%`, and exponentiation written `**`.
- Parentheses `(` and `)` for grouping.
- Unary `+` and `-`.
- Integer literals (`0`, `42`) and decimal literals (`3.5`), including a leading or
  trailing dot (`.5` is `0.5`, `5.` is `5.0`) when the line is otherwise a valid
  expression.
- Arbitrary whitespace between tokens.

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

**Standard error** carries exactly one line per rejected or failed expression, in the form
`error: <reason>`, where `<reason>` is exactly `invalid expression` or `division by zero`
and nothing else.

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
including empty input.

Results and errors appear in input order. No prompt, banner, echo of input, progress text
or traceback is written to any stream.

## Known limitation

Two accepted limitations of a two-line filter, not defects:

- **Very large integer exponentiation is computed, not rejected.** There is no size guard,
  so an input on the scale of `9**9**9` can run for a very long time or exhaust memory.
- **A result whose decimal form exceeds 4300 digits cannot be formatted.** On Python 3.11
  and on 3.9.14+ and 3.10.7+, such a result is reported as `error: invalid expression`,
  because the conversion raises `ValueError` inside the guarded region. On Python
  3.9.0–3.9.13 and 3.10.0–3.10.6 the full integer is printed instead, because those patch
  releases carry no conversion limit.

## Running the tests

From the repository root:

```console
python3 -m pytest -q
```

The project's single test-time dependency is `pytest==8.4.2`:

```console
python3 -m pip install pytest==8.4.2
```

That pin is the newest pytest release whose `requires-python` still covers the project's
Python 3.9 floor; pytest 9.x requires Python 3.10 or newer. A newer 9.x that is already
installed runs the same suite unchanged, because the suite uses only
`pytest.mark.parametrize` and plain assertions. This README is where the pin lives
because the repository deliberately has no dependency manifest.
