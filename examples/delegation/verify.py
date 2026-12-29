"""Run the acceptance criteria of the Delegation Manager and write docs/pa2/verification_results.md.

python examples/delegation/verify.py           run all criteria, write the report
python examples/delegation/verify.py AC-06     run one criterion and print its steps
"""
import json
import platform
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for folder in (ROOT / "src", HERE):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from aicapms.audit import AuditLogger
from aicapms.authorization import AuthorizationManager
from aicapms.delegation import DelegationManager
from aicapms.delegation.journal import DelegationJournal
from aicapms.evaluate import evaluate
from aicapms.identity import IdentityManager
from aicapms.permission_engine import PermissionEngine
from scenarios import SCENARIOS

REPORT = ROOT / "docs" / "pa2" / "verification_results.md"


def full_time(text):
    return text if "T" in text else f"2026-12-15T{text}Z"


class World:
    """A temporary copy of the example registries with the root grant of task_001."""

    def __init__(self, folder):
        self.folder = Path(folder)
        self.count = 0
        self.reset()

    def reset(self):
        self.count += 1
        self.data = self.folder / f"data{self.count}"
        shutil.copytree(HERE / "data", self.data)
        self.grants = AuthorizationManager(str(self.data))
        identity = IdentityManager(str(self.data))
        self.journal = DelegationJournal(str(self.data / "delegation_journal.jsonl"))
        self.manager = DelegationManager(str(self.data), identity, self.grants, self.journal)
        self.engine = PermissionEngine(identity, self.grants, AuditLogger(str(self.data / "audit.log")), evaluate)
        self.grants.create_grant("task_001", full_time("09:00:00"))

    def run(self, operation, given):
        now = full_time(given["at"]) if "at" in given else None
        if operation in ("delegate", "authorize"):
            return getattr(self.manager, operation)(given["request"], now)
        if operation == "compare":
            ours = self.manager.authorize(given["request"], now)
            theirs = self.engine.authorize(given["request"], now)
            return {**ours, "same": all(ours[key] == theirs[key] for key in theirs)}
        if operation == "revoke":
            return {"value": self.manager.revoke(given["id"], now)}
        if operation == "revoke_grant":
            return {"value": self.grants.revoke_grant(given["id"])}
        if operation == "create_grant":
            return self.grants.create_grant(given["task"], now)
        if operation == "journal":
            return {"events": [f"{r['event']} {r.get('status') or r.get('decision') or r['delegation_id']}"
                               for r in self.journal.read_all()]}
        if operation == "reset":
            self.reset()
        elif operation == "write":
            text = given["text"] if "text" in given else json.dumps(given["records"])
            (self.data / given["file"]).write_text(text, encoding="utf-8")
        elif operation == "edit":
            path = self.data / given["file"]
            records = json.loads(path.read_text(encoding="utf-8"))
            next(r for r in records if r["id"] == given["id"]).update(given["set"])
            path.write_text(json.dumps(records), encoding="utf-8")
        else:
            raise ValueError(f"unknown operation: {operation}")
        return {}


def pick(result, key, results):
    """The actual value for an expected key; "a.b" means result["a"]["b"]."""
    if key == "same_as_step":
        return next((i for i, earlier in enumerate(results) if earlier == result), None)
    for part in key.split("."):
        result = result.get(part) if isinstance(result, dict) else None
    return result


def run_scenario(steps, folder):
    """Return a list of (operation, input, expected, actual, passed)."""
    world, results, rows = World(folder), [], []
    for operation, given, expected in steps:
        try:
            result = world.run(operation, given)
        except Exception as error:   # an exception is a failed step, not a stopped report
            result = {"exception": f"{type(error).__name__}: {error}"}
        actual = {key: pick(result, key, results) for key in expected}
        if "exception" in result:
            actual["exception"] = result["exception"]
        rows.append((operation, given, expected, actual, actual == expected))
        results.append(result)
    return rows


def describe(operation, given):
    request = given.get("request")
    at = f" at {given['at']}" if "at" in given else ""
    if operation == "delegate" and isinstance(request, dict):
        known = ("delegator_id", "delegatee_id", "task_id", "actions", "ttl_minutes")
        extra = "".join(f", {k}={v}" for k, v in request.items() if k not in known)
        return (f"delegate {request.get('delegator_id')} → {request.get('delegatee_id', '(missing)')}, "
                f"actions {request.get('actions')}, ttl {request.get('ttl_minutes')!r}{extra}{at}")
    if operation in ("authorize", "compare"):
        return f"{operation} {request['agent_id']}, {request['resource_id']}:{request['requested_action']}, {request['task_id']}{at}"
    rest = {k: v for k, v in given.items() if k != "at"}
    return f"{operation} {json.dumps(rest) if rest else ''}{at}".strip()


def show(values):
    return ", ".join(f"{k}={json.dumps(v)}" for k, v in values.items()) or "(preparation step)"


def write_report(outcome):
    passed = sum(all(row[4] for row in rows) for _, _, rows in outcome)
    steps = [row for _, _, rows in outcome for row in rows]
    checks = [row for row in steps if row[2]]
    lines = [
        "# Verification results of the Delegation Manager", "",
        "This file is generated by `python examples/delegation/verify.py`. Do not edit it by hand.", "",
        f"- Python {platform.python_version()}, {platform.system()}",
        f"- Input data: `examples/delegation/data/` and `examples/delegation/scenarios.py`",
        f"- Criteria passed: **{passed} of {len(outcome)}** "
        f"({sum(row[4] for row in checks)} of {len(checks)} checked steps)", "",
        "| Criterion | Name | Status |", "|---|---|---|",
    ]
    lines += [f"| {c} | {name} | {'PASS' if all(r[4] for r in rows) else 'FAIL'} |" for c, name, rows in outcome]
    for criterion, name, rows in outcome:
        lines += ["", f"## {criterion}. {name}", "", "| # | Input | Expected | Actual | Status |", "|---|---|---|---|---|"]
        for number, (operation, given, expected, actual, ok) in enumerate(rows, 1):
            status = ("PASS" if ok else "FAIL") if expected or not ok else "done"
            lines.append(f"| {number} | {describe(operation, given)} | {show(expected)} | {show(actual)} | {status} |")
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")   # the arrow is not in every Windows code page
    wanted = [a.upper() for a in sys.argv[1:]]
    chosen = [s for s in SCENARIOS if not wanted or s[0] in wanted]
    if not chosen:
        sys.exit(f"Unknown criterion: {' '.join(wanted)}. Use AC-01 to AC-{len(SCENARIOS):02d}.")
    outcome = []
    for criterion, name, steps in chosen:
        with tempfile.TemporaryDirectory() as folder:
            rows = run_scenario(steps, folder)
        outcome.append((criterion, name, rows))
        print(f"{'PASS' if all(r[4] for r in rows) else 'FAIL'}  {criterion}  {name}")
        for operation, given, expected, actual, ok in rows:
            if wanted or not ok:
                print(f"      {describe(operation, given)}")
                if expected or not ok:
                    print(f"        expected: {show(expected)}\n        actual:   {show(actual)}")
    if not wanted:
        write_report(outcome)
        print(f"\nReport: {REPORT.relative_to(ROOT).as_posix()}")
    sys.exit(0 if all(r[4] for _, _, rows in outcome for r in rows) else 1)


if __name__ == "__main__":
    main()
