"""Request Validator: checks external data at the trust boundary."""
from aicapms.permission_engine import REQUEST_KEYS
from aicapms.timeutil import parse_utc_timestamp

DELEGATION_IDS = ("delegator_id", "delegatee_id", "task_id")


def is_text(value):
    return isinstance(value, str) and bool(value)


def is_timestamp(value):
    try:
        parse_utc_timestamp(value)
    except ValueError:
        return False
    return True


def is_permission(value):
    """A permission is `resource:action` with both parts non-empty."""
    if not isinstance(value, str):
        return False
    resource, _, action = value.partition(":")
    return bool(resource and action)


def clean_delegation_request(request, now):
    """Return a new dictionary with the known fields only, or None if the request is malformed."""
    if not isinstance(request, dict) or not is_timestamp(now):
        return None
    if not all(is_text(request.get(key)) for key in DELEGATION_IDS):
        return None
    actions, ttl = request.get("actions"), request.get("ttl_minutes")
    if not isinstance(actions, list) or not actions or not all(map(is_permission, actions)):
        return None
    if isinstance(ttl, bool) or not isinstance(ttl, int) or ttl <= 0:
        return None
    clean = {key: request[key] for key in DELEGATION_IDS}
    clean["actions"] = sorted(set(actions))
    clean["ttl_minutes"] = ttl
    return clean


def clean_access_request(request, now):
    """Return a new dictionary with the five identifiers, or None if the request is malformed."""
    if not isinstance(request, dict) or not is_timestamp(now):
        return None
    if not all(is_text(request.get(key)) for key in REQUEST_KEYS):
        return None
    return {key: request[key] for key in REQUEST_KEYS}
