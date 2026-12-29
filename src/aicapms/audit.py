"""Audit Logger: one JSON object per line (docs/spec.md, section 9.3)."""
import json
import os


def _text_or_none(request, key):
    value = request.get(key) if isinstance(request, dict) else None
    return value if isinstance(value, str) and value else None


class AuditLogger:
    def __init__(self, log_path):
        self._log_path = log_path

    def log_decision(self, request, result, now):
        resource_id = _text_or_none(request, "resource_id")
        action = _text_or_none(request, "requested_action")
        permission = f"{resource_id}:{action}" if resource_id and action else None
        record = {
            "timestamp": now,
            "initiator_id": _text_or_none(request, "initiator_id"),
            "agent_id": _text_or_none(request, "agent_id"),
            "task_id": _text_or_none(request, "task_id"),
            "resource_id": resource_id,
            "requested_permission": permission,
            "decision": result.get("decision"),
            "granted_actions": result.get("granted_actions"),
            "reason_code": result.get("reason_code"),
        }
        with open(self._log_path, "a", encoding="utf-8") as f:
            # ASCII escapes: an unpaired surrogate in a request cannot be encoded as UTF-8.
            f.write(json.dumps(record) + "\n")

    def read_all(self):
        if not os.path.exists(self._log_path):
            return []
        with open(self._log_path, encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]
