# Notes for the oral defence (5-7 minutes)

## Plan of the talk
1. Problem (30 s): an agent that uses all its own rights lets a user do what they are not allowed to do; grants should be limited and temporary.
2. Prototype demo (1 min): `python demo.py` (baseline) and `python demo.py --evaluate` (final). Point out the delete-ticket and expired-grant scenarios.
3. Code structure (1 min): four components, trusted registries, pure function `evaluate`, `decision_function` in the Permission Engine.
4. The two contexts (1 min): what A contains, what B adds.
5. Live run of evaluation tests (1 min) and the results table.
6. Conclusions and limitations (1 min).

## Short answers to the review questions

1. **Context engineering vs prompt engineering.** Prompt engineering is the wording of one instruction. Context engineering is the design of everything the model sees: task and requirements, interfaces, data formats, existing code, tests, examples, constraints and conversation history. What influences code quality: how complete and unambiguous the requirements are, the interfaces, the existing code and conventions, the tests, examples, and noise in the context.
2. **Why criteria before the AI.** They define what "correct" means independently of what the AI produced. Written afterwards, they would be adjusted to the generated code, and verification would no longer be objective.
3. **Why evaluation tests are withheld.** If the AI saw them, the solution could be fitted to them and the pass rate would measure memorisation, not correctness on unseen cases. It would also make the two conditions incomparable.
4. **Variables.** Independent: the amount of project context (A or B). Dependent: TPR, ND (with categories), TDT. Controlled: model and version, task text, interface, starting commit, evaluation tests, first-response-only rule.
5. **Does more context guarantee better code?** No. Extra context can add noise or anchor the model on existing code, and in this task the specification was already complete, so the difference may be small. The result must be read from the data.
6. **Reproducibility factors.** Model and version, non-deterministic sampling, exact prompt text and order, memory or history of the session, tool settings, date of the run, number of runs (one run per condition here), the evaluation set, the environment (Python version).
7. **Limitations of my experiment.** One run per condition, 10 evaluation tests (coarse scale), one function, one model, a fully specified task.
