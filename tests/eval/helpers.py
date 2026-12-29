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
