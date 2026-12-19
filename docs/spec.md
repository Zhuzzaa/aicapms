# AICAPMS: Project Specification v1

Agent Identity & Context-Aware Permission Management System.

This document is the single source of requirements for the prototype. It is frozen after the commit tagged `spec-v1`. Any later change must be a separate, logged commit.

## 1. Problem and goal

Autonomous AI agents in corporate systems act on behalf of people, but they often hold broader permissions than the person who gave them a task. If an agent simply uses all of its own rights, a user can indirectly perform operations that are forbidden to them (the "confused deputy" problem). Agent permissions also tend to stay valid long after the task is finished.

The goal of the prototype is to decide, for every request an agent makes, whether the requested action is allowed. The decision takes into account who started the task, which agent performs it, which actions belong to the task, how trusted the agent is relative to the sensitivity of the resource, and whether the temporary permission (grant) is still valid.

An agent must never receive more rights than all of the following allow at the same time: the initiating user, the agent itself, and the current task.

## 2. Scope and limitations

- Trust level is assigned manually by an administrator. The system does not compute or learn it.
- The scope of a task (the list of allowed actions) is defined manually in the Task Registry.
- Sensitivity is defined per resource. All actions on one resource share the same sensitivity threshold.
- Registries are local JSON files. They simulate a trusted store; this is not a production-grade secure infrastructure.
- No real AI agents are used. Requests from agents are simulated as JSON objects.
- Delegation between agents (agent to agent) is out of scope for this assignment.
- Revocation of grants is optional functionality. The status `REVOKED` must be supported by `evaluate`, but a full revocation workflow may be implemented later.

## 3. Components

| Component | Responsibility |
|---|---|
| Identity Manager | Provides user, agent and resource records from the registries; checks that the user and the agent exist and that the agent is active. |
| Authorization Manager | Creates and stores Access Grants. Copies allowed actions from the Task Registry and sets the expiry time, limited by the maximum TTL. |
| Permission Engine | Receives an external request, builds the trusted context from registries and the grant, calls `evaluate(context, now)`, writes the result to the audit log and returns the decision. |
| Audit Logger | Records every decision with participant identifiers, the requested permission and the reason code. |

Registries (JSON files in `data/`): users, agents, tasks, resources, grants.

The agent can only send a request. It cannot modify registries or create grants.

## 4. Data formats

### 4.1 Registry records

User:
```json
{"id": "user_001", "permissions": ["service_desk:ticket.read", "service_desk:ticket.create"]}
```

Agent (`status` is `ACTIVE` or `INACTIVE`, `trust_level` is an integer 1..3):
```json
{"id": "agent_001", "status": "ACTIVE", "trust_level": 2,
 "permissions": ["service_desk:ticket.read", "service_desk:ticket.create", "service_desk:ticket.delete"]}
```

Task:
```json
{"id": "task_001", "initiator_id": "user_001", "agent_id": "agent_001",
 "allowed_actions": ["service_desk:ticket.read", "service_desk:ticket.create"]}
```

Resource (`sensitivity` is an integer 1..3):
```json
{"id": "service_desk", "sensitivity": 2}
```

Registry files are stored in the data directory. Each file contains a JSON list of records of the types above: `users.json`, `agents.json`, `tasks.json`, `resources.json` and `grants.json` (a list of Access Grants, initially empty).

### 4.2 External request (sent by the agent, identifiers only)

```json
{
  "initiator_id": "user_001",
  "agent_id": "agent_001",
  "task_id": "task_001",
  "resource_id": "service_desk",
  "requested_action": "ticket.create"
}
```

Permissions, trust level, task scope and expiry time are never taken from the request.

### 4.3 Access Grant

```json
{
  "id": "grant_001",
  "initiator_id": "user_001",
  "agent_id": "agent_001",
  "task_id": "task_001",
  "allowed_actions": ["service_desk:ticket.read", "service_desk:ticket.create"],
  "created_at": "2026-12-15T09:00:00Z",
  "expires_at": "2026-12-15T10:00:00Z",
  "status": "ACTIVE"
}
```

Allowed statuses: `ACTIVE`, `REVOKED`. The field `created_at` is stored in the registry but is not required in the context passed to `evaluate`.

### 4.4 Context passed to `evaluate`

```json
{
  "initiator": {"id": "user_001", "permissions": ["service_desk:ticket.read", "service_desk:ticket.create"]},
  "agent": {"id": "agent_001", "trust_level": 2,
            "permissions": ["service_desk:ticket.read", "service_desk:ticket.create", "service_desk:ticket.delete"]},
  "task_id": "task_001",
  "grant": {
    "id": "grant_001",
    "initiator_id": "user_001",
    "agent_id": "agent_001",
    "task_id": "task_001",
    "allowed_actions": ["service_desk:ticket.read", "service_desk:ticket.create"],
    "expires_at": "2026-12-15T10:00:00Z",
    "status": "ACTIVE"
  },
  "resource": {"id": "service_desk", "sensitivity": 2},
  "requested_action": "ticket.create"
}
```

`task_id` in the context comes from the external request, not from the grant. Unknown extra keys in the context are ignored.

