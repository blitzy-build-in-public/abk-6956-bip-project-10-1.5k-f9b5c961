# 1. Executive Summary

## 1.1 Project Overview

An arithmetic filter for the shell: one Python file, `calculator.py`, reads one expression per line from standard input, writes `repr()` of each result to standard output, and writes a single `error: <reason>` line to standard error for every line it declines to evaluate. It serves shell and scripting users doing arithmetic in pipelines, and CI harnesses driving a program with fixed input. Scope is the whole artefact: three files, standard library only, no build step, no service, no configuration, and a two-non-blank-line cap on the implementation file.

## 1.2 Completion Status

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {'pie1': '#5B39F3', 'pie2': '#FFFFFF', 'pieStrokeColor': '#B23AF2', 'pieOuterStrokeColor': '#B23AF2'}}}%%
pie title Project Completion — 82% Complete
    "Completed Work (27h)" : 27
    "Remaining Work (6h)" : 6
```

| Metric | Hours |
| --- | --- |
| Total Hours | 33 |
| Completed Hours (Baseline: Human with agentic-assist) | 27 |
| Remaining Hours | 6 |

Completion covers specification-scoped work only: 27 completed hours ÷ (27 + 6) hours = 81.8%, stated as **82% complete**.

## 1.3 Key Accomplishments

- [x] Two-line filter meeting the cap exactly (`grep -cve '^[[:space:]]*$' calculator.py` → `2`), with every operator, precedence, grouping and `repr()` form verified.
- [x] A character allowlist before evaluation and an empty `__builtins__` behind it; the injection payload is rejected with no side effect.
- [x] Only the two permitted error messages, the loop continuing after every failure, and exit status `0`.
- [x] Input-order output with a per-line flush on both streams, verified on a merged pipe.
- [x] A replacing stdin decode policy, so an undecodable byte is rejected like any other malformed line.
- [x] A 52-case pytest suite driving the shipped file as a process, bounding each run at 60 seconds.
- [x] Documentation of invocation, operators, the stream contract, five accepted limitations and the pinned test dependency.
- [x] Byte-identical behaviour on Python 3.11.18, 3.13.18 and 3.14.4.

## 1.4 Critical Unresolved Issues

Five of the 36 requirements remain open: four accepted with a documented caveat, one a validation the environment could not exercise.

| Issue | Impact | Owner | ETA |
| --- | --- | --- | --- |
| A character-legal call of a non-callable (`2(3)` and its forms) makes CPython write a `SyntaxWarning` line to stderr ahead of the filter's single error line | Stderr parsers must tolerate one extra line for that input class; stdout stays empty and the exit status stays `0` | Codebase owner (decision) | At review — 1h |
| A write that fails (early-closed pipe, `/dev/full`) leaves the interpreter's `BrokenPipeError`/`OSError` traceback and a non-zero status | A consumer that stops reading early sees a traceback and a non-zero pipeline status instead of `0` | Operator / consumer | Documented; no change possible inside the two-line cap |
| Closed standard descriptors are not handled: closed stdin stops at start-up with a traceback and exit `1`, closed stderr sends a rejection message to stdout, closed stdout drops results | Misleading streams when a caller wires only part of the process interface | Deployer | Wire all three streams at the call site |
| The pinned `pytest==8.4.2` carries CVE-2025-71176, and no fixed release installs under the project's Python 3.9 floor | Local temporary-directory exposure in test runs that use pytest's temporary-directory fixtures; this suite uses none | Developer / CI maintainer | 2h |
| The Python 3.9 and 3.10 interpreters have never executed the suite or the acceptance commands | The supported-floor claim rests on construct selection and on identical behaviour at 3.11, 3.13 and 3.14, not on a run at the floor | Developer with host access | 3h |

## 1.5 Access Issues

No access issues identified: no permission beyond the checkout, no credentials, no service endpoint, no port and no external system are needed.

## 1.6 Recommended Next Steps

1. **[Medium]** Provision Python 3.9 and 3.10; run the suite and the acceptance commands on each (3h).
2. **[Medium]** Run the suite under a private temporary root, or adopt `pytest>=9.0.3` on a Python 3.10+ runner (2h).
3. **[Low]** Sign off the three documented stream-boundary limitations, or amend the size cap and import rule to close them (1h).
4. **[Low]** Add a CI job running `python3 -m pytest -q`, so the cap and all 52 cases are enforced on every change.
5. **[Low]** Bound input length or runtime in the pipeline that hosts the filter, since exponentiation is unbounded by design.

# 2. Project Hours Breakdown

## 2.1 Completed Work Detail

| Component | Hours | Description |
| --- | --- | --- |
| `calculator.py` — the filter | 8 | The whole product in two non-blank lines: the stdin line loop, the character allowlist, evaluation under an empty `__builtins__` namespace, the exact `int`/`float` result guard, `repr()` formatting, the two-message error taxonomy, the replacing decode policy, the single flushed write site per line, and the encoding work that meets the two-line cap without losing the per-line handler. |
| `tests/test_calculator.py` — the suite | 9 | Harness (`ROOT`, `run()`, `run_bytes()`, a 60-second bound on every filter run), a 16-row states table, eleven criterion cases covering criteria 1–7, two allowlist-discrimination cases, the merged-pipe ordering case, twenty-two undetermined-input cases, the byte-based size-cap guard and the repository-content inventory. 52 cases, all passing. |
| `README.md` — documentation | 6 | Invocation, operators (including floor division and the exact whitespace rule), the input/output contract with a ten-row result table and the two-message stderr rule, five accepted limitations, the `pytest==8.4.2` pin with its registry and rationale, and the temporary-directory advisory with its three routes. |
| Acceptance verification evidence | 4 | Criteria 1–8 plus the ordering rule, the states and undetermined-input tables, and the boundary probes (early-closed pipe, `/dev/full`, closed descriptors, large results) executed on Python 3.11.18, 3.13.18 and 3.14.4. |
| **Total** | **27** | |

## 2.2 Remaining Work Detail

| Category | Hours | Priority |
| --- | --- | --- |
| Interpreter-floor validation — provision Python 3.9 and 3.10, run the 52-case suite and every acceptance command on both, and record the large-result behaviour at 3.9.0–3.9.13 and 3.10.0–3.10.6 against 3.9.14+/3.10.7+ | 3 | Medium |
| Dependency-safety closure — run the suite under a private temporary root wherever `pytest==8.4.2` stays, or adopt `pytest>=9.0.3` on a Python 3.10+ runner and drop the 3.9 pin with it | 2 | Medium |
| Specification sign-off — accept the three documented stream-boundary limitations (interpreter warning line, failing write, closed descriptors) or amend the size cap and import rule to close them | 1 | Low |
| **Total** | **6** | |

# 3. Test Results

Every figure below comes from a run of `.venv/bin/python -m pytest -q` from the repository root on Python 3.11.18 with pytest 8.4.2: **52 collected, 52 passed, 0 failed, 0 skipped, 0 xfailed, 52 passed in 0.70 s**. The same suite passes in 0.84 s under Python 3.13.18 with pytest 9.2.0. The project ships no coverage tool, so the coverage column states how much of the documented behaviour table each area covers rather than a line percentage.

| Area / Category | Framework | Tests | Passed | Failed | Coverage | What This Proves |
| --- | --- | --- | --- | --- | --- | --- |
| Arithmetic, precedence, grouping, unary signs, literals and `repr()` formatting | pytest 8.4.2, driving `calculator.py` as a subprocess | 17 | 17 | 0 | 16 of 16 documented states-table rows | Every documented arithmetic form prints exactly the documented `repr()` on stdout with empty stderr and exit `0`. |
| Size cap and single-implementation-file rule | pytest, reading `calculator.py` and the repository index | 2 | 2 | 0 | both clauses of the cap criterion | `calculator.py` holds 2 non-blank lines and is the only `.py` file outside `tests/`, so the cap cannot regress silently. |
| Input safety: character allowlist ahead of evaluation, empty `__builtins__` behind it | pytest, subprocess | 3 | 3 | 0 | the injection payload plus two payloads that would print a result if evaluated unchecked | Characters outside the allowlist never reach the evaluator, and the injection line produces no side effect while the run continues. |
| Error taxonomy, continue-after-error, empty input and no-traceback guarantee | pytest, subprocess | 7 | 7 | 0 | four zero-divisor forms, two malformed lines, two blank lines, empty stdin, four traceback captures | Every failure produces exactly one of the two permitted messages, blank lines stay silent, empty input exits `0`, and no traceback surfaces. |
| Output ordering and per-line flush | pytest, both streams merged onto one pipe | 1 | 1 | 0 | results and errors on a single pipe | Each line reaches a reader in input order, so the filter composes inside pipelines. |
| Undetermined-input decisions: type guard, decimal forms, grammar-illegal lines, zero to a negative power, float overflow, large integers, non-breaking space, CRLF, non-UTF-8 byte, deep nesting, non-callable call | pytest, subprocess and byte-mode subprocess | 22 | 22 | 0 | 22 of the 22 documented undetermined-input decisions | Each edge case behaves exactly as documented, including the undecodable byte that must not end the run. |

**Not Covered**

- Python 3.9 and 3.10 execution. No interpreter below 3.11 is available on the verification host, so the supported-floor claim rests on construct selection (`re.fullmatch`, `TextIOWrapper.reconfigure`, `print(flush=True)`, an empty `__builtins__` mapping) and on identical behaviour at 3.11.18, 3.13.18 and 3.14.4. Run the suite and the acceptance commands on both before release.
- The warning-free interpreter branch for `2(3)`. Every interpreter available emits CPython's `SyntaxWarning`, so the suite's filtered assertion is exercised only with the warning present; on an interpreter that emits none, the same assertion reduces to a single-line comparison.
- Large-result formatting on 3.9.0–3.9.13 and 3.10.0–3.10.6, where the integer-string conversion limit does not exist and a result above 4300 digits prints in full instead of printing `error: invalid expression`.
- `9**9**9`-scale exponentiation, which is never executed because the computation is unbounded by design.
- Process-level wiring: closed standard descriptors and failing writes are documented behaviours, but no test asserts them — they are boundary conditions outside the three-stream contract. A human should confirm the calling pipeline always wires stdin, stdout and stderr, and should read the stream to the end rather than relying on the exit status when a consumer may stop early.

# 4. Runtime Validation & UI Verification

The product has no screen, no HTTP surface and no external integration: its entire interface is standard input, standard output, standard error and the exit status. Every flow below was driven through the shipped `calculator.py` as a separate process, on Python 3.11.18 and again on 3.13.18 and 3.14.4.

- ✅ **Start-up and the primary arithmetic flow** — `printf '2 + 3 * 4\n(1+2)*3\n7 / 2\n' | python3 calculator.py` → `14`, `9`, `3.5`, empty stderr, exit `0` on all three interpreters.
- ✅ **Interactive use and end of input** — one expression per line until Ctrl-D; input ending without a final newline and input using CRLF line endings both evaluate normally.
- ✅ **Error recovery across a mixed stream** — arithmetic, a blank line, division by zero, an injection attempt and a malformed line in one stream: every line produced its outcome in input order, two distinct messages only, exit `0`.
- ✅ **Injection containment** — `__import__("os").system("id")` produced one `error: invalid expression`, no `uid=`/`gid=` in any stream, and the next line still evaluated to `4`.
- ✅ **Undecodable stdin byte** — a `\xff` byte was rejected as `error: invalid expression` and the following line evaluated, with no traceback and exit `0`.
- ✅ **Size cap and repository inventory** — the cap command prints `2`, the file is 417 bytes, and the tracked inventory is exactly the three files.
- ✅ **Consumer that stops reading after a short stream** — a five-line stream into `head -1` returned `PIPESTATUS 0 0 0` with empty stderr, exactly as the documentation states.
- ⚠ **Partial: a write that fails** — a 200,000-line stream into `head -1` and a write to `/dev/full` both leave the interpreter's `BrokenPipeError`/`OSError` traceback on stderr and a non-zero filter status (120). This is the documented boundary: suppressing it needs an `os` import the specification excludes.
- ⚠ **Partial: closed standard descriptors** — closed stdin stops at start-up with an `AttributeError` traceback and exit `1`; closed stderr sends a rejected line's message to stdout; closed stdout drops results silently. Documented, not guarded, because guarding would change the two byte-fixed lines.
- ⚠ **Partial: interpreter warning line** — a character-legal call of a non-callable such as `2(3)` draws one `<string>:1: SyntaxWarning: 'int' object is not callable; perhaps you missed a comma?` line ahead of the filter's own error line, per call, on every interpreter measured.

Nothing failed at runtime. Never exercised: Python 3.9 and 3.10 (no such interpreter available), the large-result branch on the early 3.9 and 3.10 patch releases, and `9**9**9`-scale exponentiation, which is deliberately never run because the computation is unbounded. No UI verification applies, and no browser, service, database, container or network path exists to verify.

# 5. Compliance & Quality Review

## 5.1 Compliance Matrix

| Deliverable | Benchmark | Status | Progress |
| --- | --- | --- | --- |
| `calculator.py` — implementation and size cap | Size discipline: two non-blank lines, one implementation file, no scaffolding | PASS | 100% |
| Input validation order | Correctness: blank check → character allowlist → evaluation under an empty `__builtins__` → exact `int`/`float` guard → formatting inside the guard | PASS | 100% |
| Error taxonomy and stream contract | Correctness: exactly `error: invalid expression` and `error: division by zero`, one line per failed expression | PASS, one documented caveat (interpreter warning line) | 95% |
| Injection resistance | Security: no untrusted input reaches a name, attribute or import; no side effect | PASS | 100% |
| Result formatting | Correctness: `repr()` of the result, locale-independent, byte-stable | PASS | 100% |
| Output ordering and per-line flush | Integration: results and errors reach a piped reader in input order | PASS | 100% |
| Determinism and interpreter parity | Portability: identical bytes on every supported interpreter | PASS on 3.11.18, 3.13.18 and 3.14.4; the 3.9/3.10 floor is unexercised | 85% |
| `tests/test_calculator.py` — coverage and reachability | Test quality: every documented behaviour asserted against the shipped process, no reimplementation | PASS | 100% |
| Test harness robustness | Test quality: fail-fast on a looping filter, locale-independent I/O, cap and inventory guards | PASS | 100% |
| `README.md` — documentation accuracy | Documentation: every claim true of the program, all required items present | PASS | 100% |
| Dependency discipline | Supply chain: standard library at runtime, one pinned test-time package | PASS, with an open advisory on the pin | 90% |

## 5.2 AAP & Rule Divergences and Gaps

No user-specified rules are in force for this project, so every divergence below is against the technical specification. Nine departures exist; the first three need an owner's decision, the other six are settled in the delivered files and need no further work.

| What the AAP/Rule Required | What Was Delivered Instead | Why It Diverged | Impact | Remediation |
| --- | --- | --- | --- | --- |
| Standard error never carries a warning, and a failed expression yields exactly one error line (`§0.6.3`) | A character-legal call of a non-callable (`2(3)`, `2 (3)`, `(2)(3)`, `()()`, `2.5(3)`) also draws CPython's `<string>:1: SyntaxWarning: '<type>' object is not callable; perhaps you missed a comma?` line ahead of the filter's single line (`README.md:112-125`) | The implementation file is fixed at two non-blank lines and 417 bytes (`§0.6.4`) and may import only `sys` and `re` (`§0.4`), so the only suppression path — the `warnings` module — is excluded | Two stderr lines for one input line in that class; stdout stays empty and the exit status stays `0` | Accept and keep documented, or amend the size cap and import rule so the warning can be suppressed |
| Exit status `0` on every path the program chooses (`§0.6.3`), with a closed-pipe pipeline status of `141` recorded as the boundary (`§0.5.3`) | A write that fails leaves the interpreter's `BrokenPipeError`/`OSError` traceback on stderr and a non-zero status — measured `120` — documented as a plain "non-zero status" (`README.md:88-99`, `README.md:133-143`) | Suppression needs an `os` import or an opened file for the failing stream, both excluded by `§0.5.3` and `§0.8.2` | A consumer that stops reading early sees a traceback and a non-zero pipeline status | Documented and conditional; no change possible inside the two-line cap |
| The only interfaces are the three standard streams and the exit code (`§0.3.3`), assumed open | Closed descriptors are unguarded: closed stdin stops at start-up with an `AttributeError` traceback and exit `1`; closed stderr sends a rejection message to stdout; closed stdout drops results silently (`README.md:126-132`) | Guarding the streams would rewrite the byte-fixed lines, and the condition lies outside the contract the specification defines | Misleading streams in a caller that wires only part of the process interface | Documented; wire all three streams at the call site |
| The documented operator table is `+ - * / % **` (`§0.6.5`) | The README also documents floor division `//`, with its rounding direction and two measured examples (`README.md:30-31`) | `//` is two admitted `/` characters and its `int`/`float` result is printed, and the documentation may not deny behaviour the program has (`§0.6.1`) | None; the operator list is wider and accurate | None |
| "Arbitrary whitespace between tokens is admitted" (`§0.6.2`) | The README states that spaces, tabs and form feeds separate tokens and that other Unicode whitespace, such as a non-breaking space, is rejected (`README.md:37-38`) | The allowlist's `\s` admits a non-breaking space while CPython's tokenizer refuses it, and the specification's own behaviour table records that rejection (`§0.9.2`) | None; the documentation matches the program | None |
| The two file-reading tests "run nothing" (`§0.9.3`) | The single-implementation-file test inventories `git ls-files` as a subprocess and falls back to a visible-file scan when git is unavailable (`tests/test_calculator.py:115-143`) | The requirement names repository content rather than the working tree, and every checkout carries an untracked virtual environment | None on reachability; no test evaluates an expression itself | None |
| Every behavioural assertion compares exact stdout, exact stderr and the return code (`§0.13.2`) | Four of 26 behavioural tests assert a property instead: the traceback probe, the unlimited branch of the large-integer case, the non-callable case after the warning line is dropped, and the merged-pipe ordering case (`tests/test_calculator.py:1-11`, `:208-223`, `:313-331`, `:367-381`) | The acceptance table prescribes the traceback probe's form (`§0.9.1` row 7), and the large-result behaviour varies by interpreter (`§0.5.3`) | Assertion strength is preserved by pinning message count and text rather than only the last line | None; the suite's docstring states the exception set |
| The suite's interfaces are `ROOT` and `run(text)` (`§0.6.1 B`) | The suite adds `run_bytes(data)` and a module-level `TIMEOUT = 60` (`tests/test_calculator.py:24`, `:41-50`) | The undecodable-byte payload cannot travel through text mode, and a filter that looped must fail the suite rather than stall it | Additive only; no assertion, literal or test name changed | None |
| The states table has 15 rows (`§0.9.2`) | The table carries 16 rows, adding `+3 + -2` for unary plus (`tests/test_calculator.py:60`) | The operator requirement enumerates unary `+` while the table omitted it, so it would otherwise be untested | Broader coverage of a documented operator | None |

