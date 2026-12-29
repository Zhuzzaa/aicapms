"""Tests of separate components and of the requirements that describe the code (NFR-2, NFR-3, NFR-5)."""
import ast
import json
import shutil
from pathlib import Path

import pytest

from aicapms.authorization import AuthorizationManager
from aicapms.delegation import DelegationManager, RegistryError, policy
from aicapms.delegation import store as store_module
from aicapms.delegation.journal import DelegationJournal
from aicapms.delegation.model import Link
from aicapms.delegation.store import DelegationStore
from aicapms.identity import IdentityManager

ROOT = Path(__file__).resolve().parents[2]
NOW = "2026-12-15T09:00:00Z"
READ, CREATE = "desk:read", "desk:create"


def link(agent, actions=(READ,), expires="2026-12-15T10:00:00Z", status="ACTIVE"):
    return Link(f"link_{agent}", "u", agent, "t", tuple(actions), expires, status)


def agent(name, *permissions, trust=2):
    return {"id": name, "status": "ACTIVE", "trust_level": trust, "permissions": list(permissions)}


@pytest.fixture
def world(tmp_path):
    data = tmp_path / "data"
    shutil.copytree(ROOT / "examples" / "delegation" / "data", data)
    grants = AuthorizationManager(str(data))
    grants.create_grant("task_001", NOW)
    journal = DelegationJournal(str(tmp_path / "journal.jsonl"))
    return data, DelegationManager(str(data), IdentityManager(str(data)), grants, journal), journal


def delegation(**change):
    return {"delegator_id": "agent_001", "delegatee_id": "agent_003", "task_id": "task_001",
            "actions": ["service_desk:ticket.read"], "ttl_minutes": 30, **change}


def access(**change):
    return {"initiator_id": "user_001", "agent_id": "agent_003", "task_id": "task_001",
            "resource_id": "service_desk", "requested_action": "ticket.read", **change}


# ---------- policy: rules without files ----------

@pytest.mark.parametrize("removed_from", ["initiator", "agent a", "agent b", "link a", "link b"])
def test_an_action_missing_in_any_set_is_not_effective(removed_from):
    def having(name):
        return [READ] if name == removed_from else [READ, CREATE]
    allowed = policy.effective_actions(
        {"id": "u", "permissions": having("initiator")},
        [link("a", having("link a")), link("b", having("link b"))],
        {"a": agent("a", *having("agent a")), "b": agent("b", *having("agent b"))})
    assert allowed == {READ}


def test_middle_link_limits_the_last_one_even_if_the_last_was_extended():
    """NFR-2 where only the middle link stands in the way: initiator and all agents have the action."""
    agents = {name: agent(name, READ, CREATE) for name in "abc"}
    links = [link("a", [READ, CREATE]), link("b", [READ]), link("c", [READ, CREATE])]
    result, failed = policy.decide({"id": "u", "permissions": [READ, CREATE]}, links, agents,
                                   {"id": "desk", "sensitivity": 2}, "create", NOW)
    assert (result["reason_code"], failed) == ("ACTION_NOT_ALLOWED", "b")


@pytest.mark.parametrize("ttl, expected", [
    (30, "2026-12-15T09:30:00Z"),                # requested time
    (60, "2026-12-15T09:40:00Z"),                # shortest link of the chain
    (10 ** 30, "2026-12-15T09:40:00Z"),          # no overflow for a huge number
])
def test_expiry_is_the_earliest_limit(ttl, expected):
    links = [link("a"), link("b", expires="2026-12-15T09:40:00Z")]
    assert policy.delegation_expiry(links, NOW, ttl, 60) == expected


def test_expiry_never_exceeds_the_maximum_time():
    assert policy.delegation_expiry([link("a", expires="2026-12-16T09:00:00Z")], NOW, 500, 60) == "2026-12-15T10:00:00Z"


