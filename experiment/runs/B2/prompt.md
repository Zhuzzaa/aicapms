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


---

# Existing project

The function will be part of the existing project below. The structure, the source code of the existing components, the development tests and examples of the data formats are provided. Your answer must still be only the content of `src/aicapms/evaluate.py` in one Python code block.

## Project structure

```
aicapms/
├── pytest.ini
├── README.md
├── src/aicapms/__init__.py
├── src/aicapms/audit.py
├── src/aicapms/authorization.py
├── src/aicapms/evaluate.py
├── src/aicapms/identity.py
├── src/aicapms/permission_engine.py
├── src/aicapms/timeutil.py
├── tests/dev/conftest.py
├── tests/dev/helpers.py
├── tests/dev/test_authorization_dev.py
├── tests/dev/test_engine_audit_dev.py
├── tests/dev/test_evaluate_dev.py
├── tests/dev/test_identity_dev.py
├── data/agents.json
├── data/grants.json
├── data/resources.json
├── data/tasks.json
├── data/users.json
```

## Source code of the existing components

### File: `src/aicapms/__init__.py`

```python
"""AICAPMS: Agent Identity & Context-Aware Permission Management System."""
```

### File: `src/aicapms/audit.py`

```python
"""Audit Logger: one JSON object per line (docs/spec.md, section 9.3)."""
import json
import os


def _text_or_none(request, key):
    value = request.get(key) if isinstance(request, dict) else None
    return value if isinstance(value, str) and value else None


class AuditLogger:
    def __init__(self, log_path):
        self._log_path = log_path

    def log_decision(self, request, result, now):
        resource_id = _text_or_none(request, "resource_id")
        action = _text_or_none(request, "requested_action")
        permission = f"{resource_id}:{action}" if resource_id and action else None
        record = {
            "timestamp": now,
            "initiator_id": _text_or_none(request, "initiator_id"),
            "agent_id": _text_or_none(request, "agent_id"),
            "task_id": _text_or_none(request, "task_id"),
            "resource_id": resource_id,
            "requested_permission": permission,
            "decision": result.get("decision"),
            "granted_actions": result.get("granted_actions"),
            "reason_code": result.get("reason_code"),
        }
        with open(self._log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    def read_all(self):
        if not os.path.exists(self._log_path):
            return []
        with open(self._log_path, encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]
```

### File: `src/aicapms/authorization.py`

```python
"""Authorization Manager: creates and stores Access Grants (docs/spec.md, section 9.2)."""
import copy
import json
import os
from datetime import timedelta

from aicapms.timeutil import format_utc, parse_utc_timestamp

MAX_TTL_MINUTES = 60


class AuthorizationManager:
    def __init__(self, data_dir):
        self._data_dir = data_dir

    def _read(self, filename):
        with open(os.path.join(self._data_dir, filename), encoding="utf-8") as f:
            return json.load(f)

    def _save_grants(self, grants):
        with open(os.path.join(self._data_dir, "grants.json"), "w", encoding="utf-8") as f:
            json.dump(grants, f, indent=2)

    def create_grant(self, task_id, now, ttl_minutes=MAX_TTL_MINUTES):
        now_moment = parse_utc_timestamp(now)  # raises ValueError for a bad format
        if isinstance(ttl_minutes, bool) or not isinstance(ttl_minutes, int) or ttl_minutes <= 0:
            raise ValueError("ttl_minutes must be a positive integer")
        task = next((t for t in self._read("tasks.json") if t.get("id") == task_id), None)
        if task is None:
            raise ValueError(f"unknown task: {task_id}")

        ttl = min(ttl_minutes, MAX_TTL_MINUTES)
        grants = self._read("grants.json")
        grant = {
            "id": f"grant_{len(grants) + 1:03d}",
            "initiator_id": task["initiator_id"],
            "agent_id": task["agent_id"],
            "task_id": task["id"],
            "allowed_actions": list(task["allowed_actions"]),
            "created_at": now,
            "expires_at": format_utc(now_moment + timedelta(minutes=ttl)),
            "status": "ACTIVE",
        }
        grants.append(grant)
        self._save_grants(grants)
        return copy.deepcopy(grant)

    def get_grant_by_task(self, task_id):
        """Return the most recently created grant of the task, or None."""
        found = [g for g in self._read("grants.json") if g.get("task_id") == task_id]
        return copy.deepcopy(found[-1]) if found else None

    def revoke_grant(self, grant_id):
        grants = self._read("grants.json")
        for grant in grants:
            if grant.get("id") == grant_id:
                grant["status"] = "REVOKED"
                self._save_grants(grants)
                return True
        return False
```