**Character-legal calls of a non-callable.** The one requirement the program cannot meet is the absence of a warning on stderr. For input of the shape `<number>(<expression>)`, CPython compiles a call of a constant and writes its own warning line, once per call it can see, before the filter's verdict: `2(3)` produces two stderr lines and `2(3)+2(3)` three. The filter's own output is unaffected — no stdout byte, `error: invalid expression`, exit `0` — and the class is disclosed in `README.md:112-125` with the exact text, the per-call count and the type names that vary by form. Closing it would mean either rewriting the two lines that `calculator.py` is fixed to, or importing `warnings`. The decision for the owner is to accept the disclosure or amend the size and import constraints; the last verification pass confirmed the behaviour on Python 3.11.18, 3.13.18 and 3.14.4.

**Failing writes and the exit status.** When a consumer stops reading before the input ends, a write eventually reaches a pipe with no reader and the interpreter surfaces it: a `BrokenPipeError` traceback on stderr and a non-zero filter status. Measurement puts the filter's status at `120` where the specification records `141`, which is why the README states a non-zero status rather than a number. A stream short enough to be written in full into the pipe buffer before the exit is noticed completes normally with exit `0` and empty stderr — five lines into `head -1` did so in every attempt, while 200,000 lines did not in any. Suppressing the failure needs an `os` import or an opened file, both excluded; the owner decides whether that constraint stands.

