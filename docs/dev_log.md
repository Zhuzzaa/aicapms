# Development Log

Approaches selected for the later efficiency comparison: **Code Generation** (AI writes source code) and **Code Review** (AI analyses existing code).

Rules: times are your real measurements. Never estimate retroactively and never edit a time to make the results look better. Where a time was not measured with a stopwatch, the entry says so.

---

## Entry 1: Choice of project and architecture

- **Task:** choose a project connected to the thesis and design its architecture (components, data formats, experimental function).
- **Acceptance criteria:** at least 3 interacting components; one isolated function that can be generated in two context configurations; every rule defined unambiguously.
- **AI tool and model:** Claude Sonnet 5.5 (claude.ai chat).
- **Approach:** design discussion and critique (outside the two compared approaches).
- **Context:** the assignment text; the thesis topic.
- **Times:** not measured with a stopwatch; design discussion took several sessions.
- **Defects found:** several design flaws were found by review, for example: the agent's request carried its own permissions (forged input), unclear source of the task scope, missing link between the action and the resource, interface of the experiment not fixed.
- **Decision and verification:** design accepted after the flaws were fixed; checked by reading the rules back against the assignment.

## Entry 2: Specification, hypothesis, README

- **Task:** write docs/spec.md, docs/hypothesis.md, README.md.
- **Acceptance criteria:** all formats, order of checks, reason codes and time rules are stated unambiguously and identically for Context A and B.
- **AI tool and model:** Claude Sonnet 5.5 (claude.ai chat), drafted by the AI and reviewed by me.
- **Approach:** Code Generation (documents).
- **Context:** the agreed design notes.
- **Times:** not measured with a stopwatch.
- **Defects found:** missing registry file format and the `decision_function` parameter (added later); failure of the decision function not specified (added later as `DECISION_ERROR`).
- **Decision and verification:** specification v1 committed and tagged `spec-v1`. Later changes: the specification was amended in the commit tagged `spec-v1-1` (project specification, acceptance criteria and development tests). (commit 2f67cf895e11320f1639716ea1d406e8ff267669)

## Entry 3: Acceptance criteria and development tests

- **Task:** write acceptance criteria (draft), development tests, and a worksheet for private evaluation tests.
- **Acceptance criteria:** at least 8 verifiable criteria; at least 6 development tests (2 typical, 2 boundary, 2 invalid); evaluation tests different from development tests and kept private.
- **AI tool and model:** Claude Sonnet 5.5 (claude.ai chat). The criteria and development tests were drafted by the AI; I reviewed and edited them. I rewrote the wording of the acceptance criteria in my own words, removed the criteria about CRUD operations that did not relate to the experiment, and added checks for the grant and the expiry time. I kept the structure of the development tests and changed the expected values after checking each against the table of checks in the specification.
- **Approach:** Code Generation (tests).
- **Context:** docs/spec.md.
- **Times:** not measured with a stopwatch.
- **Defects found:** none recorded
- **Decision and verification:** tests checked against the specification by hand; run with pytest on the author's computer (41 development tests were run in Entry 4). The evaluation tests were written by the student and kept outside the repository. Disclosure: the evaluation tests were drafted with AI assistance in a conversation that also contained discussion of the project; this deviates from the protocol, which requires that they are not shown to the AI.

## Entry 4: Infrastructure (Identity Manager, Authorization Manager, Audit Logger, Permission Engine)

