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