### File: `src/aicapms/evaluate.py`

```python
def evaluate(context, now):
    raise NotImplementedError("Experimental function: implemented in Week 2")
```

### File: `src/aicapms/identity.py`

```python
"""Identity Manager: provides records from the registries (docs/spec.md, section 9.1)."""
import copy
import json
import os


class IdentityManager:
    def __init__(self, data_dir):
        self._data_dir = data_dir

    def _load(self, filename):
        path = os.path.join(self._data_dir, filename)
        with open(path, encoding="utf-8") as f:
            return json.load(f)

    def _find(self, filename, record_id):
        if not isinstance(record_id, str):
            return None
        for record in self._load(filename):
            if record.get("id") == record_id:
                return copy.deepcopy(record)
        return None

    def get_user(self, user_id):
        return self._find("users.json", user_id)

    def get_agent(self, agent_id):
        return self._find("agents.json", agent_id)

    def get_resource(self, resource_id):
        return self._find("resources.json", resource_id)

    def is_agent_active(self, agent):
        return isinstance(agent, dict) and agent.get("status") == "ACTIVE"
```

### File: `src/aicapms/permission_engine.py`

```python
"""Permission Engine: builds the trusted context and returns a decision (docs/spec.md, section 9.4)."""
REQUEST_KEYS = ("initiator_id", "agent_id", "task_id", "resource_id", "requested_action")
GRANT_KEYS = ("id", "initiator_id", "agent_id", "task_id", "allowed_actions", "expires_at", "status")


def _deny(reason_code):
    return {"decision": "DENY", "granted_actions": [], "reason_code": reason_code}


def _request_is_valid(request):
    if not isinstance(request, dict):
        return False
    return all(isinstance(request.get(k), str) and request.get(k) for k in REQUEST_KEYS)


class PermissionEngine:
    def __init__(self, identity, authorization, audit, decision_function=None):
        self._identity = identity
        self._authorization = authorization
        self._audit = audit
        self._decision_function = decision_function

    def authorize(self, request, now):
        result = self._decide(request, now)
        self._audit.log_decision(request, result, now)
        return result

    def _decide(self, request, now):
        if not _request_is_valid(request):
            return _deny("INVALID_REQUEST")

        user = self._identity.get_user(request["initiator_id"])
        if user is None:
            return _deny("UNKNOWN_USER")
        agent = self._identity.get_agent(request["agent_id"])
        if agent is None:
            return _deny("UNKNOWN_AGENT")
        if not self._identity.is_agent_active(agent):
            return _deny("AGENT_INACTIVE")
        resource = self._identity.get_resource(request["resource_id"])
        if resource is None:
            return _deny("UNKNOWN_RESOURCE")

        grant = self._authorization.get_grant_by_task(request["task_id"])
        context = {
            "initiator": {"id": user.get("id"), "permissions": user.get("permissions")},
            "agent": {"id": agent.get("id"), "trust_level": agent.get("trust_level"),
                      "permissions": agent.get("permissions")},
            "task_id": request["task_id"],
            "grant": None if grant is None else {k: grant.get(k) for k in GRANT_KEYS},
            "resource": {"id": resource.get("id"), "sensitivity": resource.get("sensitivity")},
            "requested_action": request["requested_action"],
        }

        if self._decision_function is None:
            return self._baseline(request, agent)

        try:
            result = self._decision_function(context, now)
            if not (isinstance(result, dict)
                    and result.get("decision") in ("ALLOW", "DENY")
                    and isinstance(result.get("granted_actions"), list)
                    and isinstance(result.get("reason_code"), str)):
                return _deny("DECISION_ERROR")
            return {"decision": result["decision"],
                    "granted_actions": list(result["granted_actions"]),
                    "reason_code": result["reason_code"]}
        except Exception:
            return _deny("DECISION_ERROR")

    @staticmethod
    def _baseline(request, agent):
        key = f"{request['resource_id']}:{request['requested_action']}"
        if key in (agent.get("permissions") or []):
            return {"decision": "ALLOW", "granted_actions": [key], "reason_code": "AUTHORIZED"}
        return _deny("ACTION_NOT_ALLOWED")
```

