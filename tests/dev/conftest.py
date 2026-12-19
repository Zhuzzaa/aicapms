"""Fixtures: temporary registry files. Each registry file is a JSON list of records."""
import json

import pytest

USERS = [
    {"id": "user_001", "permissions": ["service_desk:ticket.read", "service_desk:ticket.create"]},
    {"id": "user_002", "permissions": ["service_desk:ticket.read"]},
]

AGENTS = [
    {"id": "agent_001", "status": "ACTIVE", "trust_level": 2,
     "permissions": ["service_desk:ticket.read", "service_desk:ticket.create", "service_desk:ticket.delete"]},
    {"id": "agent_002", "status": "INACTIVE", "trust_level": 1,
     "permissions": ["service_desk:ticket.read"]},
]

TASKS = [
    {"id": "task_001", "initiator_id": "user_001", "agent_id": "agent_001",
     "allowed_actions": ["service_desk:ticket.read", "service_desk:ticket.create"]},
]

RESOURCES = [
    {"id": "service_desk", "sensitivity": 2},
    {"id": "payroll_db", "sensitivity": 3},
]


@pytest.fixture
def data_dir(tmp_path):
    files = {
        "users.json": USERS,
        "agents.json": AGENTS,
        "tasks.json": TASKS,
        "resources.json": RESOURCES,
        "grants.json": [],
    }
    for name, content in files.items():
        (tmp_path / name).write_text(json.dumps(content), encoding="utf-8")
    return str(tmp_path)


@pytest.fixture
def log_path(tmp_path):
    return str(tmp_path / "audit.log")
