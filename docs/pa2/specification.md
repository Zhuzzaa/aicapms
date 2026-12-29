# Delegation Manager: Module Specification

Practical Assignment 2. This document extends [docs/spec.md](../spec.md), which stays unchanged. The function `evaluate` and its contract are reused as they are.

## 1. Observation from the prototype

The script `examples/delegation/observe_prototype.py` repeats this observation on the code of Practical Assignment 1.

**Situation.** `user_001` starts `task_001`, which is assigned to `agent_001`. To finish the task, `agent_001` needs help from `agent_003`, which only has to read tickets.

| # | Input | Actual behaviour of the prototype | Why it is a problem |
|---|---|---|---|
| O-1 | `agent_003` requests `ticket.read` for `task_001` | `DENY / GRANT_MISMATCH` | A legitimate helper gets the same answer as an intruder. The prototype has no way to say that `agent_001` asked for help. |
| O-2 | Workaround: the administrator creates a separate `task_002` and grant for `agent_003`. Then the grant of `agent_001` is revoked, and `agent_003` requests `ticket.read` for `task_002` | `ALLOW / AUTHORIZED` | The main agent is stopped, but its helper continues to work. The two grants are not connected. |

**Decision to be made.** How can an agent pass a part of its rights to another agent so that the helper never has more rights than the delegator and loses them together with the delegator?

## 2. Purpose, inputs and outputs

The Delegation Manager lets an agent delegate a part of its temporary rights to another agent within the same task, and decides whether a request from any agent of the resulting chain is allowed.

Terms: the **root grant** is the Access Grant created by the Authorization Manager. A **delegation** is a record that passes actions from a delegator to a delegatee. A **chain** is the path from the root grant to an agent. A **link** is one element of the chain (the root grant or one delegation).

| Operation | Input | Output |
|---|---|---|
| `delegate(request, now)` | `delegator_id`, `delegatee_id`, `task_id`, `actions` (list of `resource:action`), `ttl_minutes` | `status` (`CREATED` or `REJECTED`), `reason_code`, `delegation` (record or `null`), `excess_actions` |
| `authorize(request, now)` | The external request of docs/spec.md, section 4.2 | `decision`, `granted_actions`, `reason_code`, `chain` (agents from root to requester), `failed_at` (agent whose link failed, or `null`) |
| `revoke(delegation_id, now)` | Identifier of a delegation. An administrator operation, not available to agents | `true`, or `false` if there is no such delegation |

`now` is supplied by the trusted host application in the format of docs/spec.md, section 7.

Delegation record, stored in `delegations.json`:

```json
{"id": "dlg_001", "task_id": "task_001", "parent_id": "grant_001",
 "delegator_id": "agent_001", "delegatee_id": "agent_003",
 "actions": ["service_desk:ticket.read"],
 "created_at": "2026-12-15T09:00:00Z", "expires_at": "2026-12-15T09:30:00Z", "status": "ACTIVE"}
```

`parent_id` is the identifier of the root grant or of another delegation.

## 3. Functional requirements