**Closed standard descriptors.** The program takes the three streams as handed to it and never checks that one is open. With standard input closed it stops at line 1 with `AttributeError: 'NoneType' object has no attribute 'reconfigure'` and exit `1`; with standard error closed a rejected line's message lands on standard output; with standard output closed results vanish and the status stays `0`. `README.md:126-132` states all three effects. A guard would change the bytes the file is fixed to, so the practical remedy is at the call site: wire all three streams. The owner should accept the documented behaviour or relax the constraint that prevents a guard.

# 6. Risk Assessment

| Risk | Category | Severity | Probability | Mitigation | Status |
| --- | --- | --- | --- | --- | --- |
| Unbounded integer exponentiation: a `9**9**9`-scale line is computed rather than rejected, so a hostile or accidental input can consume unbounded CPU and memory (`calculator.py:2`) | Technical | Medium | Medium | Impose a line-length or runtime bound in the pipeline that hosts the filter; the limit is documented at `README.md:105-106` | Open — accepted limitation |
| The Python 3.9 and 3.10 floor is unexercised, and the large-result behaviour differs by patch release (full integer on 3.9.0–3.9.13 and 3.10.0–3.10.6, `error: invalid expression` from 3.9.14/3.10.7) | Technical | Low | Low | Run the suite and the acceptance commands on both interpreters and record the split | Open — 3h task |
| A future edit adds a third non-blank line or a second implementation file and the cap fails only when someone runs the suite | Technical | Low | Low | The suite's byte-based cap test and repository inventory fail first; add a CI job that runs `python3 -m pytest -q` | Accepted — guard present |
| The pinned `pytest==8.4.2` carries CVE-2025-71176 (predictable `pytest-of-<user>` temporary root, CWE-379, CVSS 6.8) and no fixed release installs under the 3.9 floor | Security | Medium | Low | Run the suite under `PYTEST_DEBUG_TEMPROOT=$(mktemp -d)` or `--basetemp`, or adopt `pytest>=9.0.3` on a 3.10+ runner; the exposure needs a temporary-directory fixture, and this suite uses none (`README.md:165-188`) | Open — 2h task |
| Safety rests on the character allowlist plus an empty `__builtins__` mapping rather than an AST whitelist, so the boundary's integrity depends on the allowlist staying as written | Security | Medium | Very low | Treat `[0-9.+\-*/%()\s]+` and `{'__builtins__':{}}` as frozen; re-run the injection and gate-discrimination payloads if either is ever widened | Accepted — verified |
| A consumer that stops reading early sees a `BrokenPipeError`/`OSError` traceback and a non-zero status, which can read as a filter defect | Operational | Low | Medium | Read the stream to the end, or ignore the pipeline status for a deliberately truncated consumer; behaviour documented at `README.md:88-99` and `:133-143` | Accepted — documented |
| Closed standard descriptors change the observable behaviour (start-up failure with exit `1`, messages on stdout, silent drops) | Operational | Low | Low | Wire all three streams at the call site; behaviour documented at `README.md:126-132` | Accepted — documented |
| Downstream stderr parsers may assume one line per input line and miss the interpreter's `SyntaxWarning` line for the `2(3)` class | Integration | Low | Medium | Parse stderr by the `error: ` prefix rather than by line count; the exact warning text and the varying type names are documented at `README.md:112-125` | Open — owner decision |

