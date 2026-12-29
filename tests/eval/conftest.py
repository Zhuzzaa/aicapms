import json
import shutil
from pathlib import Path

import pytest

from aicapms.audit import AuditLogger
from aicapms.authorization import AuthorizationManager
from aicapms.evaluate import evaluate
from aicapms.identity import IdentityManager
from aicapms.permission_engine import PermissionEngine

# The project's data/ directory. The fixture works on a temporary copy of it.
PROJECT_DATA = Path(__file__).resolve().parents[2] / "data"


@pytest.fixture
def integration_adapter(tmp_path):
    def run(task_id, resource_id, requested_action, initiator_permissions,
            agent_permissions, grant_permissions, grant_created_at,
            ttl_minutes, request_now):
        data_dir = tmp_path / "data"
        shutil.copytree(PROJECT_DATA, data_dir)
        log_path = tmp_path / "audit.log"

        def write(name, records):
            (data_dir / name).write_text(
                json.dumps(records, ensure_ascii=False), encoding="utf-8"
            )

        write("users.json", [{"id": "EMP-101", "permissions": initiator_permissions}])
        write("agents.json", [{"id": "AGENT-01", "status": "ACTIVE",
                               "trust_level": 3, "permissions": agent_permissions}])
        write("resources.json", [{"id": resource_id, "sensitivity": 2}])
        write("tasks.json", [{"id": task_id, "initiator_id": "EMP-101",
                              "agent_id": "AGENT-01", "allowed_actions": grant_permissions}])
        write("grants.json", [])

        authorization = AuthorizationManager(str(data_dir))
        grant = authorization.create_grant(
            task_id, grant_created_at, ttl_minutes=ttl_minutes
        )

        engine = PermissionEngine(
            IdentityManager(str(data_dir)), authorization,
            AuditLogger(str(log_path)), decision_function=evaluate
        )
        request = {
            "initiator_id": "EMP-101",
            "agent_id": "AGENT-01",
            "task_id": task_id,
            "resource_id": resource_id,
            "requested_action": requested_action,
        }
        result = engine.authorize(request, request_now)
        journal = AuditLogger(str(log_path)).read_all()[-1]
        return result, journal, grant["expires_at"]

    return run