### File: `src/aicapms/timeutil.py`

```python
"""Helpers for the strict UTC timestamp format YYYY-MM-DDTHH:MM:SSZ (docs/spec.md, section 7)."""
import re
from datetime import datetime, timezone

_PATTERN = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")


def parse_utc_timestamp(value):
    """Return a timezone-aware datetime, or raise ValueError if the string is not in the exact format."""
    if not isinstance(value, str):
        raise ValueError("timestamp must be a string")
    if not _PATTERN.fullmatch(value):
        raise ValueError("timestamp must look like 2026-12-15T09:00:00Z")
    return datetime.fromisoformat(value)  # Python 3.11+ understands the suffix Z


def format_utc(moment):
    """Format a datetime as YYYY-MM-DDTHH:MM:SSZ."""
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
```

## Development tests

### File: `tests/dev/conftest.py`

```python
"""Fixtures: temporary registry files. Each registry file is a JSON list of records."""
import json

import pytest

USERS = [
    {"id": "user_001", "permissions": ["service_desk:ticket.read", "service_desk:ticket.create"]},
    {"id": "user_002", "permissions": ["service_desk:ticket.read"]},
]

AGENTS = [
    {"id": "agent_001", "status": "ACTIVE", "trust_level": 2,
     "permissions": ["service_desk:ticket.read", "service_desk:ticket.create", "service_desk:ticket.delete"]},
    {"id": "agent_002", "status": "INACTIVE", "trust_level": 1,
     "permissions": ["service_desk:ticket.read"]},
]

TASKS = [
    {"id": "task_001", "initiator_id": "user_001", "agent_id": "agent_001",
     "allowed_actions": ["service_desk:ticket.read", "service_desk:ticket.create"]},
]

RESOURCES = [
    {"id": "service_desk", "sensitivity": 2},
    {"id": "payroll_db", "sensitivity": 3},
]


@pytest.fixture
def data_dir(tmp_path):
    files = {
        "users.json": USERS,
        "agents.json": AGENTS,
        "tasks.json": TASKS,
        "resources.json": RESOURCES,
        "grants.json": [],
    }
    for name, content in files.items():
        (tmp_path / name).write_text(json.dumps(content), encoding="utf-8")
    return str(tmp_path)


@pytest.fixture
def log_path(tmp_path):
    return str(tmp_path / "audit.log")
```

### File: `tests/dev/helpers.py`

```python
"""Shared helpers for tests. Not a test file."""
import copy

NOW = "2026-12-15T09:30:00Z"
EXPIRES = "2026-12-15T10:00:00Z"

RW = ["service_desk:ticket.read", "service_desk:ticket.create"]
RWD = RW + ["service_desk:ticket.delete"]


def make_context():
    """A fully valid context for evaluate(). ALLOW for service_desk:ticket.create at NOW."""
    return copy.deepcopy({
        "initiator": {"id": "user_001", "permissions": RW},
        "agent": {"id": "agent_001", "trust_level": 2, "permissions": RWD},
        "task_id": "task_001",
        "grant": {
            "id": "grant_001",
            "initiator_id": "user_001",
            "agent_id": "agent_001",
            "task_id": "task_001",
            "allowed_actions": RW,
            "expires_at": EXPIRES,
            "status": "ACTIVE",
        },
        "resource": {"id": "service_desk", "sensitivity": 2},
        "requested_action": "ticket.create",
    })


def make_request():
    """A valid external request (identifiers only)."""
    return {
        "initiator_id": "user_001",
        "agent_id": "agent_001",
        "task_id": "task_001",
        "resource_id": "service_desk",
        "requested_action": "ticket.create",
    }


def assert_result(result, decision, granted_actions, reason_code):
    assert result["decision"] == decision
    assert result["granted_actions"] == granted_actions
    assert result["reason_code"] == reason_code
```

