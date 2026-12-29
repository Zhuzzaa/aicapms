# Notes for the oral defence (7-10 minutes)

## Plan

1. **Problem (1 min).** `python examples/delegation/observe_prototype.py`. The main agent is stopped, its helper still gets `ALLOW`.
2. **Clarification (1 min).** "Must not exceed the permission of the delegator": read, create and delete are requested, delete is not allowed. Before: two possible results. After: only a rejection with `excess_actions` (AC-03).
3. **Two options (2 min).** A: copy the rights into a new grant. B: store a link and check the whole chain at every request. B was selected because of revocation (FR-8) and changes of the delegator (FR-7). Price: more components and up to three calls of `evaluate`.
4. **Data path (2 min).** Open `docs/pa2/architecture.svg` and follow steps 1 to 9 for AC-01. Show `manager.py` (`_authorize`), `chain_resolver.py` (`resolve`), `policy.py` (`decide`). Threat T-3: someone edits `delegations.json`; control: every link is checked; `python examples/delegation/verify.py AC-16`.
5. **Live run (2 min).** `python examples/delegation/verify.py AC-06`, then all criteria without an argument.
6. **Limitations (1 min).** No authentication of agents, unsigned records, no lock between processes.

## Short answers to the review questions

1. **How did the prototype results help?** O-1 showed that legitimate help cannot be expressed. O-2 showed that access survives a revocation. FR-1 and FR-8 follow from them.
2. **Requirement and acceptance criterion.** FR-8: a revocation takes effect at the next request. AC-06: delegate at 09:00, revoke the root grant, request at 09:10, expect `DENY / GRANT_REVOKED`. The requirement says what must hold; the criterion gives an input and a result that can be observed.
3. **Example that revealed an ambiguity.** The request for read, create and delete (C-1).
4. **When would option A be better?** If a resource must decide without access to the central store, for example with a signed token. Revocation would then be delayed until the token expires.
5. **Trust boundaries.** Between the agent and the module (requests), and between the module and the files (delegation records, grants).
6. **How to verify a control?** Perform the attack and compare the result. For T-3: add `ticket.delete` to the stored record, request it, get `DENY` (AC-16).
7. **Results and limitations.** 20 of 20 criteria, 108 tests, 21 of 21 deliberate errors noticed. Verification also revealed defect D-1: the journal had no chain for delegation requests.

## Questions that may be asked

- **Why check every link if a delegation was already checked at creation?** The state changes later: a grant is revoked, an agent is deactivated, a file is edited.
- **Why must every agent pass the trust check?** Otherwise an agent with trust level 1 could reach a resource with sensitivity 2 through a trusted agent (AC-11).
- **Why only two delegations?** The limit bounds the work per request and keeps the origin of rights easy to trace. It is one constant, `MAX_DELEGATIONS` in `model.py`.
- **What did AI do, and what did you do?** See `ai_prompts.md`. Be ready to explain any line of `policy.py` and `chain_resolver.py`.
