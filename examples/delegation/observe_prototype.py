"""Repeat the observations O-1 and O-2 on the prototype of Practical Assignment 1."""
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "src"))

from aicapms.audit import AuditLogger
from aicapms.authorization import AuthorizationManager
from aicapms.evaluate import evaluate
from aicapms.identity import IdentityManager
from aicapms.permission_engine import PermissionEngine

NOW = "2026-12-15T09:10:00Z"


def main():
    with tempfile.TemporaryDirectory() as folder:
        data = Path(folder) / "data"
        shutil.copytree(HERE / "data", data)
        grants = AuthorizationManager(str(data))
        engine = PermissionEngine(IdentityManager(str(data)), grants, AuditLogger(str(data / "audit.log")), evaluate)

        def ask(title, agent, task):
            result = engine.authorize({"initiator_id": "user_001", "agent_id": agent, "task_id": task,
                                       "resource_id": "service_desk", "requested_action": "ticket.read"}, NOW)
            print(f"{title}\n    -> {result['decision']} {result['reason_code']}")

        main_grant = grants.create_grant("task_001", NOW)
        ask("O-1  Helper agent_003 asks for the task of agent_001", "agent_003", "task_001")

        grants.create_grant("task_002", NOW)   # workaround: a separate task for the helper
        grants.revoke_grant(main_grant["id"])
        ask("O-2  Main agent_001 after the revocation of its grant", "agent_001", "task_001")
        ask("O-2  Helper agent_003 with a separate task after the same revocation", "agent_003", "task_002")


if __name__ == "__main__":
    main()