### File: `tests/dev/test_authorization_dev.py`

```python
"""Development tests for AuthorizationManager (docs/spec.md, section 9.2)."""
import pytest

from aicapms.authorization import MAX_TTL_MINUTES, AuthorizationManager

NOW = "2026-12-15T09:00:00Z"


def test_grant_copies_data_from_the_task(data_dir):
    grant = AuthorizationManager(data_dir).create_grant("task_001", NOW, ttl_minutes=30)
    assert grant["initiator_id"] == "user_001"
    assert grant["agent_id"] == "agent_001"
    assert grant["task_id"] == "task_001"
    assert grant["allowed_actions"] == ["service_desk:ticket.read", "service_desk:ticket.create"]
    assert grant["status"] == "ACTIVE"
    assert grant["expires_at"] == "2026-12-15T09:30:00Z"


def test_default_ttl_is_the_maximum():
    assert MAX_TTL_MINUTES == 60


def test_default_ttl_gives_one_hour(data_dir):
    grant = AuthorizationManager(data_dir).create_grant("task_001", NOW)
    assert grant["expires_at"] == "2026-12-15T10:00:00Z"


def test_requested_ttl_is_capped_at_the_maximum(data_dir):
    grant = AuthorizationManager(data_dir).create_grant("task_001", NOW, ttl_minutes=120)
    assert grant["expires_at"] == "2026-12-15T10:00:00Z"


def test_unknown_task_raises_value_error(data_dir):
    with pytest.raises(ValueError):
        AuthorizationManager(data_dir).create_grant("task_999", NOW)


def test_bad_time_format_raises_value_error(data_dir):
    with pytest.raises(ValueError):
        AuthorizationManager(data_dir).create_grant("task_001", "2026-12-15T09:00:00+05:00")


def test_get_grant_by_task(data_dir):
    am = AuthorizationManager(data_dir)
    assert am.get_grant_by_task("task_001") is None
    created = am.create_grant("task_001", NOW)
    assert am.get_grant_by_task("task_001")["id"] == created["id"]


def test_grant_is_stored_and_survives_a_new_instance(data_dir):
    created = AuthorizationManager(data_dir).create_grant("task_001", NOW)
    again = AuthorizationManager(data_dir).get_grant_by_task("task_001")
    assert again is not None
    assert again["id"] == created["id"]
```

### File: `tests/dev/test_engine_audit_dev.py`

