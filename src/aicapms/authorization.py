"""Authorization Manager: creates and stores Access Grants (docs/spec.md, section 9.2)."""
import copy
import json
import os
from datetime import timedelta

from aicapms.timeutil import format_utc, parse_utc_timestamp

MAX_TTL_MINUTES = 60


class AuthorizationManager:
    def __init__(self, data_dir):
        self._data_dir = data_dir

    def _read(self, filename):
        with open(os.path.join(self._data_dir, filename), encoding="utf-8") as f:
            return json.load(f)

    def _save_grants(self, grants):
        with open(os.path.join(self._data_dir, "grants.json"), "w", encoding="utf-8") as f:
            json.dump(grants, f, indent=2)

    def create_grant(self, task_id, now, ttl_minutes=MAX_TTL_MINUTES):
        now_moment = parse_utc_timestamp(now)  # raises ValueError for a bad format
        if isinstance(ttl_minutes, bool) or not isinstance(ttl_minutes, int) or ttl_minutes <= 0:
            raise ValueError("ttl_minutes must be a positive integer")
        task = next((t for t in self._read("tasks.json") if t.get("id") == task_id), None)
        if task is None:
            raise ValueError(f"unknown task: {task_id}")

        ttl = min(ttl_minutes, MAX_TTL_MINUTES)
        grants = self._read("grants.json")
        grant = {
            "id": f"grant_{len(grants) + 1:03d}",
            "initiator_id": task["initiator_id"],
            "agent_id": task["agent_id"],
            "task_id": task["id"],
            "allowed_actions": list(task["allowed_actions"]),
            "created_at": now,
            "expires_at": format_utc(now_moment + timedelta(minutes=ttl)),
            "status": "ACTIVE",
        }
        grants.append(grant)
        self._save_grants(grants)
        return copy.deepcopy(grant)

    def get_grant_by_task(self, task_id):
        """Return the most recently created grant of the task, or None."""
        found = [g for g in self._read("grants.json") if g.get("task_id") == task_id]
        return copy.deepcopy(found[-1]) if found else None

    def revoke_grant(self, grant_id):
        grants = self._read("grants.json")
        for grant in grants:
            if grant.get("id") == grant_id:
                grant["status"] = "REVOKED"
                self._save_grants(grants)
                return True
        return False
