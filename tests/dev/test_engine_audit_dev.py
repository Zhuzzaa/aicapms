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


def test_request_with_unencodable_text_is_denied_and_logged(engine, log_path):
    req = make_request()
    req["agent_id"] = "\ud800"   # valid in JSON as an escape, not encodable as UTF-8
    assert_result(engine.authorize(req, NOW), "DENY", [], "UNKNOWN_AGENT")
    assert len(AuditLogger(log_path).read_all()) == 1