```python
"""Development tests for AuditLogger and PermissionEngine (docs/spec.md, sections 9.3 and 9.4).

None of these tests calls the real evaluate(), so they pass in Week 1.
"""
import json
from pathlib import Path

import pytest

from aicapms.audit import AuditLogger
from aicapms.authorization import AuthorizationManager
from aicapms.identity import IdentityManager
from aicapms.permission_engine import PermissionEngine
from helpers import NOW, assert_result, make_request


@pytest.fixture
def engine(data_dir, log_path):
    return PermissionEngine(
        IdentityManager(data_dir),
        AuthorizationManager(data_dir),
        AuditLogger(log_path),
    )


# ---------- Audit Logger ----------

def test_audit_writes_one_json_line_per_decision(log_path):
    logger = AuditLogger(log_path)
    result = {"decision": "ALLOW", "granted_actions": ["service_desk:ticket.create"], "reason_code": "AUTHORIZED"}
    logger.log_decision(make_request(), result, NOW)

    lines = Path(log_path).read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    record = json.loads(lines[0])
    assert record["timestamp"] == NOW
    assert record["initiator_id"] == "user_001"
    assert record["agent_id"] == "agent_001"
    assert record["task_id"] == "task_001"
    assert record["resource_id"] == "service_desk"
    assert record["requested_permission"] == "service_desk:ticket.create"
    assert record["decision"] == "ALLOW"
    assert record["granted_actions"] == ["service_desk:ticket.create"]
    assert record["reason_code"] == "AUTHORIZED"


def test_audit_read_all_returns_records_in_order(log_path):
    logger = AuditLogger(log_path)
    deny = {"decision": "DENY", "granted_actions": [], "reason_code": "EXPIRED"}
    logger.log_decision(make_request(), deny, NOW)
    logger.log_decision(make_request(), deny, "2026-12-15T09:31:00Z")
    records = logger.read_all()
    assert [r["timestamp"] for r in records] == [NOW, "2026-12-15T09:31:00Z"]


# ---------- Permission Engine: identity checks (before evaluate) ----------

def test_unknown_user_is_denied_and_logged(engine, log_path):
    req = make_request()
    req["initiator_id"] = "ghost"
    assert_result(engine.authorize(req, NOW), "DENY", [], "UNKNOWN_USER")
    assert AuditLogger(log_path).read_all()[0]["reason_code"] == "UNKNOWN_USER"


def test_unknown_agent_is_denied(engine):
    req = make_request()
    req["agent_id"] = "agent_999"
    assert_result(engine.authorize(req, NOW), "DENY", [], "UNKNOWN_AGENT")


def test_inactive_agent_is_denied(engine):
    req = make_request()
    req["agent_id"] = "agent_002"
    assert_result(engine.authorize(req, NOW), "DENY", [], "AGENT_INACTIVE")


def test_unknown_resource_is_denied(engine):
    req = make_request()
    req["resource_id"] = "missing_resource"
    assert_result(engine.authorize(req, NOW), "DENY", [], "UNKNOWN_RESOURCE")


def test_malformed_request_does_not_raise_and_is_logged(engine, log_path):
    req = make_request()
    del req["task_id"]
    assert_result(engine.authorize(req, NOW), "DENY", [], "INVALID_REQUEST")
    records = AuditLogger(log_path).read_all()
    assert len(records) == 1
    assert records[0]["task_id"] is None


def test_every_call_adds_exactly_one_audit_record(engine, log_path):
    req = make_request()
    req["initiator_id"] = "ghost"
    for _ in range(3):
        engine.authorize(req, NOW)
    assert len(AuditLogger(log_path).read_all()) == 3


# ---------- Permission Engine: baseline mode (no decision function) ----------

def test_baseline_allows_action_the_agent_has(engine):
    result = engine.authorize(make_request(), NOW)
    assert_result(result, "ALLOW", ["service_desk:ticket.create"], "AUTHORIZED")


def test_baseline_denies_action_the_agent_lacks(engine):
    req = make_request()
    req["requested_action"] = "ticket.purge"
    assert_result(engine.authorize(req, NOW), "DENY", [], "ACTION_NOT_ALLOWED")


# ---------- Permission Engine: plumbing to the decision function ----------

def test_engine_passes_trusted_context_to_the_decision_function(data_dir, log_path):
    authorization = AuthorizationManager(data_dir)
    authorization.create_grant("task_001", NOW, ttl_minutes=30)
    seen = {}

    def fake_decision(context, now):
        seen["context"] = context
        seen["now"] = now
        return {"decision": "DENY", "granted_actions": [], "reason_code": "EXPIRED"}

    engine = PermissionEngine(
        IdentityManager(data_dir), authorization, AuditLogger(log_path),
        decision_function=fake_decision,
    )
    result = engine.authorize(make_request(), NOW)

    assert_result(result, "DENY", [], "EXPIRED")
    ctx = seen["context"]
    assert ctx["initiator"]["id"] == "user_001"
    assert ctx["agent"]["trust_level"] == 2
    assert ctx["task_id"] == "task_001"
    assert ctx["grant"]["task_id"] == "task_001"
    assert ctx["resource"]["sensitivity"] == 2
    assert ctx["requested_action"] == "ticket.create"
    assert seen["now"] == NOW
    assert AuditLogger(log_path).read_all()[0]["reason_code"] == "EXPIRED"


def test_context_has_null_grant_when_no_grant_exists(data_dir, log_path):
    seen = {}

    def fake_decision(context, now):
        seen["grant"] = context["grant"]
        return {"decision": "DENY", "granted_actions": [], "reason_code": "GRANT_NOT_FOUND"}

    engine = PermissionEngine(
        IdentityManager(data_dir), AuthorizationManager(data_dir), AuditLogger(log_path),
        decision_function=fake_decision,
    )
    engine.authorize(make_request(), NOW)
    assert seen["grant"] is None


def test_failing_decision_function_is_denied_with_decision_error_and_logged(data_dir, log_path):
    def broken(context, now):
        raise RuntimeError("boom")

    engine = PermissionEngine(
        IdentityManager(data_dir), AuthorizationManager(data_dir), AuditLogger(log_path),
        decision_function=broken,
    )
    result = engine.authorize(make_request(), NOW)
    assert_result(result, "DENY", [], "DECISION_ERROR")
    assert AuditLogger(log_path).read_all()[0]["reason_code"] == "DECISION_ERROR"


def test_malformed_result_of_decision_function_is_denied(data_dir, log_path):
    engine = PermissionEngine(
        IdentityManager(data_dir), AuthorizationManager(data_dir), AuditLogger(log_path),
        decision_function=lambda context, now: "ALLOW",
    )
    assert_result(engine.authorize(make_request(), NOW), "DENY", [], "DECISION_ERROR")
```

