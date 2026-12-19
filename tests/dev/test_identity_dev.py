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
