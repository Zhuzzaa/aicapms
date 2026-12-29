"""Input data and expected results of the acceptance criteria (docs/pa2/specification.md, section 6).

Each criterion is a list of steps: (operation, input, expected fields of the result).
A time such as "09:10:00" means 2026-12-15T09:10:00Z. Before every criterion the registries are
copied from data/ and the root grant for task_001 is created at 09:00 for 60 minutes.
"""
READ, CREATE, DELETE = ("service_desk:ticket.read", "service_desk:ticket.create", "service_desk:ticket.delete")
ARTICLE = "knowledge_base:article.read"


def delegate(source, target, actions=(READ,), ttl=30, at="09:00:00", **extra):
    return {"at": at, "request": {"delegator_id": source, "delegatee_id": target, "task_id": "task_001",
                                  "actions": list(actions), "ttl_minutes": ttl, **extra}}


def access(agent, permission=READ, at="09:10:00", task="task_001"):
    resource, action = permission.split(":")
    return {"at": at, "request": {"initiator_id": "user_001", "agent_id": agent, "task_id": task,
                                  "resource_id": resource, "requested_action": action}}


def allow(permission=READ, *chain):
    return {"decision": "ALLOW", "granted_actions": [permission], "reason_code": "AUTHORIZED",
            "chain": list(chain), "failed_at": None}


def deny(code, failed_at=None):
    return {"decision": "DENY", "granted_actions": [], "reason_code": code, "failed_at": failed_at}


def rejected(code, excess=()):
    return {"status": "REJECTED", "reason_code": code, "delegation": None, "excess_actions": list(excess)}


CREATED = {"status": "CREATED", "reason_code": "DELEGATED"}
STANDARD = ("delegate", delegate("agent_001", "agent_003"), CREATED)
GOOD = delegate("agent_001", "agent_003")["request"]


def malformed(**change):
    return {"at": "09:00:00", "request": {**GOOD, **change}}


def stored(**change):
    record = {"id": "dlg_001", "task_id": "task_001", "parent_id": "grant_001", "delegator_id": "agent_001",
              "delegatee_id": "agent_003", "actions": [READ], "created_at": "2026-12-15T09:00:00Z",
              "expires_at": "2026-12-15T09:30:00Z", "status": "ACTIVE"}
    record.update(change)
    return {k: v for k, v in record.items() if v is not None}


INVALID = rejected("INVALID_REQUEST")