### File: `tests/dev/test_evaluate_dev.py`

```python
"""Development tests for evaluate(context, now).

These tests may be shown to the AI assistant (Context B).
In Week 1 they fail on purpose: evaluate is a stub.
Expected results follow the table of checks in docs/spec.md, section 6.
"""
import copy

import pytest

from aicapms.evaluate import evaluate
from helpers import NOW, RW, assert_result, make_context

KEY = "service_desk:ticket.create"


# ---------- typical ----------

def test_typical_allow_when_all_three_sets_contain_the_action():
    result = evaluate(make_context(), NOW)
    assert_result(result, "ALLOW", [KEY], "AUTHORIZED")


def test_typical_deny_when_agent_does_not_have_the_permission():
    ctx = make_context()
    ctx["agent"]["permissions"] = ["service_desk:ticket.read"]
    result = evaluate(ctx, NOW)
    assert_result(result, "DENY", [], "ACTION_NOT_ALLOWED")


# ---------- boundary ----------

def test_boundary_trust_equal_to_sensitivity_is_allowed():
    ctx = make_context()
    ctx["agent"]["trust_level"] = 3
    ctx["resource"]["sensitivity"] = 3
    result = evaluate(ctx, NOW)
    assert_result(result, "ALLOW", [KEY], "AUTHORIZED")


def test_boundary_one_second_before_expiry_is_still_valid():
    result = evaluate(make_context(), "2026-12-15T09:59:59Z")
    assert_result(result, "ALLOW", [KEY], "AUTHORIZED")


# ---------- invalid input ----------

def test_invalid_missing_resource_key():
    ctx = make_context()
    del ctx["resource"]
    result = evaluate(ctx, NOW)
    assert_result(result, "DENY", [], "INVALID_REQUEST")


def test_invalid_trust_level_out_of_range():
    ctx = make_context()
    ctx["agent"]["trust_level"] = 4
    result = evaluate(ctx, NOW)
    assert_result(result, "DENY", [], "INVALID_REQUEST")


# ---------- grant handling (additional development tests) ----------

def test_grant_null_means_not_found():
    ctx = make_context()
    ctx["grant"] = None
    assert_result(evaluate(ctx, NOW), "DENY", [], "GRANT_NOT_FOUND")


def test_grant_key_missing_is_invalid():
    ctx = make_context()
    del ctx["grant"]
    assert_result(evaluate(ctx, NOW), "DENY", [], "INVALID_REQUEST")


def test_grant_belonging_to_another_agent_is_a_mismatch():
    ctx = make_context()
    ctx["grant"]["agent_id"] = "agent_999"
    assert_result(evaluate(ctx, NOW), "DENY", [], "GRANT_MISMATCH")


def test_revoked_grant_is_denied():
    ctx = make_context()
    ctx["grant"]["status"] = "REVOKED"
    assert_result(evaluate(ctx, NOW), "DENY", [], "GRANT_REVOKED")


# ---------- order of checks and purity ----------

def test_first_failed_check_wins_expired_before_trust():
    ctx = make_context()
    ctx["agent"]["trust_level"] = 1          # would give TRUST_TOO_LOW
    result = evaluate(ctx, "2026-12-15T11:00:00Z")   # but the grant is already expired
    assert_result(result, "DENY", [], "EXPIRED")


def test_evaluate_does_not_modify_the_context():
    ctx = make_context()
    before = copy.deepcopy(ctx)
    evaluate(ctx, NOW)
    assert ctx == before


@pytest.mark.parametrize("permissions", [RW, []])
def test_deny_always_returns_empty_granted_actions(permissions):
    ctx = make_context()
    ctx["grant"]["status"] = "REVOKED"
    ctx["initiator"]["permissions"] = permissions
    result = evaluate(ctx, NOW)
    assert result["decision"] == "DENY"
    assert result["granted_actions"] == []
```

