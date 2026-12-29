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
- **Decision and verification:** pytest on commit 1fbc2b0 (branch exp-a): 10 passed, 0 failed. Output file: experiment/runs/A2/eval_output.txt. The code was checked for the presence of the `_deny` helper: `git show 1fbc2b0:src/aicapms/evaluate.py | Select-String "_deny"`. Previous attempt (commit 482d056) is not used in the comparison because its origin was not verified.

## Entry 7: Experiment B (extended context)

- **Task:** generate `evaluate` with Context B.
- **AI tool and model:** ChatGPT, GPT-6 Luna; temporary chat in incognito mode, memory disabled. Date and time of the run: 26.12.2026, 12:50 
- **Approach:** Code Generation.
- **Context:** experiment/contexts/context_B.md (only this text was sent, in a new chat).
- **Times:** implementation 1.12 min, verification 0.61 min, correction 0 min (total 1.73 min).
- **Defects found:** None (10 of 10 evaluation tests passed on the first response).
- **Decision and verification:** pytest on commit bb29cfd (branch exp-b): 10 passed, 0 failed. The original output file was not saved to the repository; a repeated run of 29.12.2026 is in experiment/runs/B2/eval_output_rerun.txt. Previous attempt (commit 9170a71) is not used in the comparison.

## Entry 8: Selection and integration

- **Task:** choose the better solution, integrate it, run all tests, tag `final-v1`.
- **Criterion:** higher TPR; if equal, fewer defects; if equal, less total development time.
- **Decision:** TPR and ND are equal for A and B (100% and 0 defects). Total development time: A 1.75 min, B 1.73 min. Solution B (commit bb29cfd, branch exp-b) is selected.
- **Verification:** integrated into `main` as commit a2598e21aca6b1ac32d2ad9c426929c37a5f4239 ("Integrate selected evaluate (Experiment B, commit bb29cfd)"). After integration: `pytest tests/dev` gives 41 passed; the evaluation tests give 10 passed.
- **Tag `final-v1`:** points to commit a2598e2 (a2598e21aca6b1ac32d2ad9c426929c37a5f4239)

---

**Limitations (summary):** Both implementations passed all 10 tests. The `_deny` helper appears in the generated code of both A and B (corrected on 29.12.2026, see Entry 9), so it does not show an influence of Context B. Two earlier runs on the same branches were replaced and are excluded. Only one run per condition was made, so the result cannot be generalised. The evaluation tests were drafted with AI assistance in a conversation that also contained discussion of the project (see Entry 3).

---

# Practical Assignment 2

Entries 9 to 13 describe one working session of 29.12.2026 with Claude Code (model Claude Opus 5.6). The assistant wrote the code and the documents; the student chose the module and made the decisions marked "student" in docs/pa2/ai_prompts.md. Times of the session are taken from the timestamps of the Git commits, not from a stopwatch.

## Entry 9: Review of the Practical Assignment 1 project

- **Task:** check the existing project before extending it.
- **AI tool and model:** Claude Code, Claude Opus 5.6.
- **Approach:** Code Review.
- **Context:** the whole repository; the evaluation tests (the A/B experiment is finished).
- **Defects found and corrected:**
  1. `pytest` stopped with `ModuleNotFoundError: No module named 'aicapms'`: commit 88c7eac had removed `pythonpath` and `testpaths` from pytest.ini. Restored.
  2. `PermissionEngine.authorize` raised `UnicodeEncodeError` and wrote no audit record when an identifier contained an unpaired surrogate (`"\ud800"`). This violated section 9.4 of the specification and AC-05. The Audit Logger now writes ASCII escapes; a regression test was added.
  3. The report stated that the `_deny` helper appears only in the response for B. It is also in the response for A (experiment/runs/A2/response_raw.md). The statement and the conclusion drawn from it were corrected.
  4. The evaluation tests were not in the repository. Added as tests/eval/; only the path to the data directory in conftest.py was changed.
  5. requirements.txt was saved in UTF-16; converted to UTF-8 with the same versions.
  6. results_table.md and the chart did not match results.json; the regenerated versions are now committed. The measurements themselves were not changed.
- **Decision and verification:** 52 tests pass (42 development, 10 evaluation).

## Entry 10: Specification of the Delegation Manager (Practical Assignment 2, stages 1 to 3)

- **Task:** observe the prototype, write the requirements, clarify them, define acceptance criteria.
- **AI tool and model:** Claude Code, Claude Opus 5.6.
- **Approach:** Code Generation (documents). The assistant prepared the draft and the questions; the student chose the module and decided how it handles excess actions and revocation (docs/pa2/ai_prompts.md).
- **Context:** the repository and the results of the prototype run (examples/delegation/observe_prototype.py).
- **Times:** not measured separately.
- **Defects found:** ambiguities C-1 to C-5 in the draft requirements.
- **Decision and verification:** specification committed before the code (commit 80084d8, tag `pa2-spec-v1`).

## Entry 11: Architecture and implementation (stages 4 to 6)

- **Task:** compare two architecture options, implement the selected one.
- **AI tool and model:** Claude Code, Claude Opus 5.6.
- **Approach:** Code Generation.
- **Context:** docs/pa2/specification.md, the source code of Practical Assignment 1.
- **Times:** about 7 minutes between commits 80084d8 (16:34:08) and 67c956d (16:41:28). This includes the ADR, the code, the tests, the checks and the correction of Entry 12; the phases were not measured separately.
- **Defects found:** see Entry 12.
- **Decision and verification:** option B, the chain is checked at every request (ADR-001). All 20 acceptance criteria passed at the first run.

## Entry 12: Review and correction of the module

- **Task:** compare the code with the specification and check the quality of the tests.
- **AI tool and model:** Claude Code, Claude Opus 5.6.
- **Approach:** Code Review.
- **Context:** the code of the module, the specification.
- **Times:** included in Entry 11.
- **Defects found:** (1) `DELEGATE` records in the journal had no chain, although FR-11 requires it; the acceptance criteria had not detected this. (2) The tests did not notice 4 of 21 deliberate errors in the code.
- **Decision and verification:** a failing test was written for (1), then the code was corrected. Four test cases were added for (2); all 21 errors are noticed now. Complete run: 108 tests passed, 20 of 20 criteria passed.

## Entry 13: Threat model, diagram and report

- **Task:** write the threat model, the architecture description, the report and the notes for the defence.
- **AI tool and model:** Claude Code, Claude Opus 5.6.
- **Approach:** Code Generation (documents).
- **Context:** the code and the verification results.
- **Times:** not measured separately.
- **Defects found:** none recorded.
- **Decision and verification:** every threat is linked to a component, a control and an existing check. Remaining risks are listed in docs/pa2/threat_model.md.
