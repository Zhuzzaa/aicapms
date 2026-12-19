"""Demo for the oral defence.

python demo.py             baseline mode (only the agent's own permissions are checked)
python demo.py --evaluate  uses aicapms.evaluate.evaluate as the decision function
"""
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from aicapms.audit import AuditLogger
from aicapms.authorization import AuthorizationManager
from aicapms.identity import IdentityManager
from aicapms.permission_engine import PermissionEngine

NOW = "2026-12-15T09:00:00Z"
LATER = "2026-12-15T11:00:00Z"   # the grant (60 minutes) has expired by then

SCENARIOS = [
    ("Create a ticket (user, agent and task all allow it)",
     {"resource_id": "service_desk", "requested_action": "ticket.create"}, NOW),
    ("Delete a ticket (only the agent has this right)",
     {"resource_id": "service_desk", "requested_action": "ticket.delete"}, NOW),
    ("Read payroll data (agent has no such right)",
     {"resource_id": "payroll_db", "requested_action": "record.read"}, NOW),
    ("Create a ticket after the grant has expired",
     {"resource_id": "service_desk", "requested_action": "ticket.create"}, LATER),
]


def main():
    decision_function = None
    if "--evaluate" in sys.argv:
        from aicapms.evaluate import evaluate
        decision_function = evaluate

    work = Path(tempfile.mkdtemp())
    data_dir = work / "data"
    shutil.copytree(Path(__file__).parent / "data", data_dir)
    log_path = work / "audit.log"

    authorization = AuthorizationManager(str(data_dir))
    authorization.create_grant("task_001", NOW)   # 60-minute grant for task_001
    engine = PermissionEngine(IdentityManager(str(data_dir)), authorization,
                              AuditLogger(str(log_path)), decision_function=decision_function)

    mode = "evaluate" if decision_function else "baseline"
    print(f"Mode: {mode}\n")
    for title, request, now in SCENARIOS:
        full = {"initiator_id": "user_001", "agent_id": "agent_001", "task_id": "task_001", **request}
        result = engine.authorize(full, now)
        print(f"- {title}\n    -> {result['decision']:5} {result['reason_code']:20} {result['granted_actions']}")
    print(f"\nAudit records written: {len(AuditLogger(str(log_path)).read_all())}")


if __name__ == "__main__":
    main()