- **Task:** implement the four components, sample registries and demo script; the experimental function `evaluate` stays a stub.
- **Acceptance criteria:** AC-01 to AC-06 (see docs/acceptance_criteria.md); all development tests except `test_evaluate_dev.py` pass.
- **AI tool and model:** Claude Sonnet 5.5 (claude.ai chat), code written by the AI from the specification and the development tests.
- **Approach:** Code Generation.
- **Context:** docs/spec.md, tests/dev/*.py.
- **Times:** not measured with a stopwatch.
- **Defects found:** before the baseline commit, one gap in the specification was found: behaviour when the decision function fails or returns a malformed result was not defined; the code now returns `DENY / DECISION_ERROR` and two tests were added.
- **Decision and verification:** baseline accepted after `pytest tests/dev` run on the author's computer: 14 failed, 27 passed. The 14 failures are all in `test_evaluate_dev.py` and are expected: `evaluate` is still a stub (`NotImplementedError`). All other development tests pass (`test_identity_dev.py`, `test_authorization_dev.py`, `test_engine_audit_dev.py`). Baseline commit: ff5a648deb9a9841515788ab2cd86c854c90995a, tag `baseline-v1`.

## Entry 5 (optional, skipped): Code review of the baseline

- **Task:** ask an AI assistant to review `permission_engine.py` and `authorization.py` for defects.
- **AI tool and model:** 
- **Approach:** Code Review.
- **Context:** the two source files.
- **Times / defects / decision:** "skipped"

## Entry 6: Experiment A (minimal context)

- **Task:** generate `evaluate` with Context A.
- **AI tool and model:** ChatGPT, GPT-6 Luna; temporary chat in incognito mode, memory disabled. Date and time of the run: 26.12.2026, 11:25 
- **Approach:** Code Generation.
- **Context:** experiment/contexts/context_A.md (only this text was sent, in a new chat).
- **Times:** implementation 1 min, verification 0.75 min, correction 0 min (total 1.75 min). 
- **Defects found:** None (10 of 10 evaluation tests passed on the first response).
- **Decision and verification:** pytest on commit 1fbc2b0 (branch exp-a): 10 passed, 0 failed. Output file: eval_output_A2.txt. The code was checked for the presence of the `_deny` helper: `git show 1fbc2b0:src/aicapms/evaluate.py | Select-String "_deny"`. Previous attempt (commit 482d056) is not used in the comparison because its origin was not verified.

## Entry 7: Experiment B (extended context)

- **Task:** generate `evaluate` with Context B.
- **AI tool and model:** ChatGPT, GPT-6 Luna; temporary chat in incognito mode, memory disabled. Date and time of the run: 26.12.2026, 12:50 
- **Approach:** Code Generation.
- **Context:** experiment/contexts/context_B.md (only this text was sent, in a new chat).
- **Times:** implementation 1.12 min, verification 0.61 min, correction 0 min (total 1.73 min).
- **Defects found:** None (10 of 10 evaluation tests passed on the first response).
- **Decision and verification:** pytest on commit bb29cfd (branch exp-b): 10 passed, 0 failed. Output file: eval_output_B2.txt. Previous attempt (commit 9170a71) is not used in the comparison.

## Entry 8: Selection and integration

- **Task:** choose the better solution, integrate it, run all tests, tag `final-v1`.
- **Criterion:** higher TPR; if equal, fewer defects; if equal, less total development time.
- **Decision:** TPR and ND are equal for A and B (100% and 0 defects). Total development time: A 1.75 min, B 1.73 min. Solution B (commit bb29cfd, branch exp-b) is selected.
- **Verification:** integrated into `main` as commit a2598e21aca6b1ac32d2ad9c426929c37a5f4239 ("Integrate selected evaluate (Experiment B, commit bb29cfd)"). After integration: `pytest tests/dev` gives 41 passed; the evaluation tests give 10 passed.
- **Tag `final-v1`:** points to commit a2598e2 (a2598e21aca6b1ac32d2ad9c426929c37a5f4239)

---

**Limitations (summary):** Both implementations passed all 10 tests. The `_deny` structure in the generated code of B matches the helper function from `permission_engine.py`, which is included in Context B; this is a plausible explanation but was not independently verified. Two earlier runs on the same branches were replaced and are excluded. Only one run per condition was made, so the result cannot be generalised. The evaluation tests were drafted with AI assistance in a conversation that also contained discussion of the project (see Entry 3).