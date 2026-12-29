"""Delegation Policy: pure rules over a chain. No files, no journal, no clock (NFR-3).

`links` is a chain from the root grant to an agent; `agents` maps an agent id to its current record.
"""
from datetime import timedelta

from aicapms.evaluate import evaluate
from aicapms.timeutil import format_utc, parse_utc_timestamp


def _permissions(record):
    """Permissions of a registry record. Anything unexpected gives no rights."""
    value = record.get("permissions") if isinstance(record, dict) else None
    return {p for p in value if isinstance(p, str)} if isinstance(value, list) else set()


def _agent_problem(agent):
    if agent is None:
        return "UNKNOWN_AGENT"
    return None if agent.get("status") == "ACTIVE" else "AGENT_INACTIVE"


def dead_link(links, agents, now):
    """Return the reason code of the first link that is not live, or None if the chain is live (FR-6)."""
    moment = parse_utc_timestamp(now)
    for link in links:
        problem = _agent_problem(agents.get(link.agent_id))
        if problem:
            return problem
        if link.status == "REVOKED":
            return "GRANT_REVOKED"
        if moment >= parse_utc_timestamp(link.expires_at):
            return "EXPIRED"
    return None


def effective_actions(initiator, links, agents):
    """Actions allowed by the initiator, by every agent and by every link of the chain (FR-2)."""
    allowed = _permissions(initiator)
    for link in links:
        allowed &= _permissions(agents.get(link.agent_id)) & set(link.actions)
    return allowed


def delegation_expiry(links, now, ttl_minutes, max_ttl_minutes):
    """The earliest of the requested time, the maximum time and the expiry of the chain (FR-3)."""
    start = parse_utc_timestamp(now)
    remaining = min(parse_utc_timestamp(link.expires_at) for link in links) - start
    requested = timedelta(minutes=min(ttl_minutes, max_ttl_minutes))
    return format_utc(start + min(requested, remaining))


def decide(initiator, links, agents, resource, action, now):
    """Apply evaluate() to every link from the root (FR-7). Return (result, failed agent or None)."""
    result = None
    for link in links:
        agent = agents.get(link.agent_id)
        problem = _agent_problem(agent)
        if problem:
            return {"decision": "DENY", "granted_actions": [], "reason_code": problem}, link.agent_id
        result = evaluate({
            "initiator": initiator,
            "agent": agent,
            "task_id": link.task_id,
            "grant": {
                "id": link.id, "initiator_id": link.initiator_id, "agent_id": link.agent_id,
                "task_id": link.task_id, "allowed_actions": list(link.actions),
                "expires_at": link.expires_at, "status": link.status,
            },
            "resource": resource,
            "requested_action": action,
        }, now)
        if result["decision"] != "ALLOW":
            return result, link.agent_id
    return result, None
