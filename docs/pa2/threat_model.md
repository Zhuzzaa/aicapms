# Threat Model of the Delegation Manager

The components and trust boundaries are shown in the [architecture diagram](architecture.md). Boundary 1: agent requests. Boundary 2: stored files.

**Assets:** the rights of the initiating user; the ability to stop an agent; a reliable journal.

**Assumed attacker:** an agent that is compromised or makes mistakes and can send any request; a person or program that can edit `delegations.json`.

| ID | Threat | Boundary | Affected component | Possible consequence | Security control | Verification |
|---|---|---|---|---|---|---|
| T-1 | An agent delegates actions that it cannot use itself | 1 | Manager, Policy | The helper performs an operation forbidden to the user | Delegated actions must be a subset of the effective actions of the delegator (FR-2) | AC-03 |
| T-2 | A request carries its own permissions, expiry time or parent, or has a wrong structure | 1 | Request Validator | Forged data replaces trusted data, or the module stops with an error | Only known fields are copied; types and values are checked before use (FR-10) | AC-14, AC-19 |
| T-3 | A stored delegation is edited: actions are added or the expiry time is moved | 2 | Delegation Store, Policy | The helper gets more rights or keeps them longer than the delegator | Every link is checked at every request, so the other links still limit the edited one (NFR-2) | AC-16, `test_middle_link_limits_the_last_one_even_if_the_last_was_extended` |
| T-4 | Records are damaged, or their links do not fit together | 2 | Delegation Store, Chain Resolver | A decision is made on wrong data | Every record and every link is checked; any problem gives `DENY` (FR-10) | AC-15, `test_forged_links_give_a_broken_chain` |
| T-5 | An agent continues to work after its delegator was stopped | none (state change) | Chain Resolver, Policy | Access after revocation, as in observation O-2 | The current state of all grants and agents of the chain is read at every request (FR-7, FR-8) | AC-06, AC-07, AC-12, AC-20 |
| T-6 | An agent with a low trust level reaches a sensitive resource through a more trusted agent | 1 | Policy | The trust level check is bypassed | Every agent of the chain must pass the trust check (FR-7) | AC-11 |
| T-7 | Long or circular chains | 1, 2 | Manager, Chain Resolver | The origin of the rights is hard to trace, or the module never finishes | At most 2 delegations; no agent appears twice; the limit is also applied to stored records (FR-4, FR-5) | AC-08, AC-09, AC-15 (last step) |
| T-8 | Text in a request forges or prevents a journal record | 1 | Journal | A false `ALLOW` in the journal, or an action without a trace | One JSON object per line with escaped line breaks and non-ASCII characters (FR-11) | AC-18, `test_line_breaks_in_a_request_cannot_forge_a_record`, `test_any_request_is_journaled_without_an_exception` |

## Remaining risks

| Risk | Why it remains | What would reduce it |
|---|---|---|
| An agent sends the identifier of another agent | The module does not authenticate agents (specification, section 7) | Authentication in the host application, for example a signed token |
| Someone adds a complete, consistent delegation to `delegations.json` | The records are not signed. The forged delegation is still limited by the rights and the expiry time of the delegator, but it is accepted | File permissions, a signature for each record |
| The journal file is edited or deleted | It is an ordinary file | Storage where records can only be added, or a hash chain |
| Two processes write at the same time | There is no lock between processes, so one of two changes can be lost | A database or a file lock |

**Candidate for Practical Assignment 5:** the control for T-3, because it can be demonstrated by editing one field in a file and repeating the request.
