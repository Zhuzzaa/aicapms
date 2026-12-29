"""Check that the tests notice deliberate errors in the rules of the Delegation Manager.

python examples/delegation/mutation_check.py

Every error is introduced into a temporary copy of the project; the project itself is not changed.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TIMEOUT = 12   # seconds; the tests take about 1 second, an endless loop also counts as noticed

# (file, original text, text with an error)
MUTATIONS = [
    ('policy.py',
     'if moment >= parse',
     'if moment > parse'),
    ('policy.py',
     'if result["decision"] != "ALLOW":',
     'if False:'),
    ('policy.py',
     '    for link in links:\n        agent = agents',
     '    for link in links[-1:]:\n        agent = agents'),
    ('policy.py',
     'timedelta(minutes=min(ttl_minutes, max_ttl_minutes))',
     'timedelta(minutes=min(ttl_minutes, 10**6))'),
    ('policy.py',
     'start + min(requested, remaining)',
     'start + requested'),
    ('policy.py',
     'allowed &= _permissions(agents.get(link.agent_id)) & set(link.actions)',
     'allowed &= set(link.actions)'),
    ('policy.py',
     'if link.status == "REVOKED":',
     'if False:'),
    ('manager.py',
     'if delegatee in agents:',
     'if delegatee == delegator:'),
    ('manager.py',
     'if len(links) > MAX_DELEGATIONS:',
     'if len(links) > 9:'),
    ('manager.py',
     'if self._has_live_delegation(task, delegatee, now):',
     'if False:'),
    ('manager.py',
     '        if excess:',
     '        if False:'),
    ('chain_resolver.py',
     'own[-1]',
     'own[0]'),
    ('chain_resolver.py',
     'or len(path) == MAX_DELEGATIONS',
     'or False'),
    ('chain_resolver.py',
     'or parent["delegatee_id"] != path[0]["delegator_id"]',
     'or False'),
    ('chain_resolver.py',
     'parent["task_id"] != task_id',
     'False'),
    ('chain_resolver.py',
     'if path[0]["delegator_id"] != root.agent_id:',
     'if False:'),
    ('store.py',
     'if not _record_is_valid(record):',
     'if False:'),
    ('store.py',
     'os.replace(temporary, self._path)',
     'open(self._path,"w").write(open(temporary).read())'),
    ('request_validator.py',
     'isinstance(ttl, bool) or ',
     ''),
    ('request_validator.py',
     'sorted(set(actions))',
     'list(actions)'),
    ('journal.py',
     'record.update(result)',
     'pass'),
]


def tests_pass(mutation):
    with tempfile.TemporaryDirectory() as folder:
        copy = Path(folder) / "project"
        copy.mkdir()
        for name in ("src", "tests", "examples", "data"):
            shutil.copytree(ROOT / name, copy / name, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy(ROOT / "pytest.ini", copy)
        if mutation:
            file, original, changed = mutation
            path = copy / "src" / "aicapms" / "delegation" / file
            text = path.read_text(encoding="utf-8")
            if text.count(original) != 1:
                raise ValueError(f"{file}: the text to change must occur once: {original}")
            path.write_text(text.replace(original, changed), encoding="utf-8")
        command = [sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "tests/delegation"]
        try:
            return subprocess.run(command, cwd=copy, capture_output=True, timeout=TIMEOUT).returncode == 0
        except subprocess.TimeoutExpired:
            return False


def main():
    if not tests_pass(None):
        sys.exit("The tests fail or time out without any change. Fix this first.")
    workers = max(1, min(6, (os.cpu_count() or 2) // 2))
    with ThreadPoolExecutor(workers) as pool:
        survived = list(pool.map(tests_pass, MUTATIONS))
    for (file, original, _), alive in zip(MUTATIONS, survived):
        print(f"{'MISSED ' if alive else 'noticed'}  {file:22} {' '.join(original.split())[:70]}")
    print(f"\nNoticed: {len(survived) - sum(survived)} of {len(survived)}")
    sys.exit(1 if any(survived) else 0)


if __name__ == "__main__":
    main()