## 5. Permission model

- A permission is a string of the form `resource:action`, for example `service_desk:ticket.create`.
- `permission_key = resource.id + ":" + requested_action`.
- Effective permissions are the intersection of three sets: `P_e = P_u ∩ P_a ∩ P_t`, where `P_u` are the permissions of the initiator, `P_a` are the permissions of the agent, and `P_t` is `grant.allowed_actions`.
- `P_t` has a single source during evaluation: the grant. The Task Registry is used only when the grant is created.
- Trust level and sensitivity are integers from 1 to 3 (1 = Low, 2 = Medium, 3 = High).
- Access is allowed only if the grant is valid, `trust_level >= sensitivity`, and `permission_key ∈ P_e`.

## 6. Function `evaluate(context, now)`

`evaluate` is a pure function. It does not read files, use a database, access the network, write logs or modify the passed `context`.

```python
def evaluate(context: dict, now: str) -> dict:
    """Returns {"decision": "ALLOW" | "DENY", "granted_actions": list[str], "reason_code": str}"""
```

### 6.1 Order of checks

The first failed check determines the result.

| # | Check | Reason code on failure |
|---|---|---|
| 1 | The context is structurally valid (see section 8) | `INVALID_REQUEST` |
| 2 | The grant exists (`grant` is not `null`) | `GRANT_NOT_FOUND` |
| 3 | `grant.initiator_id`, `grant.agent_id`, `grant.task_id` match `initiator.id`, `agent.id`, `task_id` | `GRANT_MISMATCH` |
| 4 | The grant status is not `REVOKED` | `GRANT_REVOKED` |
| 5 | `now < grant.expires_at` | `EXPIRED` |
| 6 | `agent.trust_level >= resource.sensitivity` | `TRUST_TOO_LOW` |
| 7 | `permission_key` is in `P_e` | `ACTION_NOT_ALLOWED` |

### 6.2 Result

- All checks passed: `decision = "ALLOW"`, `reason_code = "AUTHORIZED"`, `granted_actions = [permission_key]`. Only the requested permission is returned, not the whole intersection.
- Any check failed: `decision = "DENY"`, `granted_actions = []`, `reason_code` is the code of the first failed check.
- Fail-closed principle: whatever is wrong with the input, `evaluate` returns `DENY`. It must never raise an unhandled exception.
- Tests compare `decision`, `granted_actions` and `reason_code`. Any explanatory text is not part of the contract.

### 6.3 Handling of the grant

| Input | Result |
|---|---|
| key `grant` is absent | `INVALID_REQUEST` |
| `"grant": null` | `GRANT_NOT_FOUND` |
| `status` is `ACTIVE` | continue with the next check |
| `status` is `REVOKED` | `GRANT_REVOKED` |
| `status` has any other value | `INVALID_REQUEST` |
| a required grant field is missing or has a wrong type | `INVALID_REQUEST` |

## 7. Time rules

- `now` and `expires_at` are strings in the exact format `YYYY-MM-DDTHH:MM:SSZ`. Only UTC with the suffix `Z` is accepted.
- The format is checked with a regular expression that allows ASCII digits only (`[0-9]`, not `\d`) before the string is parsed. Parsing then checks that the date is a real calendar date.
- These values are rejected with `INVALID_REQUEST`: timezone offsets (`2026-12-15T09:00:00+05:00`), no timezone (`2026-12-15T09:00:00`), date only (`2026-12-15`), nonexistent dates (`2026-13-15T09:00:00Z`), fractional seconds (`2026-12-15T09:00:00.123Z`), values that are not strings.
- A grant is valid only while `now < expires_at`. When `now == expires_at`, the result is `EXPIRED`.

| now | expires_at | Result |
|---|---|---|
| 09:59:59 | 10:00:00 | grant is valid |
| 10:00:00 | 10:00:00 | `EXPIRED` |
| 10:00:01 | 10:00:00 | `EXPIRED` |

## 8. What counts as `INVALID_REQUEST`

Check 1 of `evaluate` returns `INVALID_REQUEST` when any of the following is true:

- `context` is not a dictionary, or a required key is missing: `initiator`, `agent`, `task_id`, `grant` (the key itself), `resource`, `requested_action`;
- `initiator.id`, `agent.id`, `task_id`, `resource.id` or `requested_action` is not a non-empty string;
- `initiator.permissions` or `agent.permissions` is not a list of strings;
- `agent.trust_level` or `resource.sensitivity` is not an integer in the range 1..3 (boolean values are not accepted as integers);
- `now` is not in the format described in section 7;
- the `grant` value is neither `null` nor a dictionary;
- when `grant` is a dictionary: a required field is missing (`id`, `initiator_id`, `agent_id`, `task_id`, `allowed_actions`, `expires_at`, `status`), a field has a wrong type, `allowed_actions` is not a list of strings, `expires_at` is not in the format described in section 7, or `status` is neither `ACTIVE` nor `REVOKED`.

## 9. Interfaces of the components

These interfaces are part of the specification and must be described identically in Context A and Context B of the experiment.

### 9.1 Identity Manager

