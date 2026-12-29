# Acceptance Criteria

Status: final for Practical Assignment 1. The criteria of Practical Assignment 2 are in [pa2/specification.md](pa2/specification.md).

Each criterion must be verifiable independently, in about a minute. "Covered by" names the development tests that check it. Evaluation tests (`tests/eval/`, kept private until the experiment was finished) check the same criteria with different inputs.

## Initial prototype (Week 1)

| ID | Criterion | How to check it in a minute | Covered by |
|---|---|---|---|
| AC-01 | The Identity Manager returns the record of an existing user, agent or resource and `None` for an unknown identifier. It returns a copy, so a caller cannot change the registry by editing the result. | Call `get_user("user_001")` and `get_user("nobody")`; edit the returned dictionary and read the record again. | `test_identity_dev.py` |
| AC-02 | A request from an unknown user, an unknown agent, an inactive agent or for an unknown resource is denied with the codes `UNKNOWN_USER`, `UNKNOWN_AGENT`, `AGENT_INACTIVE`, `UNKNOWN_RESOURCE`. | Run `authorize` four times with one wrong identifier each time and compare the reason code. | `test_engine_audit_dev.py` |
| AC-03 | The Authorization Manager creates a grant from a task: it copies the initiator, the agent and the allowed actions, sets the status `ACTIVE` and stores the grant. | Create a grant for `task_001`, compare its fields with the task, create a new manager instance and find the same grant. | `test_authorization_dev.py` |
| AC-04 | The expiry time of a grant is `now + ttl` and never later than `now + 60 minutes`; an unknown task or a wrong time format is rejected. | Create grants with a 30, 60 and 120 minute TTL; create a grant for `task_999`. | `test_authorization_dev.py` |
| AC-05 | Every call of `authorize`, allowed or denied, including a malformed request, adds exactly one record to the audit log with the specified fields. | Count the log lines before and after three calls; read one record and compare its fields. | `test_engine_audit_dev.py` |
| AC-06 | In baseline mode the Permission Engine allows an action only if it is in the agent's own permissions, otherwise it denies with `ACTION_NOT_ALLOWED`. | Request `ticket.create` and then `ticket.purge` for `agent_001`. | `test_engine_audit_dev.py` |

## Experimental functionality (Week 2)

| ID | Criterion | How to check it in a minute | Covered by |
|---|---|---|---|
| AC-07 | `evaluate` returns `ALLOW` with `reason_code = AUTHORIZED` and `granted_actions = [the requested permission]` only if the permission is in all three sets: initiator, agent, grant. | Use a valid context; then remove the permission from one set at a time and watch the result change to `DENY / ACTION_NOT_ALLOWED`. | `test_evaluate_dev.py` |
| AC-08 | `evaluate` denies if the agent's trust level is lower than the sensitivity of the resource, and allows if they are equal. | Set trust 2 and sensitivity 3; then trust 3 and sensitivity 3. | `test_evaluate_dev.py` |
| AC-09 | A grant is valid only while `now < expires_at`; at `now == expires_at` the result is `EXPIRED`. | Call `evaluate` at 09:59:59 and at 10:00:00 with `expires_at` 10:00:00. | `test_evaluate_dev.py` |
| AC-10 | `evaluate` denies a missing grant (`GRANT_NOT_FOUND`), a grant of another participant or task (`GRANT_MISMATCH`) and a revoked grant (`GRANT_REVOKED`). | Change the grant in a valid context: `None`, another `agent_id`, status `REVOKED`. | `test_evaluate_dev.py` |
| AC-11 | When several checks fail, the reason code of the first failed check in the specified order is returned. | Use an expired grant together with a low trust level and expect `EXPIRED`. | `test_evaluate_dev.py` |
| AC-12 | Invalid input (missing keys, wrong types, values out of range, wrong time format) never raises an exception; the result is `DENY / INVALID_REQUEST` with an empty `granted_actions`. | Delete a key, set trust level 4, use a time with `+05:00`. | `test_evaluate_dev.py` |
| AC-13 | `evaluate` does not change the context it receives, and every `DENY` has an empty `granted_actions`. | Compare a deep copy of the context before and after the call. | `test_evaluate_dev.py` |
| AC-14 | The Permission Engine builds the context from the registries and the grant, passes it to the decision function together with `now`, returns the result and logs it. A failing decision function gives `DENY / DECISION_ERROR`. | Pass a fake decision function, capture its arguments and compare them with the registries; pass one that raises an exception. | `test_engine_audit_dev.py` |
