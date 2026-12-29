"""Delegation Journal: one JSON object per line for every result (FR-11)."""
import json
import os


def _plain(value):
    """Keep simple values of a request; replace anything else, so that a record can always be written."""
    if isinstance(value, str):
        return value
    if isinstance(value, list) and all(isinstance(item, str) for item in value):
        return value
    return None


class DelegationJournal:
    def __init__(self, path):
        self._path = path

    def write(self, event, now, request, fields, result):
        source = request if isinstance(request, dict) else {}
        record = {"event": event, "timestamp": _plain(now)}
        record.update({field: _plain(source.get(field)) for field in fields})
        record.update(result)
        with open(self._path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")

    def read_all(self):
        if not os.path.exists(self._path):
            return []
        with open(self._path, encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]
