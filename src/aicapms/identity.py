"""Identity Manager: provides records from the registries (docs/spec.md, section 9.1)."""
import copy
import json
import os


class IdentityManager:
    def __init__(self, data_dir):
        self._data_dir = data_dir

    def _load(self, filename):
        path = os.path.join(self._data_dir, filename)
        with open(path, encoding="utf-8") as f:
            return json.load(f)

    def _find(self, filename, record_id):
        if not isinstance(record_id, str):
            return None
        for record in self._load(filename):
            if record.get("id") == record_id:
                return copy.deepcopy(record)
        return None

    def get_user(self, user_id):
        return self._find("users.json", user_id)

    def get_agent(self, agent_id):
        return self._find("agents.json", agent_id)

    def get_resource(self, resource_id):
        return self._find("resources.json", resource_id)

    def is_agent_active(self, agent):
        return isinstance(agent, dict) and agent.get("status") == "ACTIVE"
