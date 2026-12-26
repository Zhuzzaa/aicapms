```python
import re
from datetime import datetime


_TIME_PATTERN = re.compile(
    r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$"
)


def _is_non_empty_string(value):
    return isinstance(value, str) and bool(value.strip())


def _is_string_list(value):
    return isinstance(value, list) and all(
        isinstance(item, str) for item in value
    )


def _is_valid_time(value):
    if not isinstance(value, str):
        return False

    if not _TIME_PATTERN.fullmatch(value):
        return False

    try:
        datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
        return True
    except (ValueError, OverflowError):
        return False


def _is_valid_level(value):
    return (
        isinstance(value, int)
        and not isinstance(value, bool)
        and 1 <= value <= 3
    )


def _invalid_context(context, now):
    if not isinstance(context, dict):
        return True

    required_keys = (
        "initiator",
        "agent",
        "task_id",
        "grant",
        "resource",
        "requested_action",
    )

    if any(key not in context for key in required_keys):
        return True

    initiator = context["initiator"]
    agent = context["agent"]
    resource = context["resource"]
    grant = context["grant"]

    if not isinstance(initiator, dict):
        return True

    if not isinstance(agent, dict):
        return True

    if not isinstance(resource, dict):
        return True

    if not _is_non_empty_string(initiator.get("id")):
        return True

    if not _is_non_empty_string(agent.get("id")):
        return True

    if not _is_non_empty_string(context["task_id"]):
        return True

    if not _is_non_empty_string(resource.get("id")):
        return True

    if not _is_non_empty_string(context["requested_action"]):
        return True

    if not _is_string_list(initiator.get("permissions")):
        return True

    if not _is_string_list(agent.get("permissions")):
        return True

    if not _is_valid_level(agent.get("trust_level")):
        return True

    if not _is_valid_level(resource.get("sensitivity")):
        return True

    if not _is_valid_time(now):
        return True

    if grant is None:
        return False

    if not isinstance(grant, dict):
        return True

    grant_required_keys = (
        "id",
        "initiator_id",
        "agent_id",
        "task_id",
        "allowed_actions",
        "expires_at",
        "status",
    )

    if any(key not in grant for key in grant_required_keys):
        return True

    for key in ("id", "initiator_id", "agent_id", "task_id"):
        if not _is_non_empty_string(grant[key]):
            return True

    if not _is_string_list(grant["allowed_actions"]):
        return True

    if not _is_valid_time(grant["expires_at"]):
        return True

    if grant["status"] not in ("ACTIVE", "REVOKED"):
        return True

    return False


def evaluate(context: dict, now: str) -> dict:
    """Returns an authorization decision without modifying the input."""

    def deny(reason_code):
        return {
            "decision": "DENY",
            "granted_actions": [],
            "reason_code": reason_code,
        }

    try:
        if _invalid_context(context, now):
            return deny("INVALID_REQUEST")

        initiator = context["initiator"]
        agent = context["agent"]
        task_id = context["task_id"]
        grant = context["grant"]
        resource = context["resource"]
        requested_action = context["requested_action"]

        if grant is None:
            return deny("GRANT_NOT_FOUND")

        if (
            grant["initiator_id"] != initiator["id"]
            or grant["agent_id"] != agent["id"]
            or grant["task_id"] != task_id
        ):
            return deny("GRANT_MISMATCH")

        if grant["status"] == "REVOKED":
            return deny("GRANT_REVOKED")

        current_time = datetime.strptime(
            now, "%Y-%m-%dT%H:%M:%SZ"
        )
        expiration_time = datetime.strptime(
            grant["expires_at"], "%Y-%m-%dT%H:%M:%SZ"
        )

        if current_time >= expiration_time:
            return deny("EXPIRED")

        if agent["trust_level"] < resource["sensitivity"]:
            return deny("TRUST_TOO_LOW")

        permission_key = f"{resource['id']}:{requested_action}"

        effective_permissions = (
            set(initiator["permissions"])
            & set(agent["permissions"])
            & set(grant["allowed_actions"])
        )

        if permission_key not in effective_permissions:
            return deny("ACTION_NOT_ALLOWED")

        return {
            "decision": "ALLOW",
            "granted_actions": [permission_key],
            "reason_code": "AUTHORIZED",
        }

    except Exception:
        return deny("INVALID_REQUEST")
```