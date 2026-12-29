# Architecture of the Delegation Manager

The structure follows option B of [ADR-001](ADR-001-delegation-chain.md).

![Architecture diagram](architecture.svg)

Red dashed lines are trust boundaries.

- **Trust boundary 1** separates the agent from the module. Requests cross it: identifiers, actions and the requested time. Nothing in a request is used before the Request Validator has checked it.
- **Trust boundary 2** separates the module from the stored files. Delegation records and root grants cross it. The Delegation Store and the Chain Resolver check them at every reading, because a file can be damaged or edited outside the module.

## Components and code

| Component on the diagram | Code | Responsibility |
|---|---|---|
| Manager | [`manager.py`](../../src/aicapms/delegation/manager.py), `DelegationManager` | Entry point: `delegate`, `authorize`, `revoke`; order of checks |
| Request Validator | [`request_validator.py`](../../src/aicapms/delegation/request_validator.py) | Checks external data and copies only the known fields |
| Chain Resolver | [`chain_resolver.py`](../../src/aicapms/delegation/chain_resolver.py), `ChainResolver` | Builds the chain from the root grant to an agent and checks that the links fit together |
| Policy | [`policy.py`](../../src/aicapms/delegation/policy.py) | Pure rules: effective actions, expiry time, decision over all links |
| Delegation Store | [`store.py`](../../src/aicapms/delegation/store.py), `DelegationStore` | Reads, validates and writes `delegations.json` |
| Journal | [`journal.py`](../../src/aicapms/delegation/journal.py), `DelegationJournal` | One JSON line for every result |
| Shared types (not on the diagram) | [`model.py`](../../src/aicapms/delegation/model.py) | `Link`, `ChainError`, `RegistryError`, the length limit |
| evaluate, Authorization Manager, Identity Manager | `src/aicapms/evaluate.py`, `authorization.py`, `identity.py` | Reused without changes |

## Path of one request

`agent_003` asks to read a ticket for `task_001` (AC-01):

1. The agent's request and the current time reach `DelegationManager.authorize`.
2. `clean_access_request` returns a copy with the five identifiers.
3. The Identity Manager returns the user, the agent and the resource.
4. `ChainResolver.resolve("task_001", "agent_003")` is called.
5. The Store returns the validated records, the Authorization Manager returns the root grant.
6. The chain is `grant_001` (`agent_001`) → `dlg_001` (`agent_003`).
7. `policy.decide` calls `evaluate` for `agent_001` and then for `agent_003`. Both return `ALLOW`.
8. The result with the chain is written to the journal.
9. The result is returned to the host application.
