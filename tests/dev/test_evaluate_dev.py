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
