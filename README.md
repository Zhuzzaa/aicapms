# AICAPMS

Agent Identity & Context-Aware Permission Management System.

A research prototype that decides whether an autonomous AI agent may perform an action in a corporate system on behalf of a user. An agent receives only the permissions that the initiating user, the agent itself and the current task allow at the same time, and only for a limited time.

Course: AI-assisted Software Development, Practical Assignments 1 (Context Engineering) and 2 (Specification-Driven Development).
The project is connected to the master's thesis topic: identification and authorization of autonomous AI agents in corporate systems.

## How it works

1. An agent sends a request containing only identifiers: initiator, agent, task, resource and requested action.
2. The Permission Engine checks identities and loads trusted data from the registries and the Access Grant.
3. The function `evaluate(context, now)` decides ALLOW or DENY and returns a reason code.
4. The Audit Logger records the decision.

The full description (formats, order of checks, reason codes, time rules) is in [docs/spec.md](docs/spec.md).

## Components

| Component | File |
|---|---|
| Identity Manager | `src/aicapms/identity.py` |
| Authorization Manager | `src/aicapms/authorization.py` |
| Permission Engine | `src/aicapms/permission_engine.py` |
| Audit Logger | `src/aicapms/audit.py` |
| Experimental function `evaluate` | `src/aicapms/evaluate.py` |
| Helper for the strict UTC time format | `src/aicapms/timeutil.py` |

## Requirements

- Python 3.11 or newer
- pytest (see `requirements.txt`)
- Git

## Setup (Windows PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If PowerShell blocks the activation script, run once: `Set-ExecutionPolicy RemoteSigned -Scope CurrentUser`.

## Run the tests

```powershell
pytest
```

Development tests are in `tests/dev/`. The evaluation tests of the experiment are in `tests/eval/`; they were kept outside the repository until the experiment was finished.

## Demo

```powershell
python demo.py              # baseline: only the agent's own permissions are checked
python demo.py --evaluate   # uses the evaluate function
```

## Experiment

The A/B experiment is described in [docs/hypothesis.md](docs/hypothesis.md) and carried out following `experiment/PROTOCOL.md`. `python experiment/build_contexts.py` builds the two contexts; `python experiment/make_results.py` computes the metrics and the chart.

## Project structure

```
aicapms/
├── README.md
├── requirements.txt
├── pytest.ini
├── .gitignore
├── demo.py                demo for the defence
├── data/                  JSON registries: users, agents, tasks, resources, grants
├── experiment/            task prompt, context builder, protocol, results script
├── report/                report draft
├── docs/
│   ├── spec.md            project specification
│   ├── acceptance_criteria.md
│   ├── hypothesis.md      hypothesis and experimental design
│   └── dev_log.md         development log
├── src/aicapms/           source code
└── tests/
    └── dev/               development tests
```

## Documentation

- [Specification](docs/spec.md)
- [Acceptance criteria](docs/acceptance_criteria.md)
- [Hypothesis and experimental design](docs/hypothesis.md)
- [Development log](docs/dev_log.md)

## Status

Work in progress. The initial prototype (Week 1) is being built; the function `evaluate` is a stub until the experiment (Week 2).