SCENARIOS = [
    ("AC-01", "The helper uses a delegated action", [
        STANDARD,
        ("authorize", access("agent_003"), allow(READ, "agent_001", "agent_003")),
    ]),
    ("AC-02", "The helper requests an action that was not delegated", [
        STANDARD,
        ("authorize", access("agent_003", CREATE), deny("ACTION_NOT_ALLOWED", "agent_003")),
    ]),
    ("AC-03", "Actions beyond the rights of the delegator", [
        ("delegate", delegate("agent_001", "agent_003", [READ, CREATE, DELETE]),
         rejected("ACTIONS_EXCEED_PARENT", [DELETE])),
        ("authorize", access("agent_003"), deny("NO_DELEGATION")),
    ]),
    ("AC-04", "Requested time longer than the root grant", [
        ("delegate", delegate("agent_001", "agent_003", at="09:45:00"),
         {**CREATED, "delegation.expires_at": "2026-12-15T10:00:00Z"}),
        ("authorize", access("agent_003", at="09:59:59"), allow(READ, "agent_001", "agent_003")),
        ("authorize", access("agent_003", at="10:00:00"), deny("EXPIRED", "agent_001")),
    ]),
    ("AC-05", "Last second of a delegation", [
        STANDARD,
        ("authorize", access("agent_003", at="09:29:59"), allow(READ, "agent_001", "agent_003")),
        ("authorize", access("agent_003", at="09:30:00"), deny("EXPIRED", "agent_003")),
    ]),
    ("AC-06", "Revocation of the root grant", [
        STANDARD,
        ("revoke_grant", {"id": "grant_001"}, {"value": True}),
        ("authorize", access("agent_003"), deny("GRANT_REVOKED", "agent_001")),
    ]),
    ("AC-07", "Revocation of one branch", [
        STANDARD,
        ("delegate", delegate("agent_003", "agent_004"), CREATED),
        ("delegate", delegate("agent_001", "agent_005", [ARTICLE]), CREATED),
        ("revoke", {"id": "dlg_001", "at": "09:05:00"}, {"value": True}),
        ("authorize", access("agent_004"), deny("GRANT_REVOKED", "agent_003")),
        ("authorize", access("agent_005", ARTICLE), allow(ARTICLE, "agent_001", "agent_005")),
    ]),
    ("AC-08", "Maximum length of a chain", [
        STANDARD,
        ("delegate", delegate("agent_003", "agent_004"), CREATED),
        ("authorize", access("agent_004"), allow(READ, "agent_001", "agent_003", "agent_004")),
        ("delegate", delegate("agent_004", "agent_006"), rejected("DEPTH_EXCEEDED")),
    ]),
    ("AC-09", "Delegation back and to itself", [
        STANDARD,
        ("delegate", delegate("agent_003", "agent_001"), rejected("CYCLE_DETECTED")),
        ("delegate", delegate("agent_001", "agent_001"), rejected("CYCLE_DETECTED")),
    ]),
    ("AC-10", "Second delegation to the same agent", [
        STANDARD,
        ("delegate", delegate("agent_001", "agent_003", [CREATE], at="09:29:59"), rejected("ALREADY_DELEGATED")),
        ("delegate", delegate("agent_001", "agent_003", [CREATE], at="09:30:00"), CREATED),
        ("authorize", access("agent_003", CREATE, at="09:31:00"), allow(CREATE, "agent_001", "agent_003")),
        ("authorize", access("agent_003", READ, at="09:31:00"), deny("ACTION_NOT_ALLOWED", "agent_003")),
    ]),
    ("AC-11", "Low trust level in the middle of the chain", [
        ("delegate", delegate("agent_001", "agent_005"), CREATED),
        ("delegate", delegate("agent_005", "agent_004"), CREATED),
        ("authorize", access("agent_004"), deny("TRUST_TOO_LOW", "agent_005")),
    ]),
    ("AC-12", "Middle agent deactivated after the delegation", [
        STANDARD,
        ("delegate", delegate("agent_003", "agent_004"), CREATED),
        ("edit", {"file": "agents.json", "id": "agent_003", "set": {"status": "INACTIVE"}}, {}),
        ("authorize", access("agent_004"), deny("AGENT_INACTIVE", "agent_003")),
    ]),
    ("AC-13", "Root holder: same result as the Permission Engine", [
        ("compare", access("agent_001"), {"decision": "ALLOW", "reason_code": "AUTHORIZED", "same": True}),
        ("compare", access("agent_001", DELETE), {"reason_code": "ACTION_NOT_ALLOWED", "same": True}),
        ("compare", access("agent_001", "payroll_db:record.read"), {"reason_code": "TRUST_TOO_LOW", "same": True}),
        ("compare", access("agent_001", at="10:00:00"), {"reason_code": "EXPIRED", "same": True}),
        ("revoke_grant", {"id": "grant_001"}, {"value": True}),
        ("compare", access("agent_001"), {"reason_code": "GRANT_REVOKED", "same": True}),
        ("compare", access("agent_003", task="task_002"), {"reason_code": "GRANT_NOT_FOUND", "same": True}),
    ]),
    ("AC-14", "Malformed delegation requests", [
        ("delegate", {"at": "09:00:00", "request": {k: v for k, v in GOOD.items() if k != "delegatee_id"}}, INVALID),
        ("delegate", malformed(actions=[]), INVALID),
        ("delegate", malformed(actions=["ticket.read"]), INVALID),
        ("delegate", malformed(ttl_minutes=0), INVALID),
        ("delegate", malformed(ttl_minutes=True), INVALID),
        ("delegate", malformed(ttl_minutes="30"), INVALID),
        ("delegate", {"at": "2026-12-15T09:00:00+05:00", "request": GOOD}, INVALID),
        ("delegate", {"at": "09:00:00", "request": "delegate everything"}, INVALID),
        ("authorize", access("agent_003"), deny("NO_DELEGATION")),
    ]),
    ("AC-15", "Damaged delegations.json", [
        ("write", {"file": "delegations.json", "text": "[{"}, {}),
        ("authorize", access("agent_003"), deny("REGISTRY_INVALID")),
        ("write", {"file": "delegations.json", "records": [stored(expires_at=None)]}, {}),
        ("authorize", access("agent_003"), deny("REGISTRY_INVALID")),
        ("write", {"file": "delegations.json", "records": [stored(parent_id="dlg_999")]}, {}),
        ("authorize", access("agent_003"), deny("BROKEN_CHAIN")),
        ("write", {"file": "delegations.json", "records": [
            stored(parent_id="dlg_002", delegator_id="agent_004"),
            stored(id="dlg_002", parent_id="dlg_001", delegator_id="agent_003", delegatee_id="agent_004")]}, {}),
        ("authorize", access("agent_003"), deny("BROKEN_CHAIN")),
    ]),
    ("AC-16", "Rights extended directly in the file", [
        STANDARD,
        ("edit", {"file": "delegations.json", "id": "dlg_001",
                  "set": {"actions": [READ, DELETE], "expires_at": "2027-12-15T09:30:00Z"}}, {}),
        ("authorize", access("agent_003", DELETE), deny("ACTION_NOT_ALLOWED", "agent_001")),
        ("authorize", access("agent_003", at="10:00:00"), deny("EXPIRED", "agent_001")),
    ]),
    ("AC-17", "Different order of the same actions", [
        ("delegate", delegate("agent_001", "agent_003", [READ, CREATE]),
         {**CREATED, "delegation.actions": [CREATE, READ]}),
        ("reset", {}, {}),
        ("delegate", delegate("agent_001", "agent_003", [CREATE, READ, CREATE]),
         {**CREATED, "delegation.actions": [CREATE, READ], "same_as_step": 0}),
    ]),
    ("AC-18", "Journal", [
        STANDARD,
        ("delegate", delegate("agent_001", "agent_005", [DELETE]), rejected("ACTIONS_EXCEED_PARENT", [DELETE])),
        ("authorize", access("agent_003"), allow(READ, "agent_001", "agent_003")),
        ("authorize", access("agent_003", CREATE), deny("ACTION_NOT_ALLOWED", "agent_003")),
        ("revoke", {"id": "dlg_001", "at": "09:20:00"}, {"value": True}),
        ("journal", {}, {"events": ["DELEGATE CREATED", "DELEGATE REJECTED", "AUTHORIZE ALLOW",
                                    "AUTHORIZE DENY", "REVOKE dlg_001"]}),
    ]),
    ("AC-19", "Extra keys in the request", [
        ("delegate", delegate("agent_001", "agent_003", permissions=[DELETE],
                              expires_at="2027-12-15T09:00:00Z", parent_id="grant_999"),
         {**CREATED, "delegation.actions": [READ], "delegation.expires_at": "2026-12-15T09:30:00Z",
          "delegation.parent_id": "grant_001"}),
    ]),
    ("AC-20", "Root grant replaced by a new one", [
        STANDARD,
        ("create_grant", {"task": "task_001", "at": "09:05:00"}, {"id": "grant_002"}),
        ("authorize", access("agent_003"), deny("BROKEN_CHAIN")),
        ("delegate", delegate("agent_001", "agent_003", at="09:10:00"), {**CREATED, "delegation.parent_id": "grant_002"}),
        ("authorize", access("agent_003"), allow(READ, "agent_001", "agent_003")),
    ]),
]