```python
class IdentityManager:
    def __init__(self, data_dir: str): ...
    def get_user(self, user_id: str) -> dict | None
    def get_agent(self, agent_id: str) -> dict | None
    def get_resource(self, resource_id: str) -> dict | None
    def is_agent_active(self, agent: dict) -> bool
```

A method returns a copy of the registry record, or `None` if there is no such record.

### 9.2 Authorization Manager

```python
MAX_TTL_MINUTES = 60

class AuthorizationManager:
    def __init__(self, data_dir: str): ...
    def create_grant(self, task_id: str, now: str, ttl_minutes: int = 60) -> dict
    def get_grant_by_task(self, task_id: str) -> dict | None
    def revoke_grant(self, grant_id: str) -> bool        # optional
```

`create_grant` looks up the task in the Task Registry, copies its initiator, agent and allowed actions, and sets `expires_at = now + min(ttl_minutes, MAX_TTL_MINUTES)`. It raises `ValueError` if the task does not exist or `now` is not in the required format. A newly created grant has the status `ACTIVE`.

### 9.3 Audit Logger

```python
class AuditLogger:
    def __init__(self, log_path: str): ...
    def log_decision(self, request: dict, result: dict, now: str) -> None
    def read_all(self) -> list[dict]
```

Each decision is written as one JSON object per line with these fields:

```json
{"timestamp": "2026-12-15T09:30:00Z", "initiator_id": "user_001", "agent_id": "agent_001",
 "task_id": "task_001", "resource_id": "service_desk",
 "requested_permission": "service_desk:ticket.create",
 "decision": "ALLOW", "granted_actions": ["service_desk:ticket.create"], "reason_code": "AUTHORIZED"}
```

If a field cannot be read from a malformed request, its value is `null`.

### 9.4 Permission Engine

```python
class PermissionEngine:
    def __init__(self, identity: IdentityManager, authorization: AuthorizationManager,
                 audit: AuditLogger, decision_function=None): ...
    def authorize(self, request: dict, now: str) -> dict
```

`decision_function` is a function with the signature `f(context, now) -> dict`. If it is `None`, the engine works in baseline mode (see step 6). In the experiment the generated `evaluate` is passed as `decision_function`, so the same Permission Engine code is used for both contexts.

`authorize` does not raise an exception because of the content of a request or because of a failure of the decision function. (Errors of reading the registry files or of writing the log are not hidden.) It performs the following steps:

1. If the request is not a dictionary or any of the five identifiers is missing or not a non-empty string: result `DENY / INVALID_REQUEST`.
2. If the user does not exist: `DENY / UNKNOWN_USER`.
3. If the agent does not exist: `DENY / UNKNOWN_AGENT`.
4. If the agent is not active: `DENY / AGENT_INACTIVE`.
5. If the resource does not exist: `DENY / UNKNOWN_RESOURCE`.
6. Otherwise it loads the grant with `get_grant_by_task(task_id)` (it may be `None`) and builds the context (section 4.4). Then:
   - if `decision_function` is given, the result is `decision_function(context, now)`;
   - if `decision_function` is `None` (baseline mode), the result is `ALLOW / AUTHORIZED` with `granted_actions = [permission_key]` when `permission_key` is in the agent's own permissions, and `DENY / ACTION_NOT_ALLOWED` with `granted_actions = []` otherwise.
   - if the decision function raises an exception, or returns something that is not a dictionary with a `decision` of `ALLOW` or `DENY`, a list `granted_actions` and a string `reason_code`, the result is `DENY / DECISION_ERROR` (fail-closed). This way a failing decision function is never mistaken for a normal refusal.
7. In every case it writes the result with `AuditLogger.log_decision` and returns the result dictionary with the keys `decision`, `granted_actions`, `reason_code`.

Reason codes `UNKNOWN_USER`, `UNKNOWN_AGENT`, `AGENT_INACTIVE`, `UNKNOWN_RESOURCE` and `DECISION_ERROR` belong to `authorize`, not to `evaluate`. Identity and status checks are not part of the experimental function.

## 10. Development stages

**Initial prototype (Week 1).** Registries, Identity Manager, Authorization Manager (grant creation with TTL), Audit Logger and Permission Engine in baseline mode (`decision_function=None`): after the identity checks, the request is allowed only if `permission_key` is in the agent's own permissions. The file `evaluate.py` contains only a stub that raises `NotImplementedError`.

**Experimental functionality (Week 2).** The function `evaluate(context, now)` described in section 6 is generated by an AI assistant under two context configurations (Context A and Context B) and placed in `evaluate.py`. It is evaluated by passing it to the Permission Engine as `decision_function`. After the better solution is chosen, it stays in `evaluate.py` on the main branch and is used by passing it as `decision_function` (`python demo.py --evaluate`); the baseline mode (`decision_function=None`) is kept for comparison.

## 11. Technical requirements

Python 3.11 or newer, pytest, JSON files, Git. No other third-party libraries are required (matplotlib is used only by the optional script that draws the results chart). Python 3.11 is required because earlier versions of `datetime.fromisoformat` do not accept the suffix `Z`.
