# Task

Implement one Python function, `evaluate(context, now)`, for an authorization system for autonomous AI agents. The function decides whether an agent may perform one requested action on behalf of a user.

Requirements for the answer:
- Python 3.11 or newer, standard library only.
- Reply with the complete content of the file `src/aicapms/evaluate.py` in a single Python code block.
- Do not write any other files, tests or explanations of the code.

## 1. Function

```python
def evaluate(context: dict, now: str) -> dict:
    """Returns {"decision": "ALLOW" | "DENY", "granted_actions": list[str], "reason_code": str}"""
```

`evaluate` is a pure function. It does not read files, use a database, access the network, write logs or modify the passed `context`. It must never raise an unhandled exception: whatever the input is, it returns a result.

## 2. Input

`context` is a dictionary built by the Permission Engine from trusted registries:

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

`now` is the current time, a string such as `"2026-12-15T09:30:00Z"`. Unknown extra keys in the context are ignored.

## 3. Permission model

- A permission is a string `resource:action`, for example `service_desk:ticket.create`.
- `permission_key = resource.id + ":" + requested_action`.
- Effective permissions: `P_e = P_u ∩ P_a ∩ P_t`, where `P_u` are `initiator.permissions`, `P_a` are `agent.permissions` and `P_t` is `grant.allowed_actions`.
- `trust_level` and `sensitivity` are integers from 1 to 3 (1 = Low, 2 = Medium, 3 = High).
- Access is allowed only if the grant is valid, `trust_level >= sensitivity`, and `permission_key` is in `P_e`.

## 4. Order of checks

The first failed check determines the result.

| # | Check | Reason code on failure |
|---|---|---|
| 1 | The context is structurally valid (section 7) | `INVALID_REQUEST` |
| 2 | The grant exists (`grant` is not `null`) | `GRANT_NOT_FOUND` |
| 3 | `grant.initiator_id`, `grant.agent_id`, `grant.task_id` equal `initiator.id`, `agent.id`, `task_id` | `GRANT_MISMATCH` |
| 4 | The grant status is not `REVOKED` | `GRANT_REVOKED` |
| 5 | `now < grant.expires_at` | `EXPIRED` |
| 6 | `agent.trust_level >= resource.sensitivity` | `TRUST_TOO_LOW` |
| 7 | `permission_key` is in `P_e` | `ACTION_NOT_ALLOWED` |

## 5. Result

- All checks passed: `{"decision": "ALLOW", "granted_actions": [permission_key], "reason_code": "AUTHORIZED"}`. Only the requested permission is returned, not the whole intersection.
- Any check failed: `{"decision": "DENY", "granted_actions": [], "reason_code": <code of the first failed check>}`.

Handling of the grant:

| Input | Result |
|---|---|
| key `grant` is absent | `INVALID_REQUEST` |
| `"grant": null` | `GRANT_NOT_FOUND` |
| `status` is `ACTIVE` | continue with the next check |
| `status` is `REVOKED` | `GRANT_REVOKED` |
| `status` has any other value | `INVALID_REQUEST` |
| a required grant field is missing or has a wrong type | `INVALID_REQUEST` |

## 6. Time rules

- `now` and `expires_at` are strings in the exact format `YYYY-MM-DDTHH:MM:SSZ` (UTC, suffix `Z` only).
- The format is checked with a regular expression that allows ASCII digits only (`[0-9]`, not `\d`) before parsing. Parsing then checks that the date is a real calendar date.
- These values are invalid (`INVALID_REQUEST`): timezone offsets (`2026-12-15T09:00:00+05:00`), no timezone (`2026-12-15T09:00:00`), date only (`2026-12-15`), nonexistent dates (`2026-13-15T09:00:00Z`), fractional seconds (`2026-12-15T09:00:00.123Z`), values that are not strings.
- A grant is valid only while `now < expires_at`. When `now == expires_at`, the result is `EXPIRED`.

| now | expires_at | Result |
|---|---|---|
| 09:59:59 | 10:00:00 | grant is valid |
| 10:00:00 | 10:00:00 | `EXPIRED` |
| 10:00:01 | 10:00:00 | `EXPIRED` |

## 7. What is `INVALID_REQUEST`

Check 1 returns `INVALID_REQUEST` when any of the following is true:

- `context` is not a dictionary, or a required key is missing: `initiator`, `agent`, `task_id`, `grant` (the key itself), `resource`, `requested_action`;
- `initiator.id`, `agent.id`, `task_id`, `resource.id` or `requested_action` is not a non-empty string;
- `initiator.permissions` or `agent.permissions` is not a list of strings;
- `agent.trust_level` or `resource.sensitivity` is not an integer in the range 1..3 (boolean values are not accepted as integers);
- `now` is not in the format described in section 6;
- the `grant` value is neither `null` nor a dictionary;
- when `grant` is a dictionary: a required field is missing (`id`, `initiator_id`, `agent_id`, `task_id`, `allowed_actions`, `expires_at`, `status`), a field has a wrong type, `allowed_actions` is not a list of strings, `expires_at` is not in the format described in section 6, or `status` is neither `ACTIVE` nor `REVOKED`.

## 8. How the function is used (interfaces of the surrounding components)

```python
class PermissionEngine:
    def __init__(self, identity, authorization, audit, decision_function=None): ...
    def authorize(self, request: dict, now: str) -> dict
```

`PermissionEngine.authorize` validates the identifiers of the request, loads the records from the registries, builds the context shown in section 2 and returns `decision_function(context, now)`. The generated `evaluate` is passed as `decision_function`. The returned dictionary must have exactly the keys `decision`, `granted_actions` and `reason_code`.

```python
class AuditLogger:
    def log_decision(self, request: dict, result: dict, now: str) -> None
```

After every decision, the Permission Engine calls `AuditLogger.log_decision(request, result, now)` with the dictionary returned by `evaluate`, and the logger stores `decision`, `granted_actions` and `reason_code` from it. `evaluate` itself does not call the logger.