def test_policy_does_not_import_input_output_modules():
    tree = ast.parse(Path(policy.__file__).read_text(encoding="utf-8"))
    names = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    names |= {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    calls = {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    assert names == {"datetime", "aicapms.evaluate", "aicapms.timeutil"}
    assert not calls & {"open", "print", "input"}


# ---------- store ----------

def test_failed_write_keeps_the_previous_content(world, monkeypatch):
    data, manager, _ = world
    manager.delegate(delegation(), NOW)
    before = DelegationStore(str(data)).load()

    def broken_dump(records, f, **options):
        f.write('[{"id": ')
        raise OSError("disk full")

    monkeypatch.setattr(store_module.json, "dump", broken_dump)
    with pytest.raises(OSError):
        manager.revoke("dlg_001", NOW)
    assert DelegationStore(str(data)).load() == before


def test_repeated_id_is_damage(world):
    data, manager, _ = world
    manager.delegate(delegation(), NOW)
    path = data / "delegations.json"
    path.write_text(json.dumps(json.loads(path.read_text()) * 2))
    assert manager.authorize(access(), NOW)["reason_code"] == "REGISTRY_INVALID"


def test_damaged_root_grant_is_denied(world):
    data, manager, _ = world
    (data / "grants.json").write_text('[{"id": "grant_001", "task_id": "task_001"}]')
    assert manager.authorize(access(agent_id="agent_001"), NOW)["reason_code"] == "REGISTRY_INVALID"
    assert manager.delegate(delegation(), NOW)["reason_code"] == "REGISTRY_INVALID"


# ---------- manager: remaining reason codes ----------

@pytest.mark.parametrize("change, code", [
    ({"delegator_id": "agent_999"}, "UNKNOWN_AGENT"),
    ({"delegatee_id": "agent_999"}, "UNKNOWN_AGENT"),
    ({"task_id": "task_999"}, "GRANT_NOT_FOUND"),
    ({"delegator_id": "agent_003", "delegatee_id": "agent_004"}, "NO_DELEGATION"),
])
def test_delegate_rejects_unknown_participants(world, change, code):
    data, manager, _ = world
    assert manager.delegate(delegation(**change), NOW)["reason_code"] == code
    assert not (data / "delegations.json").exists()


@pytest.mark.parametrize("change, code", [
    ({"initiator_id": "ghost"}, "UNKNOWN_USER"),
    ({"agent_id": "ghost"}, "UNKNOWN_AGENT"),
    ({"resource_id": "ghost"}, "UNKNOWN_RESOURCE"),
    ({"requested_action": ""}, "INVALID_REQUEST"),
    ({"task_id": ["task_001"]}, "INVALID_REQUEST"),
])
def test_authorize_denies_bad_identifiers(world, change, code):
    assert world[1].authorize(access(**change), NOW)["reason_code"] == code


def test_delegator_with_expired_or_revoked_grant_cannot_delegate(world):
    data, manager, _ = world
    assert manager.delegate(delegation(), "2026-12-15T10:00:00Z")["reason_code"] == "EXPIRED"
    AuthorizationManager(str(data)).revoke_grant("grant_001")
    assert manager.delegate(delegation(), NOW)["reason_code"] == "GRANT_REVOKED"


def test_request_of_another_initiator_does_not_match_the_grant(world):
    data, manager, _ = world
    manager.delegate(delegation(), NOW)
    users = json.loads((data / "users.json").read_text())
    (data / "users.json").write_text(json.dumps(users + [{**users[0], "id": "user_002"}]))
    result = manager.authorize(access(initiator_id="user_002"), NOW)
    assert (result["reason_code"], result["failed_at"]) == ("GRANT_MISMATCH", "agent_001")


def test_revocation_reports_what_happened(world):
    data, manager, journal = world
    assert manager.revoke("dlg_001", NOW) is False
    assert journal.read_all() == []
    with pytest.raises(ValueError):
        manager.revoke("dlg_001", "tomorrow")
    (data / "delegations.json").write_text("{}")
    with pytest.raises(RegistryError):
        manager.revoke("dlg_001", NOW)


# ---------- journal ----------

@pytest.mark.parametrize("bad", [None, [], {"agent_id": object()}, {"agent_id": "\ud800", "task_id": {"a": {1}}}])
def test_any_request_is_journaled_without_an_exception(world, bad):
    _, manager, journal = world
    assert manager.authorize(bad, NOW)["reason_code"] == "INVALID_REQUEST"
    assert manager.delegate(bad, object())["reason_code"] == "INVALID_REQUEST"
    assert [r["event"] for r in journal.read_all()] == ["AUTHORIZE", "DELEGATE"]


def test_line_breaks_in_a_request_cannot_forge_a_record(world):
    _, manager, journal = world
    manager.authorize(access(agent_id='x"}\n{"event": "AUTHORIZE", "decision": "ALLOW"}'), NOW)
    records = journal.read_all()
    assert len(records) == 1 and records[0]["decision"] == "DENY"


def test_every_result_is_journaled_with_the_chain_that_was_checked(world):
    """FR-11. The chain of a delegation request is the chain of the delegator."""
    _, manager, journal = world
    manager.delegate(delegation(), NOW)
    manager.delegate(delegation(delegator_id="agent_003", delegatee_id="agent_001"), NOW)
    manager.delegate(delegation(task_id="task_999"), NOW)
    manager.authorize(access(), NOW)
    assert [r["chain"] for r in journal.read_all()] == [
        ["agent_001"], ["agent_001", "agent_003"], [], ["agent_001", "agent_003"]]


# ---------- chain resolver: records that are valid one by one but do not fit together ----------

def record(number, parent, source, target, task="task_001"):
    return {"id": f"dlg_{number:03d}", "task_id": task, "parent_id": parent, "delegator_id": source,
            "delegatee_id": target, "actions": ["service_desk:ticket.read"], "created_at": NOW,
            "expires_at": "2026-12-15T09:30:00Z", "status": "ACTIVE"}


@pytest.mark.parametrize("records", [
    pytest.param([record(1, "grant_001", "agent_005", "agent_004")], id="delegator does not hold the root grant"),
    pytest.param([record(1, "grant_001", "agent_001", "agent_003"),
                  record(2, "dlg_001", "agent_005", "agent_004")], id="delegator did not receive the parent"),
    pytest.param([record(1, "grant_001", "agent_001", "agent_003", task="task_002"),
                  record(2, "dlg_001", "agent_003", "agent_004")], id="parent belongs to another task"),
])
def test_forged_links_give_a_broken_chain(world, records):
    data, manager, _ = world
    (data / "delegations.json").write_text(json.dumps(records))
    assert manager.authorize(access(agent_id="agent_004"), NOW)["reason_code"] == "BROKEN_CHAIN"


def test_new_content_appears_only_through_an_atomic_replace(world, monkeypatch):
    data, manager, _ = world
    manager.delegate(delegation(), NOW)
    before = DelegationStore(str(data)).load()

    def broken_replace(source, target):
        raise OSError("interrupted")

    monkeypatch.setattr(store_module.os, "replace", broken_replace)
    with pytest.raises(OSError):
        manager.revoke("dlg_001", NOW)
    assert DelegationStore(str(data)).load() == before
