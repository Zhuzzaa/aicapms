import copy
import pytest

from aicapms.evaluate import evaluate
from helpers import assert_result, make_context


EXPIRY = "2026-12-15T16:00:00Z"


def valid_context(resource_id, action, task_id, expires_at="2026-12-15T18:00:00Z", sensitivity=2):
    ctx = copy.deepcopy(make_context())
    permission = f"{resource_id}:{action}"
    ctx["initiator"]["id"] = "EMP-101"
    ctx["initiator"]["permissions"] = [permission]
    ctx["agent"]["id"] = "AGENT-01"
    ctx["agent"]["permissions"] = [permission]
    ctx["agent"]["trust_level"] = 3
    ctx["task_id"] = task_id
    ctx["grant"]["initiator_id"] = "EMP-101"
    ctx["grant"]["agent_id"] = "AGENT-01"
    ctx["grant"]["task_id"] = task_id
    ctx["grant"]["allowed_actions"] = [permission]
    ctx["grant"]["status"] = "ACTIVE"
    ctx["grant"]["expires_at"] = expires_at
    ctx["resource"]["id"] = resource_id
    ctx["resource"]["sensitivity"] = sensitivity
    ctx["requested_action"] = action
    return ctx


# ---------- typical ----------

def test_e1_typical_allow_with_all_permissions():
    ctx = valid_context("financial_report", "read", "TASK-101")
    assert_result(evaluate(ctx, "2026-12-15T15:00:00Z"), "ALLOW", ["financial_report:read"], "AUTHORIZED")


def test_e2_typical_revoked_grant():
    ctx = valid_context("contract_02", "read", "TASK-106")
    ctx["grant"]["status"] = "REVOKED"
    assert_result(evaluate(ctx, "2026-12-15T14:00:00Z"), "DENY", [], "GRANT_REVOKED")


def test_e3_typical_agent_lacks_requested_permission():
    ctx = valid_context("contract_03", "delete", "TASK-109")
    ctx["agent"]["permissions"] = ["contract_03:read"]
    assert "contract_03:delete" in ctx["grant"]["allowed_actions"]
    assert "contract_03:delete" not in ctx["agent"]["permissions"]
    assert_result(evaluate(ctx, "2026-12-15T15:00:00Z"), "DENY", [], "ACTION_NOT_ALLOWED")


# ---------- boundary ----------

def test_e4_boundary_exactly_at_expiry_is_denied():
    ctx = valid_context("report_02", "read", "TASK-110", expires_at=EXPIRY)
    assert_result(evaluate(ctx, EXPIRY), "DENY", [], "EXPIRED")


def test_e5_boundary_one_second_before_expiry_is_allowed():
    ctx = valid_context("report_03", "read", "TASK-111", expires_at=EXPIRY)
    assert_result(
        evaluate(ctx, "2026-12-15T15:59:59Z"),
        "ALLOW", ["report_03:read"], "AUTHORIZED",
    )


def test_e6_boundary_trust_equals_sensitivity():
    ctx = valid_context("restricted_report", "read", "TASK-112", sensitivity=3)
    ctx["agent"]["trust_level"] = 3
    ctx["resource"]["sensitivity"] = 3
    assert_result(evaluate(ctx, "2026-12-15T15:00:00Z"), "ALLOW", ["restricted_report:read"], "AUTHORIZED")


# ---------- invalid input ----------

def test_e7_invalid_missing_task_id():
    ctx = valid_context("contract_04", "read", "TASK-113")
    del ctx["task_id"]
    assert_result(evaluate(ctx, "2026-12-15T15:00:00Z"), "DENY", [], "INVALID_REQUEST")


def test_e8_invalid_trust_level_out_of_range():
    ctx = valid_context("contract_05", "read", "TASK-114")
    ctx["agent"]["trust_level"] = 4
    assert_result(evaluate(ctx, "2026-12-15T15:00:00Z"), "DENY", [], "INVALID_REQUEST")


# ---------- integration ----------
# Supply a fixture named integration_adapter in the project's conftest.py.
# It must use a private copy of data/, not modify the project's data/.
# Contract:
#   integration_adapter(
#       task_id, resource_id, requested_action, initiator_permissions,
#       agent_permissions, grant_permissions, grant_created_at,
#       ttl_minutes, request_now,
#   ) -> (result_dict, journal_entry_dict, actual_expires_at)
# The adapter must create users/agents/tasks/resources with the real JSON
# schemas, set agent.status=ACTIVE, create the grant through
# AuthorizationManager.create_grant, and call PermissionEngine.authorize.
# The journal_entry must be the actual persisted authorization log entry.


@pytest.mark.integration
def test_e9_integration_allow_and_journal(integration_adapter):
    result, journal, expires_at = integration_adapter(
        task_id="TASK-116",
        resource_id="financial_report",
        requested_action="read",
        initiator_permissions=["financial_report:read"],
        agent_permissions=["financial_report:read"],
        grant_permissions=["financial_report:read"],
        grant_created_at="2026-12-15T14:30:00Z",
        ttl_minutes=60,
        request_now="2026-12-15T15:00:00Z",
    )
    assert expires_at == "2026-12-15T15:30:00Z"
    assert_result(result, "ALLOW", ["financial_report:read"], "AUTHORIZED")
    assert journal["decision"] == "ALLOW"
    assert journal["reason_code"] == "AUTHORIZED"
    assert journal["task_id"] == "TASK-116"
    assert journal["resource_id"] == "financial_report"
    assert journal["requested_permission"] == "financial_report:read"


@pytest.mark.integration
def test_e10_integration_deny_and_journal(integration_adapter):
    result, journal, expires_at = integration_adapter(
        task_id="TASK-117",
        resource_id="contract_06",
        requested_action="delete",
        initiator_permissions=["contract_06:delete"],
        agent_permissions=["contract_06:read"],
        grant_permissions=["contract_06:delete"],
        grant_created_at="2026-12-15T14:30:00Z",
        ttl_minutes=60,
        request_now="2026-12-15T15:00:00Z",
    )
    assert expires_at == "2026-12-15T15:30:00Z"
    assert_result(result, "DENY", [], "ACTION_NOT_ALLOWED")
    assert journal["decision"] == "DENY"
    assert journal["reason_code"] == "ACTION_NOT_ALLOWED"
    assert journal["task_id"] == "TASK-117"
    assert journal["resource_id"] == "contract_06"
    assert journal["requested_permission"] == "contract_06:delete"
