"""Delegation Manager: the entry point of the module. Calls the components in the specified order."""
from aicapms.authorization import MAX_TTL_MINUTES
from aicapms.delegation import policy
from aicapms.delegation.chain_resolver import ChainResolver
from aicapms.delegation.model import MAX_DELEGATIONS, ChainError
from aicapms.delegation.request_validator import (
    DELEGATION_IDS, clean_access_request, clean_delegation_request)
from aicapms.delegation.store import DelegationStore
from aicapms.permission_engine import REQUEST_KEYS
from aicapms.timeutil import parse_utc_timestamp


def _rejected(reason_code, chain=(), excess=()):
    return {"status": "REJECTED", "reason_code": reason_code, "delegation": None,
            "excess_actions": list(excess), "chain": list(chain)}


def _denied(reason_code):
    """A denial before the chain is known."""
    return {"decision": "DENY", "granted_actions": [], "reason_code": reason_code,
            "chain": [], "failed_at": None}


class DelegationManager:
    def __init__(self, data_dir, identity, authorization, journal):
        self._identity = identity
        self._journal = journal
        self._store = DelegationStore(data_dir)
        self._resolver = ChainResolver(authorization, self._store)

    # ---------- operations ----------

    def delegate(self, request, now):
        """Create a delegation. The request comes from an agent and is not trusted."""
        result = self._delegate(clean_delegation_request(request, now), now)
        self._journal.write("DELEGATE", now, request, DELEGATION_IDS + ("actions",), result)
        return result

    def authorize(self, request, now):
        """Decide on a request of the root holder or of an agent with a delegation."""
        result = self._authorize(clean_access_request(request, now), now)
        self._journal.write("AUTHORIZE", now, request, REQUEST_KEYS, result)
        return result

    def revoke(self, delegation_id, now):
        """Revoke a delegation and, through the chain check, everything below it. For administrators only.

        Raises ValueError for a wrong time format and RegistryError if the store is damaged:
        the administrator must not believe that a revocation succeeded when it did not.
        """
        parse_utc_timestamp(now)
        record = self._store.revoke(delegation_id)
        if record is None:
            return False
        self._journal.write("REVOKE", now, record, DELEGATION_IDS, {"delegation_id": record["id"]})
        return True

    # ---------- rules in the order of the specification ----------

    def _delegate(self, request, now):
        if request is None:
            return _rejected("INVALID_REQUEST")
        delegator, delegatee, task = (request[key] for key in DELEGATION_IDS)

        for agent_id in (delegator, delegatee):
            agent = self._identity.get_agent(agent_id)
            if agent is None:
                return _rejected("UNKNOWN_AGENT")
            if not self._identity.is_agent_active(agent):
                return _rejected("AGENT_INACTIVE")
        try:
            links = self._resolver.resolve(task, delegator)
        except ChainError as error:
            return _rejected(error.code)
        chain = [link.agent_id for link in links]
        initiator = self._identity.get_user(links[0].initiator_id)
        if initiator is None:
            return _rejected("UNKNOWN_USER", chain)
        agents = self._agents(links)
        problem = policy.dead_link(links, agents, now)
        if problem:
            return _rejected(problem, chain)

        if delegatee in agents:
            return _rejected("CYCLE_DETECTED", chain)
        if len(links) > MAX_DELEGATIONS:   # links = root grant + delegations
            return _rejected("DEPTH_EXCEEDED", chain)
        if self._has_live_delegation(task, delegatee, now):
            return _rejected("ALREADY_DELEGATED", chain)
        excess = set(request["actions"]) - policy.effective_actions(initiator, links, agents)
        if excess:
            return _rejected("ACTIONS_EXCEED_PARENT", chain, sorted(excess))

        record = self._store.add({
            "task_id": task,
            "parent_id": links[-1].id,
            "delegator_id": delegator,
            "delegatee_id": delegatee,
            "actions": request["actions"],
            "created_at": now,
            "expires_at": policy.delegation_expiry(links, now, request["ttl_minutes"], MAX_TTL_MINUTES),
        })
        return {"status": "CREATED", "reason_code": "DELEGATED", "delegation": record,
                "excess_actions": [], "chain": chain}

    def _authorize(self, request, now):
        if request is None:
            return _denied("INVALID_REQUEST")
        initiator = self._identity.get_user(request["initiator_id"])
        if initiator is None:
            return _denied("UNKNOWN_USER")
        agent = self._identity.get_agent(request["agent_id"])
        if agent is None:
            return _denied("UNKNOWN_AGENT")
        if not self._identity.is_agent_active(agent):
            return _denied("AGENT_INACTIVE")
        resource = self._identity.get_resource(request["resource_id"])
        if resource is None:
            return _denied("UNKNOWN_RESOURCE")
        try:
            links = self._resolver.resolve(request["task_id"], request["agent_id"])
        except ChainError as error:
            return _denied(error.code)

        result, failed_at = policy.decide(
            initiator, links, self._agents(links), resource, request["requested_action"], now)
        return {**result, "chain": [link.agent_id for link in links], "failed_at": failed_at}

    # ---------- helpers ----------

    def _agents(self, links):
        return {link.agent_id: self._identity.get_agent(link.agent_id) for link in links}

    def _has_live_delegation(self, task_id, agent_id, now):
        try:
            links = self._resolver.resolve(task_id, agent_id)
        except ChainError:
            return False
        return policy.dead_link(links, self._agents(links), now) is None