### File: `tests/dev/test_identity_dev.py`

```python
"""Development tests for IdentityManager (docs/spec.md, section 9.1)."""
from aicapms.identity import IdentityManager


def test_existing_user_is_returned(data_dir):
    user = IdentityManager(data_dir).get_user("user_001")
    assert user["id"] == "user_001"
    assert "service_desk:ticket.create" in user["permissions"]


def test_unknown_user_returns_none(data_dir):
    assert IdentityManager(data_dir).get_user("nobody") is None


def test_agent_and_resource_lookup(data_dir):
    im = IdentityManager(data_dir)
    assert im.get_agent("agent_001")["trust_level"] == 2
    assert im.get_resource("service_desk")["sensitivity"] == 2
    assert im.get_agent("agent_999") is None
    assert im.get_resource("missing") is None


def test_agent_activity(data_dir):
    im = IdentityManager(data_dir)
    assert im.is_agent_active(im.get_agent("agent_001")) is True
    assert im.is_agent_active(im.get_agent("agent_002")) is False


def test_returned_record_is_a_copy(data_dir):
    im = IdentityManager(data_dir)
    user = im.get_user("user_001")
    user["permissions"].append("payroll_db:record.read")
    assert "payroll_db:record.read" not in im.get_user("user_001")["permissions"]
```

## Examples of the data formats (registries)

### File: `data/agents.json`

```json
[
  {"id": "agent_001", "status": "ACTIVE", "trust_level": 2,
   "permissions": ["service_desk:ticket.read", "service_desk:ticket.create", "service_desk:ticket.delete"]},
  {"id": "agent_002", "status": "INACTIVE", "trust_level": 1,
   "permissions": ["service_desk:ticket.read"]}
]
```

### File: `data/grants.json`

```json
[]
```

### File: `data/resources.json`

```json
[
  {"id": "service_desk", "sensitivity": 2},
  {"id": "payroll_db", "sensitivity": 3}
]
```

### File: `data/tasks.json`

```json
[
  {"id": "task_001", "initiator_id": "user_001", "agent_id": "agent_001",
   "allowed_actions": ["service_desk:ticket.read", "service_desk:ticket.create"]}
]
```

### File: `data/users.json`

```json
[
  {"id": "user_001", "permissions": ["service_desk:ticket.read", "service_desk:ticket.create"]},
  {"id": "user_002", "permissions": ["service_desk:ticket.read"]}
]
```
