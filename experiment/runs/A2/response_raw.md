import re
from datetime import datetime


_TIME_PATTERN = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z"
)

_RESULT_KEYS = ("decision", "granted_actions", "reason_code")


def _deny(reason_code: str) -> dict:
    return {
        "decision": "DENY",
        "granted_actions": [],
        "reason_code": reason_code,
    }


def _is_non_empty_string(value: object) -> bool:
    return isinstance(value, str) and bool(value)


def _is_string_list(value: object) -> bool:
    return isinstance(value, list) and all(
        isinstance(item, str) for item in value
    )


def _is_valid_level(value: object) -> bool:
    return (
        isinstance(value, int)
        and not isinstance(value, bool)
        and 1 <= value <= 3
    )


def _parse_utc(value: object) -> datetime | None:
    """Validate and parse a UTC timestamp in the exact required format."""
    if not isinstance(value, str):
        return None

    if _TIME_PATTERN.fullmatch(value) is None:
        return None

    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except (ValueError, OverflowError):
        return None


def _validate_context(context: object, now: object) -> bool:
    """Validate all structural requirements before authorization checks."""
    if not isinstance(context, dict):
        return False

    required_keys = (
        "initiator",
        "agent",
        "task_id",
        "grant",
        "resource",
        "requested_action",
    )

    if any(key not in context for key in required_keys):
        return False

    initiator = context["initiator"]
    agent = context["agent"]
    resource = context["resource"]
    grant = context["grant"]

    if not isinstance(initiator, dict):
        return False

    if not isinstance(agent, dict):
        return False

    if not isinstance(resource, dict):
        return False

    if not _is_non_empty_string(initiator.get("id")):
        return False

    if not _is_non_empty_string(agent.get("id")):
        return False

    if not _is_non_empty_string(context.get("task_id")):
        return False

    if not _is_non_empty_string(resource.get("id")):
        return False

    if not _is_non_empty_string(context.get("requested_action")):
        return False

    if not _is_string_list(initiator.get("permissions")):
        return False

    if not _is_string_list(agent.get("permissions")):
        return False

    if not _is_valid_level(agent.get("trust_level")):
        return False

    if not _is_valid_level(resource.get("sensitivity")):
        return False

    if _parse_utc(now) is None:
        return False

    # A missing grant key is invalid, but an explicitly null grant
    # is handled separately by the GRANT_NOT_FOUND check.
    if grant is None:
        return True

    if not isinstance(grant, dict):
        return False

    grant_required_fields = (
        "id",
        "initiator_id",
        "agent_id",
        "task_id",
        "allowed_actions",
        "expires_at",
        "status",
    )

    if any(field not in grant for field in grant_required_fields):
        return False

    for field in ("id", "initiator_id", "agent_id", "task_id"):
        if not _is_non_empty_string(grant[field]):
            return False

    if not _is_string_list(grant["allowed_actions"]):
        return False

    if _parse_utc(grant["expires_at"]) is None:
        return False

    if grant["status"] not in ("ACTIVE", "REVOKED"):
        return False

    return True


def evaluate(context: dict, now: str) -> dict:
    """
    Evaluate whether an agent is authorized to perform a requested action.

    Returns exactly:
        {
            "decision": "ALLOW" | "DENY",
            "granted_actions": list[str],
            "reason_code": str
        }

    The function is pure: it does not modify the input or perform
    external operations.
    """
    try:
        # Check 1: Structural validation.
        if not _validate_context(context, now):
            return _deny("INVALID_REQUEST")

        initiator = context["initiator"]
        agent = context["agent"]
        grant = context["grant"]
        resource = context["resource"]

        # Check 2: Grant existence.
        if grant is None:
            return _deny("GRANT_NOT_FOUND")

        # Check 3: Grant ownership and task matching.
        if (
            grant["initiator_id"] != initiator["id"]
            or grant["agent_id"] != agent["id"]
            or grant["task_id"] != context["task_id"]
        ):
            return _deny("GRANT_MISMATCH")

        # Check 4: Grant revocation.
        if grant["status"] == "REVOKED":
            return _deny("GRANT_REVOKED")

        # Check 5: Grant expiration.
        current_time = _parse_utc(now)
        expiration_time = _parse_utc(grant["expires_at"])

        if current_time is None or expiration_time is None:
            return _deny("INVALID_REQUEST")

        if current_time >= expiration_time:
            return _deny("EXPIRED")

        # Check 6: Agent trust level against resource sensitivity.
        if agent["trust_level"] < resource["sensitivity"]:
            return _deny("TRUST_TOO_LOW")

        # Check 7: Effective permission intersection.
        permission_key = (
            resource["id"] + ":" + context["requested_action"]
        )

        initiator_permissions = set(initiator["permissions"])
        agent_permissions = set(agent["permissions"])
        grant_permissions = set(grant["allowed_actions"])

        effective_permissions = (
            initiator_permissions
            & agent_permissions
            & grant_permissions
        )

        if permission_key not in effective_permissions:
            return _deny("ACTION_NOT_ALLOWED")

        # All authorization checks passed.
        return {
            "decision": "ALLOW",
            "granted_actions": [permission_key],
            "reason_code": "AUTHORIZED",
        }

    except Exception:
        # Unexpected malformed input or runtime errors must never
        # escape the authorization boundary.
        return _deny("INVALID_REQUEST")