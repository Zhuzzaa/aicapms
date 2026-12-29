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
| Delegation Manager (Practical Assignment 2) | `src/aicapms/delegation/` |

## Requirements

- Python 3.11 or newer (checked with 3.13.1 on Windows 11)
- pytest 9.2.0 (exact versions of all packages are in `requirements.txt`)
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

## Delegation Manager (Practical Assignment 2)

An agent can delegate a part of its temporary rights to another agent. The whole chain is checked at every request, so a helper never has more rights than the delegator and loses them together with the delegator. No configuration is needed: the scripts work on temporary copies of `examples/delegation/data/`.

```powershell
python examples/delegation/observe_prototype.py   # the problem in the prototype of Assignment 1
python examples/delegation/verify.py AC-06        # one acceptance criterion, step by step
python examples/delegation/verify.py              # all 20 criteria, writes docs/pa2/verification_results.md
pytest tests/delegation                           # tests of the module
python examples/delegation/mutation_check.py      # do the tests notice deliberate errors? (up to a minute)
```

Use in code:

```python
manager = DelegationManager(data_dir, IdentityManager(data_dir), AuthorizationManager(data_dir),
                            DelegationJournal(journal_path))
manager.delegate({"delegator_id": "agent_001", "delegatee_id": "agent_003", "task_id": "task_001",
                  "actions": ["service_desk:ticket.read"], "ttl_minutes": 30}, now)
manager.authorize({"initiator_id": "user_001", "agent_id": "agent_003", "task_id": "task_001",
                   "resource_id": "service_desk", "requested_action": "ticket.read"}, now)
```

## Demo of Practical Assignment 1

```powershell
python demo.py              # baseline: only the agent's own permissions are checked
python demo.py --evaluate   # uses the evaluate function
```

## Experiment

The A/B experiment is described in [docs/hypothesis.md](docs/hypothesis.md) and carried out following `experiment/PROTOCOL.md`. `python experiment/build_contexts.py` builds the two contexts; `python experiment/make_results.py` computes the metrics and the chart (the chart needs `pip install matplotlib`).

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
├── examples/delegation/   input data, acceptance scenarios and check scripts of Assignment 2
├── report/                reports of both assignments
├── docs/
│   ├── spec.md            project specification
│   ├── acceptance_criteria.md
│   ├── hypothesis.md      hypothesis and experimental design
│   ├── dev_log.md         development log
│   └── pa2/               specification, ADR, diagram, threat model, results
├── src/aicapms/           source code
└── tests/
    ├── dev/               development tests
    ├── eval/              evaluation tests of the A/B experiment
    └── delegation/        tests of the Delegation Manager
```

## Documentation

- [Specification](docs/spec.md)
- [Acceptance criteria](docs/acceptance_criteria.md)
- [Hypothesis and experimental design](docs/hypothesis.md)
- [Development log](docs/dev_log.md)

Practical Assignment 2:

- [Report (PDF)](report/pa2_report.pdf)
- [Module specification](docs/pa2/specification.md)
- [Architecture Decision Record](docs/pa2/ADR-001-delegation-chain.md)
- [Architecture diagram](docs/pa2/architecture.md)
- [Threat model](docs/pa2/threat_model.md)
- [Verification results](docs/pa2/verification_results.md)
- [AI prompts and decisions](docs/pa2/ai_prompts.md)

## Status

Practical Assignments 1 and 2 are complete. `evaluate` is the function selected in the experiment (tag `final-v1`).