# 7. Visual Project Status

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {'pie1': '#5B39F3', 'pie2': '#FFFFFF', 'pieStrokeColor': '#B23AF2', 'pieOuterStrokeColor': '#B23AF2'}}}%%
pie title Project Hours Breakdown
    "Completed Work (27h)" : 27
    "Remaining Work (6h)" : 6
```

**Remaining work by category** (total 6h, matching Section 2.2)

| Category | Hours | Priority |
| --- | --- | --- |
| Interpreter-floor validation (Python 3.9 and 3.10) | 3 | Medium |
| Dependency-safety closure for the pinned pytest release | 2 | Medium |
| Specification sign-off on the three documented stream boundaries | 1 | Low |
| **Total** | **6** | |

**Priority distribution of all tracked work**

| Priority | Items | Hours |
| --- | --- | --- |
| High | 0 | 0 |
| Medium | 2 | 5 |
| Low | 1 | 1 |
| Completed | 4 completed work components | 27 |

# 8. Summary & Recommendations

The project delivers exactly what it set out to deliver: a one-file arithmetic filter that reads expressions from standard input, writes `repr()` results to standard output, writes one `error: <reason>` line to standard error for every line it declines, continues after every failure and exits `0` at end of input. `calculator.py` meets the two-non-blank-line cap exactly — the file is 417 bytes and the cap command prints `2` — and is the only implementation file in the repository. The two-layer input boundary holds: a character allowlist decides what reaches the evaluator, an empty `__builtins__` namespace decides what a line could reach if it did, and the injection payload is rejected with no side effect while the run continues. **Project completion against the specification is 82%**: 27 of 33 hours, with the remaining 6 hours in two validation tasks and one sign-off rather than in missing capability.

| Measure | Result |
| --- | --- |
| Specification completion | 82% (27h completed of 33h total) |
| Requirements met | 32 met, 4 partially met, 0 not started — 36 total |
| Test suite | 52 collected, 52 passed, 0 failed, 0 skipped in 0.70 s |
| Acceptance criteria | 8 of 8 produce their documented bytes, plus the ordering rule |
| Size discipline | 2 non-blank lines, 417 bytes, one implementation file |
| Interpreter parity | Byte-identical on Python 3.11.18, 3.13.18 and 3.14.4 |
| Runtime dependencies | None beyond the standard library; one pinned test-time package |

What remains is evidence, not function. The suite and the acceptance commands have never run on Python 3.9 or 3.10, so the supported-floor clause rests on construct selection and on identical behaviour at three newer interpreters; three hours of provisioning and execution close that gap. The pinned test runner carries a disclosed temporary-directory advisory that no fixed release clears under the 3.9 floor, so the exposure is closed either by running the suite under a private temporary root or by moving to a Python 3.10+ runner with `pytest>=9.0.3`; that is two hours. The third item is a decision, not engineering: three stream-boundary behaviours — the interpreter's warning line for a character-legal call of a non-callable, the failing-write traceback, and closed descriptors — are documented and cannot be changed without relaxing the two-line cap or the `sys`/`re`-only import rule.

The critical path to production is therefore short and flat: run the suite on the floor interpreters, set the test command or the runner so the dependency advisory stops applying, and record the decision on the three documented boundaries. Nothing on that path touches `calculator.py`, which is frozen by design. Adoption itself needs no build step, no container, no configuration and no credentials — a checkout and a `python3` invocation are the whole deployment.

Production readiness is strong within the scope the artefact claims. The behaviour is deterministic and byte-stable across interpreters, every documented decision is asserted from outside the process, and the size cap is guarded by the suite rather than by convention. The residual risks are the ones the design accepts on purpose: unbounded exponentiation input, and the process-boundary behaviours listed above. Teams that pipe untrusted input should bound line length or runtime upstream; teams that parse standard error should key on the `error: ` prefix rather than on line count.

# 9. Development Guide

## System Prerequisites

- **Python 3.11** as the target — verified with `/usr/bin/python3.11 --version` → `Python 3.11.18`. Any 3.9+ interpreter is intended to work; `Python 3.13.18` and `Python 3.14.4` were verified byte-identical.
- **pytest 8.4.2**, test-time only.
- A POSIX shell and `git`. Nothing else: no compiler, no build tool, no manifest, no package to install, no database, broker, cache, container or network access, and no environment variable or credential.

## Environment Setup

Run every command from the repository root.

```bash
cd /path/to/checkout
/usr/bin/python3.11 -m venv .venv
.venv/bin/python -m pip install pytest==8.4.2
.venv/bin/python -m pytest --version
```

The last command must print `pytest 8.4.2`. Substitute `python3` for `/usr/bin/python3.11` on any host whose default interpreter is 3.9 or newer. Keep the virtual environment inside the checkout but out of version control: the repository deliberately has no `.gitignore`, so stage only the three tracked paths when committing.

There is no dependency installation for the product itself — no `pip install .`, no build, no packaging. The pin above is the only installation step, and the repository has no manifest to carry it, which is why the README records it.

## Application Startup

The program is a filter: it takes no arguments, reads standard input until end of input, and exits `0`.

```bash
# Piped input, from the repository root
printf '2 + 3 * 4\n(1+2)*3\n7 / 2\n' | .venv/bin/python calculator.py
```

Expected: `14`, `9`, `3.5`, nothing on standard error, exit status `0`.

```bash
# Interactive: one expression per line, Ctrl-D to end input
python3 calculator.py
```

## Example Usage

```bash
# Arithmetic through a pipeline
seq 1 5 | sed 's/$/*2/' | python3 calculator.py      # 2 4 6 8 10

