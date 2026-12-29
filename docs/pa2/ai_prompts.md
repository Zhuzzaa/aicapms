# Significant AI Prompts and Decisions

- **Tool:** Claude Code (extension for VS Code). **Model:** Claude Opus 5.6. **Date:** 29.12.2026.
- **Context available to the assistant:** the whole repository, the text of the assignment and the folder with the evaluation tests of Practical Assignment 1. The registries contain invented data only.
- **Division of work:** the assistant reviewed the project, prepared the draft requirements, found the ambiguities, and wrote the documents, the code and the tests. The student set the task and made decisions P-2 to P-4.

## P-1. Task (student, original in Russian)

> мне нужно сделать вот этот асик. в этом проекте который уже есть. для начала нужно в целом посмотреть что есть в моем проекте, все ли напсано норм. потом уже сесть за второй асик. посмотри пж, выяви недочеты, давай их исправим. потом посмотри этот файл, нужно продолжить вот этот проект и сделать второе задание, грамотно только, красиво и чтобы все работало так как должно.

In English: review the existing project, find and correct its defects, then continue the project and complete Practical Assignment 2 so that everything works correctly.

## Questions of the assistant and decisions of the student

| ID | Question | Options | Decision | Effect |
|---|---|---|---|---|
| P-2 | Which module should be developed? The prototype was run first: a helper agent gets `GRANT_MISMATCH`, and with a separate task it still gets `ALLOW` after the main grant is revoked. | Delegation; validator of registries | Delegation | Observations O-1 and O-2, the whole specification |
| P-3 | An agent asks to delegate read, create and delete, but has only read and create. What does the module do? | Reject the whole request; reduce it to the allowed actions | Reject the whole request | Clarification C-1, FR-2, AC-03 |
| P-4 | The grant of the main agent is revoked. What happens to the rights that it has already delegated? | They disappear immediately; they live until they expire | They disappear immediately | Clarification C-2, FR-8, AC-06; the main argument for option B in ADR-001 |

In each case the assistant recommended the option that was chosen.

## Decisions proposed by the assistant

These were not discussed separately. They are part of the specification that the student reviews before submission: C-3 (a longer time is shortened), C-4 (one live delegation per agent and task), C-5 (every agent in the chain passes the trust check), the limit of 2 delegations, and ADR-001.

## Corrections of the assistant's own work

| What was wrong | How it was found | Correction |
|---|---|---|
| `DELEGATE` records in the journal had no chain, although FR-11 requires it | Comparison of the code with the specification after all acceptance criteria had passed | A failing test, then the correction (S-2 in the specification) |
| The tests did not notice 4 of 21 deliberate errors in the code | Mutation check | 4 new test cases; all 21 errors are noticed now |
