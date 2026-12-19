"""Permission Engine: builds the trusted context and returns a decision (docs/spec.md, section 9.4)."""
REQUEST_KEYS = ("initiator_id", "agent_id", "task_id", "resource_id", "requested_action")
GRANT_KEYS = ("id", "initiator_id", "agent_id", "task_id", "allowed_actions", "expires_at", "status")


def _deny(reason_code):
    return {"decision": "DENY", "granted_actions": [], "reason_code": reason_code}


def _request_is_valid(request):
    if not isinstance(request, dict):
        return False
    return all(isinstance(request.get(k), str) and request.get(k) for k in REQUEST_KEYS)


class PermissionEngine:
    def __init__(self, identity, authorization, audit, decision_function=None):
        self._identity = identity
        self._authorization = authorization
        self._audit = audit
        self._decision_function = decision_function

    def authorize(self, request, now):
        result = self._decide(request, now)
        self._audit.log_decision(request, result, now)
        return result

    def _decide(self, request, now):
        if not _request_is_valid(request):
            return _deny("INVALID_REQUEST")

        user = self._identity.get_user(request["initiator_id"])
        if user is None:
            return _deny("UNKNOWN_USER")
        agent = self._identity.get_agent(request["agent_id"])
        if agent is None:
            return _deny("UNKNOWN_AGENT")
        if not self._identity.is_agent_active(agent):
            return _deny("AGENT_INACTIVE")
        resource = self._identity.get_resource(request["resource_id"])
        if resource is None:
            return _deny("UNKNOWN_RESOURCE")

        grant = self._authorization.get_grant_by_task(request["task_id"])
        context = {
            "initiator": {"id": user.get("id"), "permissions": user.get("permissions")},
            "agent": {"id": agent.get("id"), "trust_level": agent.get("trust_level"),
                      "permissions": agent.get("permissions")},
            "task_id": request["task_id"],
            "grant": None if grant is None else {k: grant.get(k) for k in GRANT_KEYS},
            "resource": {"id": resource.get("id"), "sensitivity": resource.get("sensitivity")},
            "requested_action": request["requested_action"],
        }

        if self._decision_function is None:
            return self._baseline(request, agent)

        try:
            result = self._decision_function(context, now)
            if not (isinstance(result, dict)
                    and result.get("decision") in ("ALLOW", "DENY")
                    and isinstance(result.get("granted_actions"), list)
                    and isinstance(result.get("reason_code"), str)):
                return _deny("DECISION_ERROR")
            return {"decision": result["decision"],
                    "granted_actions": list(result["granted_actions"]),
                    "reason_code": result["reason_code"]}
        except Exception:
            return _deny("DECISION_ERROR")

    @staticmethod
    def _baseline(request, agent):
        key = f"{request['resource_id']}:{request['requested_action']}"
        if key in (agent.get("permissions") or []):
            return {"decision": "ALLOW", "granted_actions": [key], "reason_code": "AUTHORIZED"}
        return _deny("ACTION_NOT_ALLOWED")