| ID | Requirement |
|---|---|
| FR-1 | An agent that holds a valid root grant or a valid delegation for a task can delegate actions of that task to another active agent. |
| FR-2 | Delegated actions must be a subset of the effective actions of the delegator: the intersection of the permissions of the initiator, the permissions of every agent in the delegator's chain and the actions of every link. If at least one action is outside this set, nothing is created; the result is `ACTIONS_EXCEED_PARENT`, and `excess_actions` lists all such actions. |
| FR-3 | A delegation expires at the earliest of `now + ttl_minutes`, `now + 60 minutes` and the earliest expiry time in the delegator's chain. A longer requested time is shortened, and the actual time is returned in the record. |
| FR-4 | A chain contains at most 2 delegations after the root grant. A longer one is rejected with `DEPTH_EXCEEDED`. |
| FR-5 | An agent that is already in the chain of the delegator, including the delegator itself, cannot be a delegatee: `CYCLE_DETECTED`. |
| FR-6 | Within a task an agent has at most one live delegation. A second one is rejected with `ALREADY_DELEGATED`. A delegation is live if every link of its chain is active and not expired and every agent in it is active. |
| FR-7 | `authorize` applies `evaluate` to every link from the root to the requester, with the agent of that link. The result is `ALLOW` only if every link gives `ALLOW`. Otherwise the reason code of the first failed link and its agent (`failed_at`) are returned. |
| FR-8 | Revoking a root grant or a delegation takes effect for all agents below it at their next request. Other branches are not affected. |
| FR-9 | A holder of the root grant gets the same `decision`, `granted_actions` and `reason_code` as from the Permission Engine with `evaluate`. |
| FR-10 | Malformed requests and damaged stored records never lead to `ALLOW` or `CREATED` and do not raise an exception. A malformed request gives `INVALID_REQUEST`; a damaged `delegations.json` or root grant gives `REGISTRY_INVALID`; a chain that cannot be followed to the current root grant gives `BROKEN_CHAIN`. |
| FR-11 | Every call of `delegate` and `authorize`, and every successful `revoke`, adds exactly one record to the delegation journal with the event, the participants, the result and the chain. |

### Reason codes and order of checks

The first failed check determines the result.