# Error forms: one stderr line per rejected expression, exit status 0
printf '1/0\n2 +\n' | python3 calculator.py          # error: division by zero / error: invalid expression

# Rejected injection attempt, and the run continues
printf '__import__("os").system("id")\n2+2\n' | .venv/bin/python calculator.py   # stdout 4, one error line

# Blank and whitespace-only lines are ignored
printf '\n\t\n10 %% 3\n' | python3 calculator.py      # 1
```

## Verification Steps

```bash
# 1. Compile both files, treating warnings as errors
.venv/bin/python -W error -m py_compile calculator.py tests/test_calculator.py

# 2. Run the suite — expect "52 passed"
.venv/bin/python -m pytest -q

# 3. Size cap — must print 2 or less
grep -cve '^[[:space:]]*$' calculator.py

# 4. Repository inventory — must be exactly three files
git ls-files

# 5. Ordering rule: results and errors in input order on one pipe
printf '1+1\nbad\n2+2\n' | .venv/bin/python calculator.py 2>&1    # 2 / error: invalid expression / 4

# 6. No traceback ever surfaces on the per-line path
printf '1/0\n2 +\n' | .venv/bin/python calculator.py 2>&1 >/dev/null | grep -c Traceback    # 0

# 7. Private temporary root, for any run that installs or uses temporary-directory fixtures
D=$(mktemp -d) && PYTEST_DEBUG_TEMPROOT=$D .venv/bin/python -m pytest -q && rmdir $D
```

The suite also runs from any working directory when given the test path, because it derives the repository root from its own location:

```bash
/path/to/checkout/.venv/bin/python -m pytest -q /path/to/checkout/tests
```

## Troubleshooting

- **`pytest: command not found`, or an unexpected runner version** — invoke the interpreter's module form: `.venv/bin/python -m pytest -q`. A host-wide runner may be a different major version; the suite passes on both 8.4.2 and 9.2.0.
- **`ModuleNotFoundError: No module named '_distutils_hack'` printed by an interpreter at start-up** — the system `setuptools` package is missing its distutils shim. Run `apt-get update` (the image may ship an empty package list) then `apt-get install -y --reinstall python3-setuptools`.
- **`error: externally-managed-environment` from pip** — install into the virtual environment, not system-wide.
- **The size-cap command prints more than `2`** — a third non-blank line has been added to `calculator.py`; the suite's cap test fails for the same reason.
- **`SyntaxWarning: 'int' object is not callable` on standard error** — expected for input such as `2(3)`: CPython's compiler warns once per offending call ahead of the filter's single error line. Documented at `README.md:112-125`; stdout stays empty and the exit status stays `0`.
- **`BrokenPipeError` traceback and a non-zero pipeline status** — a consumer stopped reading before the input ended. Documented at `README.md:88-99` and `:133-143`; a short stream completes with exit `0` and empty standard error.
- **`git add -A` refuses or pushes a huge tree** — the untracked `.venv` is being swept in. Stage `calculator.py tests/test_calculator.py README.md` by explicit path.
- **No tests ran** — you are outside the repository root and passed no path. Run from the root, or pass the `tests` directory.

# 10. Appendices

## Appendix A — Command Reference

| Purpose | Command |
| --- | --- |
| Run the filter | `python3 calculator.py` (reads stdin to end of input) |
| Run the filter with the virtual environment | `.venv/bin/python calculator.py` |
| Run the suite | `.venv/bin/python -m pytest -q` |
| List the collected cases | `.venv/bin/python -m pytest -q --collect-only` |
| Compile both files | `.venv/bin/python -W error -m py_compile calculator.py tests/test_calculator.py` |
| Size cap | `grep -cve '^[[:space:]]*$' calculator.py` |
| File byte count | `wc -c calculator.py` |
| Repository inventory | `git ls-files` |
| Ordering check | `printf '1+1\nbad\n2+2\n' \| .venv/bin/python calculator.py 2>&1` |
| Traceback check | `printf '1/0\n2 +\n' \| .venv/bin/python calculator.py 2>&1 >/dev/null \| grep -c Traceback` |
| Private temporary root | `D=$(mktemp -d) && PYTEST_DEBUG_TEMPROOT=$D .venv/bin/python -m pytest -q` |
| Relocated base temp | `.venv/bin/python -m pytest -q --basetemp=<dir>` |

## Appendix B — Port Reference

The program binds no port, starts no service and listens on nothing. Its interfaces are standard input, standard output, standard error and the exit status; there is no HTTP, socket, database or message-broker endpoint anywhere in the project.

## Appendix C — Key File Locations

| Path | Role | Size |
| --- | --- | --- |
| `calculator.py` | The entire product: two non-blank lines carrying the import, the stdin decode policy and the encoded read–validate–evaluate–emit loop | 417 bytes |
| `tests/test_calculator.py` | The pytest suite: harness, states table, criterion tests, ordering test, undetermined-input tests, size-cap and inventory guards | 381 lines, 52 cases |
| `README.md` | Invocation, supported operators, the input/output contract, the known limitations, and how to run the suite including the pinned dependency and its advisory | 188 lines |
| `tests/` | The only subdirectory; holds the suite and nothing else (no `__init__.py`, no fixtures, no `conftest.py`) | — |

## Appendix D — Technology Versions

| Component | Version | Notes |
| --- | --- | --- |
| Python (target) | 3.11.18 | `/usr/bin/python3.11`; every acceptance command was verified here |
| Python (verified parity) | 3.13.18, 3.14.4 | Byte-identical output; the 3.9 and 3.10 floor is unexercised |
| pytest | 8.4.2 | The only third-party package, test-time only, pinned because every 9.x requires Python 3.10+ |
| pytest (alternate) | 9.2.0 | Ran the same 52 cases in 0.84 s on Python 3.13.18 |
| Runtime dependencies | none | Standard library `sys` and `re` only |

## Appendix E — Environment Variable Reference

The program reads no environment variable, takes no argument and loads no configuration file. The only variable that appears anywhere in the project is pytest's own, used to relocate temporary directories for test runs:

| Variable | Used by | Purpose |
| --- | --- | --- |
| `PYTEST_DEBUG_TEMPROOT` | pytest, not the filter | Points pytest's temporary root at a private directory so no predictable `pytest-of-<user>` directory is created |

## Appendix F — Developer Tools Guide

| Tool | Use it for | Command |
| --- | --- | --- |
| pytest | Behavioural verification of the shipped file | `.venv/bin/python -m pytest -q` |
| `py_compile` | Syntax check of both files, warnings as errors | `.venv/bin/python -W error -m py_compile calculator.py tests/test_calculator.py` |
| `git ls-files` | Repository-content inventory, the basis of the single-implementation-file test | `git ls-files` |
| `grep` | The size cap, exactly as the specification measures it | `grep -cve '^[[:space:]]*$' calculator.py` |
| `od`, `cmp` | Byte-level comparison when a stream value is in doubt | `printf '7 / 2\n' \| python3 calculator.py \| od -An -c` |
| `timeout` | Bound any probe involving very large exponentiation input | `timeout 5 sh -c "echo '9**9**9' \| python3 calculator.py"` |

No linter or formatter is configured, and none should be added: the implementation file is fixed byte-for-byte, and the suite follows ordinary style with four-space indentation and one assertion group per behaviour.

## Appendix G — Glossary

| Term | Meaning |
| --- | --- |
| Filter | A program that reads a stream, transforms one line at a time and writes out, keeping no state |
| Size cap | The limit of two non-blank physical lines on `calculator.py`, measured by `grep -cve '^[[:space:]]*$'` |
| Allowlist | The character class `[0-9.+\-*/%()\s]+` that a line must match in full before it may be evaluated |
| Empty-builtins namespace | The per-line globals mapping `{'__builtins__': {}}`, which leaves every builtin name undefined inside evaluation |
| Result-type guard | The check that admits only a result whose type is exactly `int` or `float` |
| Per-line flush | An explicit flush on every write, so a piped reader sees each line as it is produced |
| Decode policy | `sys.stdin.reconfigure(errors="replace")`, which turns an undecodable byte into U+FFFD so the line is rejected like any other malformed line |
| Broken-pipe boundary | The documented case where a consumer stops reading before end of input; the interpreter surfaces the failing write and the status is non-zero |
| Error line | The `error: invalid expression` or `error: division by zero` line the filter writes for a rejected or failed expression |
| States table | The set of documented input/output pairs, one per accepted or rejected input class, that the suite asserts row by row |
