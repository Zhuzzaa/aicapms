# ADR-001: Where the limits of a delegation are enforced

- **Status:** accepted
- **Date:** 2026-12-29
- **Module:** Delegation Manager ([specification](specification.md))

## Problem

A delegated right must never exceed the rights of the delegator (FR-2, FR-3) and must disappear at the next request after a revocation above it (FR-8). The module can guarantee this either when the delegation is created or when it is used. This choice determines what is stored and which components are needed.

## Option A: self-contained grant

The limits are calculated once, at creation. The result is stored as an ordinary Access Grant for the delegatee, without a link to its origin.

| Component | Responsibility |
|---|---|
| Delegation Issuer | Checks the request, calculates the allowed actions and time, writes a new grant |
| Permission Engine (existing) | Reads one grant and calls `evaluate` once |
| Revocation Service | Finds and updates all grants derived from a revoked one |

Data flow: request → Issuer → `grants.json` → Permission Engine → decision.

## Option B: linked chain, checked at every request

A delegation stores only its own limits and the identifier of its parent. At every request the module follows the links to the root grant and checks each of them.

| Component | Responsibility |
|---|---|
| Request Validator | Checks external data |
| Delegation Store | Reads, validates and writes delegation records |
| Chain Resolver | Follows the links from the requesting agent to the current root grant |
| Delegation Policy | Pure rules: effective actions, expiry time, decision over all links through `evaluate` |
| Delegation Journal | Records every result with its chain |
| Delegation Manager | Calls the other components in the specified order |

Data flow: request → Validator → Resolver (reads the Store and the root grant) → Policy → Journal → decision.

## Comparison

| Criterion | Source | Option A | Option B |
|---|---|---|---|
| Revocation takes effect at the next request | FR-8 | Every derived grant must be found and rewritten. If this stops halfway, some helpers keep access | One record changes; every chain through it fails at the next check |
| Later changes of a delegator (deactivated, lower trust, fewer permissions) | FR-7 | Not seen: the delegatee's grant does not mention the delegator | Seen: each agent of the chain is checked with its current record |
| Direct change of a stored record | NFR-2 | An added action is limited only by the initiator and the delegatee, not by the delegator | The change is limited by all other links of the chain |
| Explanation of a denial | FR-7, FR-11 | Only the last grant is known | The failed link and the whole chain are known |
| Changes in existing code | NFR-4 | `get_grant_by_task` returns the latest grant of a task, so a second grant for the same task would replace the root grant. The function would have to change | None: delegations are stored in a separate file |
| Work per request | none | One grant, one `evaluate` call | Up to 3 links, one `evaluate` call for each |
| Implementation effort | none | Fewer components | Two more components and a record format with links |

## Decision

**Option B.** FR-7 and FR-8 require current information about every agent and grant above the requester. Option A copies this information at creation and would need a separate mechanism to keep the copies up to date. Option B always reads the current state, so there is nothing to synchronise.

## Consequences

- **Benefit:** revocation of one record stops the whole branch below it, and a change in the stored delegation cannot raise rights above the other links.
- **Accepted limitation:** the decision needs access to the store for the whole chain and takes longer as the chain grows. The limit of 2 delegations (FR-4) bounds this cost.
- A damaged `delegations.json` blocks all delegated requests and also requests of root holders, because the module does not decide on data it cannot trust. The Permission Engine of Practical Assignment 1 does not depend on this file.

## When Option A would be better

If the resource had to decide without access to the central store (for example, an offline service that receives a signed token), a self-contained grant would be preferable. The price would be delayed revocation: a copied right stays valid until it expires.