`delegate`: `INVALID_REQUEST` → `UNKNOWN_AGENT` / `AGENT_INACTIVE` (delegator, then delegatee) → `REGISTRY_INVALID`, `GRANT_NOT_FOUND`, `NO_DELEGATION`, `BROKEN_CHAIN` (delegator's chain cannot be built) → `UNKNOWN_USER` → `UNKNOWN_AGENT` / `AGENT_INACTIVE`, `GRANT_REVOKED`, `EXPIRED` (per link from the root) → `CYCLE_DETECTED` → `DEPTH_EXCEEDED` → `ALREADY_DELEGATED` → `ACTIONS_EXCEED_PARENT` → `CREATED` with `reason_code = "DELEGATED"`.

`authorize`: `INVALID_REQUEST` → `UNKNOWN_USER` → `UNKNOWN_AGENT` → `AGENT_INACTIVE` → `UNKNOWN_RESOURCE` → `REGISTRY_INVALID`, `GRANT_NOT_FOUND`, `NO_DELEGATION`, `BROKEN_CHAIN` → per link from the root: `UNKNOWN_AGENT` / `AGENT_INACTIVE`, then the codes of `evaluate` → `AUTHORIZED`.

`NO_DELEGATION` means that the task has a grant, but the requesting agent neither holds it nor received a delegation.

### What counts as `INVALID_REQUEST` in `delegate`

The request is not a dictionary; an identifier is not a non-empty string; `actions` is not a non-empty list of strings `resource:action` with both parts non-empty; `ttl_minutes` is not a positive integer (boolean values are not accepted); `now` has a wrong format. Unknown extra keys, such as `permissions` or `expires_at`, are ignored. Repeated actions are stored once, in alphabetical order.

## 4. Non-functional requirements

| ID | Property | Condition under which it is verified |
|---|---|---|
| NFR-1 | Reproducibility | The same registries, the same `now` and the same actions in a different order give identical results, including the order of list elements. |
| NFR-2 | Least privilege under tampering | Changing the actions or the expiry time of a delegation directly in `delegations.json` never gives an agent more than the intersection of the other links allows. |
| NFR-3 | Isolation of rules | The rules (`policy.py`) can be tested without files: the module imports neither `os` nor `json` and performs no input or output. |
| NFR-4 | Compatibility | The source files of the decision path of Practical Assignment 1 (`evaluate.py`, `permission_engine.py`, `authorization.py`, `identity.py`) are not changed, and all existing tests pass. |
| NFR-5 | Atomic storage | If writing `delegations.json` fails, the previous content stays readable. |

## 5. Clarification of requirements with an AI assistant

The draft requirements were reviewed by the AI assistant, which looked for statements with more than one reasonable reading. The prompts and answers are in [ai_prompts.md](ai_prompts.md).

| # | Original statement (draft) | Question and concrete example | Clarified requirement | Decided by |
|---|---|---|---|---|
| C-1 | "A delegated permission must not exceed the permission of the delegator." | `agent_001` may read and create, but asks to delegate read, create and delete. Is `delete` silently dropped, or is the whole request rejected? | FR-2: the whole request is rejected, and `excess_actions = ["service_desk:ticket.delete"]` is returned. | Student |
| C-2 | "Revoking a grant also revokes delegated rights." | The grant is revoked at 09:10; the delegation is valid until 09:30. What does the helper get at 09:11? | FR-8: `DENY / GRANT_REVOKED` at the next request. | Student |
| C-3 | "The delegated time is limited." | The root grant expires at 10:00. At 09:45 a delegation for 30 minutes is requested. Reject or shorten? | FR-3: shorten to 10:00. The caller sees the actual time in the record, and the same rule already applies to `create_grant`. | AI proposal, module default |
| C-4 | "An agent can receive a delegation from another agent." | `agent_003` receives `read` from `agent_001` and `create` from `agent_004`. Does it get both? | FR-6: the second delegation is rejected, so rights from different sources are never added up. | AI proposal, module default |
| C-5 | "The trust level of the agent is checked." | `agent_005` (trust 1) delegates to `agent_004` (trust 3) an action on a resource with sensitivity 2. Whose trust level counts? | FR-7: every agent in the chain must pass the check. Otherwise a low-trust agent could reach the resource through a trusted one. | AI proposal, module default |

**Effect of C-1 on the expected result.** For the same request the draft allowed two outcomes: a created delegation with two actions, or no delegation. After clarification only the second one is correct (AC-03).

## 6. Acceptance criteria

Test data: `examples/delegation/data/`. The root grant is created for `task_001` at 09:00 for 60 minutes. Unless stated otherwise, `agent_001` delegates `ticket.read` to `agent_003` at 09:00 for 30 minutes ("standard delegation").

| ID | Type | Condition | Expected result | Requirement |
|---|---|---|---|---|
| AC-01 | normal | Standard delegation; `agent_003` requests `ticket.read` at 09:10 | `CREATED`; then `ALLOW`, `granted_actions = ["service_desk:ticket.read"]`, chain `agent_001, agent_003` | FR-1, FR-7 |
| AC-02 | normal | Standard delegation; `agent_003` requests `ticket.create`, which it has itself but did not receive | `DENY / ACTION_NOT_ALLOWED`, `failed_at = agent_003` | FR-7 |
| AC-03 | invalid | `agent_001` delegates read, create and delete | `REJECTED / ACTIONS_EXCEED_PARENT`, `excess_actions = ["service_desk:ticket.delete"]`; `agent_003` then gets `NO_DELEGATION` | FR-2 |
| AC-04 | boundary | At 09:45 a delegation for 30 minutes is requested; the grant expires at 10:00 | `expires_at` is 10:00:00; at 09:59:59 `ALLOW`, at 10:00:00 `DENY / EXPIRED` | FR-3 |
| AC-05 | boundary | Standard delegation; requests at 09:29:59 and 09:30:00 | `ALLOW`; `DENY / EXPIRED` with `failed_at = agent_003` | FR-3 |
| AC-06 | normal | Standard delegation; the root grant is revoked | `DENY / GRANT_REVOKED`, `failed_at = agent_001` | FR-8 |
| AC-07 | normal | Two branches from `agent_001`: to `agent_003` (and on to `agent_004`) and to `agent_005`; the delegation to `agent_003` is revoked | `agent_004`: `DENY / GRANT_REVOKED`, `failed_at = agent_003`; the branch of `agent_005` still gets the result it had before | FR-8 |
| AC-08 | boundary | Chain of 2 delegations, then a third one | The second is `CREATED`, and its agent gets `ALLOW`; the third is `REJECTED / DEPTH_EXCEEDED` | FR-4 |
| AC-09 | invalid | `agent_003` delegates back to `agent_001`; `agent_001` delegates to itself | `REJECTED / CYCLE_DETECTED` in both cases | FR-5 |
| AC-10 | invalid | Two live delegations to one agent; a new one after the first has expired | `ALREADY_DELEGATED`; after expiry `CREATED` | FR-6 |
| AC-11 | normal | An agent with trust level 1 is in the middle of the chain; the resource has sensitivity 2 | `DENY / TRUST_TOO_LOW`, `failed_at` is the middle agent | FR-7 |
| AC-12 | normal | The middle agent becomes `INACTIVE` after the delegation | `DENY / AGENT_INACTIVE`, `failed_at` is the middle agent | FR-7 |
| AC-13 | normal | Six requests of the root holder: allowed, forbidden action, low trust, expired, revoked, no grant | Same three fields as from the Permission Engine with `evaluate` | FR-9 |
| AC-14 | invalid | Malformed delegation requests: missing field, empty `actions`, action without `:`, `ttl_minutes` 0, `true` and `"30"`, wrong time format, not a dictionary | `REJECTED / INVALID_REQUEST`, no exception, nothing stored | FR-10 |
| AC-15 | invalid | `delegations.json` contains: broken JSON; a record without `expires_at`; an unknown parent; a cycle | `DENY` with `REGISTRY_INVALID`, `REGISTRY_INVALID`, `BROKEN_CHAIN`, `BROKEN_CHAIN` | FR-10 |
| AC-16 | invalid | The stored delegation is edited: `ticket.delete` is added, `expires_at` is moved to 2027 | `ticket.delete`: `DENY`; `ticket.read` after 10:00: `DENY / EXPIRED` | NFR-2 |
| AC-17 | normal | The same actions in a different order and with a repetition | Identical records | NFR-1 |
| AC-18 | normal | One created and one rejected delegation, one allowed and one denied request, one revocation | Exactly 5 journal records in this order | FR-11 |
| AC-19 | invalid | The request carries extra keys `permissions`, `expires_at`, `parent_id` | The keys have no effect on the created record | FR-10 |
| AC-20 | boundary | The root grant is replaced by a new one for the same task | The old delegation gives `BROKEN_CHAIN`; a new delegation can be created | FR-8, FR-10 |

NFR-3, NFR-4 and NFR-5 are checked by separate tests, because they describe the code and not a scenario.

## 7. Out of scope

- Authentication of agents. `delegator_id` and `agent_id` are accepted as sent; the host application must verify them.
- Simultaneous writes from several processes. The JSON files are written atomically, but there is no lock between processes.
- Damage to the registries of Practical Assignment 1 (`users.json`, `agents.json`, `resources.json`) is handled as in docs/spec.md, section 9.4: errors of reading these files are not hidden.

## 8. Changes made during development

The original wording above is kept; the wording below is valid.

| # | Original | Valid wording | Reason |
|---|---|---|---|
| S-1 | FR-10: "Malformed requests and damaged stored records ... do not raise an exception." | This applies to `delegate` and `authorize`. `revoke` raises `ValueError` for a wrong time format and `RegistryError` for a damaged `delegations.json`. | `revoke` returns `true` or `false`. If it returned `false` for a damaged file, the administrator would read it as "no such delegation" and would not know that the revocation had failed. |
| S-2 | Section 2: the output of `delegate` is `status`, `reason_code`, `delegation`, `excess_actions` | The output also contains `chain`: the agents from the root to the delegator, or an empty list if the chain could not be built. | FR-11 requires the chain in the journal, but the first implementation had no chain in `DELEGATE` records (defect D-1 in the report). |
| S-3 | FR-11: every record contains "the result and the chain" | A `REVOKE` record contains the identifier of the delegation and its participants, without a chain. | A revocation is an operation on one record; the chain is not evaluated. |
