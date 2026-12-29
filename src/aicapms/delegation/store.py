"""Delegation Store: reads, validates and writes delegations.json."""
import json
import os
import re

from aicapms.delegation.model import RegistryError
from aicapms.delegation.request_validator import is_permission, is_text, is_timestamp

TEXT_FIELDS = ("id", "task_id", "parent_id", "delegator_id", "delegatee_id")
_ID = re.compile(r"dlg_([0-9]{1,9})")


def _record_is_valid(record):
    return (
        isinstance(record, dict)
        and all(is_text(record.get(field)) for field in TEXT_FIELDS)
        and isinstance(record.get("actions"), list)
        and bool(record["actions"])
        and all(map(is_permission, record["actions"]))
        and is_timestamp(record.get("created_at"))
        and is_timestamp(record.get("expires_at"))
        and record.get("status") in ("ACTIVE", "REVOKED")
    )


class DelegationStore:
    def __init__(self, data_dir):
        self._path = os.path.join(data_dir, "delegations.json")

    def load(self):
        """Return all records in the order of creation. Raise RegistryError if any of them is damaged."""
        if not os.path.exists(self._path):
            return []
        try:
            with open(self._path, encoding="utf-8") as f:
                records = json.load(f)
        except (OSError, ValueError, RecursionError) as error:
            raise RegistryError(f"delegations.json cannot be read: {error}") from error
        if not isinstance(records, list):
            raise RegistryError("delegations.json must contain a list")
        for position, record in enumerate(records):
            if not _record_is_valid(record):
                raise RegistryError(f"delegations.json: record {position} is damaged")
        if len({record["id"] for record in records}) != len(records):
            raise RegistryError("delegations.json: repeated id")
        return records

    def add(self, fields):
        """Store a new active delegation and return its record."""
        records = self.load()
        numbers = [int(m.group(1)) for m in (_ID.fullmatch(r["id"]) for r in records) if m]
        record = {"id": f"dlg_{max(numbers, default=0) + 1:03d}", **fields, "status": "ACTIVE"}
        self._save(records + [record])
        return record

    def revoke(self, delegation_id):
        """Mark a delegation as revoked. Return its record, or None if it does not exist."""
        records = self.load()
        for record in records:
            if record["id"] == delegation_id:
                record["status"] = "REVOKED"
                self._save(records)
                return record
        return None

    def _save(self, records):
        # A complete new file replaces the old one, so a failed write cannot damage it (NFR-5).
        temporary = self._path + ".tmp"
        with open(temporary, "w", encoding="utf-8") as f:
            json.dump(records, f, indent=2)
        os.replace(temporary, self._path)
