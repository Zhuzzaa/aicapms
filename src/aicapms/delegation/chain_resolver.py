"""Chain Resolver: follows the links from an agent to the current root grant of the task."""
from aicapms.delegation.model import MAX_DELEGATIONS, ChainError, Link, RegistryError
from aicapms.delegation.request_validator import is_text, is_timestamp


class ChainResolver:
    def __init__(self, authorization, store):
        self._authorization = authorization
        self._store = store

    def resolve(self, task_id, agent_id):
        """Return the links from the root grant to the agent, or raise ChainError."""
        try:
            records = self._store.load()
        except RegistryError:
            raise ChainError("REGISTRY_INVALID") from None
        root = self._root(task_id)
        if root.agent_id == agent_id:
            return [root]

        own = [r for r in records if r["task_id"] == task_id and r["delegatee_id"] == agent_id]
        if not own:
            raise ChainError("NO_DELEGATION")

        by_id = {r["id"]: r for r in records}
        path = [own[-1]]   # the latest one: an earlier one was not live when it was created (FR-6)
        while path[0]["parent_id"] != root.id:
            parent = by_id.get(path[0]["parent_id"])
            if (parent is None or parent["task_id"] != task_id
                    or parent["delegatee_id"] != path[0]["delegator_id"]
                    or len(path) == MAX_DELEGATIONS):   # also stops a cycle
                raise ChainError("BROKEN_CHAIN")
            path.insert(0, parent)
        if path[0]["delegator_id"] != root.agent_id:
            raise ChainError("BROKEN_CHAIN")

        return [root] + [
            Link(r["id"], root.initiator_id, r["delegatee_id"], task_id,
                 tuple(r["actions"]), r["expires_at"], r["status"])
            for r in path
        ]

    def _root(self, task_id):
        try:
            grant = self._authorization.get_grant_by_task(task_id)
        except (OSError, ValueError, RecursionError, AttributeError, TypeError):
            raise ChainError("REGISTRY_INVALID") from None
        if grant is None:
            raise ChainError("GRANT_NOT_FOUND")
        actions = grant.get("allowed_actions")
        if not (all(is_text(grant.get(k)) for k in ("id", "initiator_id", "agent_id"))
                and isinstance(actions, list) and all(isinstance(a, str) for a in actions)
                and is_timestamp(grant.get("expires_at"))
                and grant.get("status") in ("ACTIVE", "REVOKED")):
            raise ChainError("REGISTRY_INVALID")
        return Link(grant["id"], grant["initiator_id"], grant["agent_id"], task_id,
                    tuple(actions), grant["expires_at"], grant["status"])
