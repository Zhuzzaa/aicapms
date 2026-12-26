# Development Log

Approaches selected for the later efficiency comparison: **Code Generation** (AI writes source code) and **Code Review** (AI analyses existing code).

Rules: times are your real measurements (use a stopwatch). Replace every `FILL` before submitting. Never estimate retroactively and never edit a time to make the results look better.

---

## Entry 1: Choice of project and architecture

- **Task:** choose a project connected to the thesis and design its architecture (components, data formats, experimental function).
- **Acceptance criteria:** at least 3 interacting components; one isolated function that can be generated in two context configurations; every rule defined unambiguously.
- **AI tool and model:** Claude Sonnet 5.5 (claude.ai chat). Some drafts were also produced by another AI assistant and pasted into the chat for review. FILL: name of the other assistant and its model, if you used one.
- **Approach:** design discussion and critique (outside the two compared approaches).
- **Context:** the assignment text; the thesis topic.
- **Times:** implementation FILL min, verification FILL min, correction FILL min.
- **Defects found:** several design flaws were found by review, for example: the agent's request carried its own permissions (forged input), unclear source of the task scope, missing link between the action and the resource, interface of the experiment not fixed.
- **Decision and verification:** design accepted after the flaws were fixed; checked by reading the rules back against the assignment.

## Entry 2: Specification, hypothesis, README

- **Task:** write docs/spec.md, docs/hypothesis.md, README.md.
- **Acceptance criteria:** all formats, order of checks, reason codes and time rules are stated unambiguously and identically for Context A and B.
- **AI tool and model:** Claude Sonnet 5.5 (claude.ai chat), drafted by the AI and reviewed by me.
- **Approach:** Code Generation (documents).
- **Context:** the agreed design notes.
- **Times:** implementation FILL min, verification FILL min, correction FILL min.
- **Defects found:** FILL (for example: missing registry file format and the `decision_function` parameter, added later; failure of the decision function not specified, added later as `DECISION_ERROR`).
- **Decision and verification:** specification v1 committed and tagged `spec-v1`. FILL: record here any later change of the specification, with the commit id.

## Entry 3: Acceptance criteria and development tests

- **Task:** write acceptance criteria (draft), development tests, and a worksheet for private evaluation tests.
- **Acceptance criteria:** at least 8 verifiable criteria; at least 6 development tests (2 typical, 2 boundary, 2 invalid); evaluation tests different from development tests and never shown to the AI.
- **AI tool and model:** Claude Sonnet 5.5 (claude.ai chat). The criteria and development tests were drafted by the AI; I reviewed and edited them. FILL: what you changed.
- **Approach:** Code Generation (tests).
- **Context:** docs/spec.md.
- **Times:** implementation FILL min, verification FILL min, correction FILL min.
- **Defects found:** FILL.
- **Decision and verification:** tests checked against the specification by hand; run with pytest on my computer (FILL result). The evaluation tests were written by me alone and are kept outside the repository.

## Entry 4: Infrastructure (Identity Manager, Authorization Manager, Audit Logger, Permission Engine)

- **Task:** implement the four components, sample registries and demo script; the experimental function `evaluate` stays a stub.
- **Acceptance criteria:** AC-01 to AC-06 (see docs/acceptance_criteria.md); all development tests except `test_evaluate_dev.py` pass.
- **AI tool and model:** Claude Sonnet 5.5 (claude.ai chat), code written by the AI from the specification and the development tests.
- **Approach:** Code Generation.
- **Context:** docs/spec.md, tests/dev/*.py.
- **Times:** isn't measured 
- **Defects found:** before the baseline commit, one gap in the specification was found: behaviour when the decision function fails or returns a malformed result was not defined; the code now returns `DENY / DECISION_ERROR` and two tests were added. FILL: any other defects you found while running pytest and reading the code.
- **Decision and verification:** baseline accepted after `pytest` run on my computer (Ran pytest tests/dev: 14 failed, 27 passed. The 14 failures are all in test_evaluate_dev.py and are expected: evaluate is still a stub (NotImplementedError). All other development tests pass (test_identity_dev.py, test_authorization_dev.py, test_engine_audit_dev.py).). Baseline commit: ff5a648deb9a9841515788ab2cd86c854c90995a, tag `baseline-v1`.

## Entry 5 (optional): Code review of the baseline

- **Task:** ask an AI assistant to review `permission_engine.py` and `authorization.py` for defects.
- **AI tool and model:** FILL.
- **Approach:** Code Review.
- **Context:** the two source files.
- **Times / defects / decision:** FILL. If you skip this entry, say so; you still need at least one Code Review entry later in the course for the comparison.

## Entry 6: Experiment A (minimal context)

- **Task:** generate `evaluate` with Context A.
- **AI tool and model:** GPT-6 Luna, date and time 26.12.2026 11:25, new chat, memory off.
- **Approach:** Code Generation.
- **Context:** experiment/contexts/context_A.md.
- **Times:** implementation 1 min, verification 45 sec, correction 0 min.
- **Defects found:** None (10 of 10 evaluation tests passed).
- **Decision and verification:** pytest on commit 1fbc2b0 (branch exp-a): 10 passed, 0 failed. Output file: eval_output_A2.txt. Previous attempt (commit 482d056) is not used in the comparison because its origin was not verified.

## Entry 7: Experiment B (extended context)

- **Task:** generate `evaluate` with Context A.
- **AI tool and model:** GPT-6 Luna, date and time 26.12.2026 11:25, new chat, memory off.
- **Approach:** Code Generation.
- **Context:** experiment/contexts/context_A.md.
- **Times:** implementation 1 min, verification 45 sec, correction 0 min.
- **Defects found:** None (10 of 10 evaluation tests passed).
- **Decision and verification:** pytest on commit bb29cfd (branch exp-b): 10 passed, 0 failed. Output file: eval_output_B2.txt. Previous attempt (commit 9170a71) is not used in the comparison.

## Entry 8: Selection and integration

- **Task:** choose the better solution, integrate it, run all tests, tag `final-v1`.
- **Decision and verification:** FILL (criterion used, test results, commit id).

Limitations (добавь в конец журнала отдельным абзацем):
Both implementations passed all 10 tests. The _deny structure in the generated code matches the helper function from permission_engine.py, which is included in Context B; this is a plausible explanation but was not independently verified. Two earlier runs were replaced and are excluded. Only one run per condition was made, so the result cannot be generalised.