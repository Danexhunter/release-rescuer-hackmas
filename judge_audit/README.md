# Release Rescuer V3 — offline judge-readiness audit
**Scope:** exact published V3 gate + server source, synthetic snapshots, immutable historical connector receipts. No provider call, model call, private repository, release write, live deployment, or public Internet request. This is not production CI reliability, attack resistance, benchmark against competitors, or a fresh Pinecone verification.

## Reproduce
Place the audit folder beside the repository’s unchanged `demo_v3/runtime/` and `live_verified/` directories, or run in the local development workspace beside the unchanged `Hackmas_DemoV3/runtime/` and `Hackmas_PublicRepo/live_verified/` directories. Both layouts are supported:
```sh
python3 judge_audit/audit.py  # public repository layout
# or python3 Hackmas_V3_JudgeAudit/audit.py  # development layout
```
Python standard library only. Requires localhost port binding; uses an ephemeral port and temporary fixture directory, closes the subprocess and removes temp files. Exact engine file digest: `6ec15d9e6167c15672ac17b0eed33f810be231b8ae882e28e35bfbfbc574ce26`. The harness uses actual `rescuer.py` CLI subprocess for each hand-labelled snapshot and actual `server.py` entry point. `results.json` stores expected and observed outcomes, not just totals.

## Measured evidence
| Test | Exact V3 | Isolated hardening candidate |
|---|---:|---:|
| 35 documented policy scenarios | 35/35 | 35/35 |
| 17 additional strict future-ingestion boundary cases | 2/17 | 17/17 |
| Hand-labelled suite total | 37/52 | 52/52 |
| False READY among the strict schema/temporal cases | 11 | 0 |
| Seed-fixed 1,000 permutations, mixed revisions and unrelated check rows | 1,000/1,000 | 1,000/1,000 |

Strict ingestion cases are a **deliberately adversarial extension**, not failure estimates or the original API contract. Four additional cases were blocked rather than explicitly rejected by V3; that is not unsafe READY. The benchmark defines REJECTED as a validation exception/nonzero CLI exit; BLOCKED remains a normal gate decision. This distinction matters.

Measured local HTTP (published V3, 50 requests to each of six allowed scenarios):
- 300/300 correct decisions; 300 distinct evaluation IDs. Five failure scenarios all BLOCKED; valid fixture READY FOR REVIEW.
- 300/300 demonstrated zero connector/model/release-write counters and verified artifact integrity.
- Median HTTP round trip 0.564 ms; p95 1.054 ms. Engine median 0.046 ms; p95 0.147 ms. Sequential localhost measurements on one run, not remote Fly.io latency or traffic capacity.
- Historical evidence proof validates two fixed records; intentional local-copy tampering gives HTTP 503, restoring genuine bytes gives HTTP 200.
- Seven disallowed paths and queries returned the expected 400/404.
- Real V3 CLI and imported gate gave identical status/rejection classification on all 52 hand-labelled snapshots.

## Why it matters
The normal decision policy works correctly across missing/wrong-commit evidence, exact freshness boundaries, recent conflicting checks, queued/failed checks, open blocker issues and irrelevant prior revisions. The next meaningful risk is accepting incorrectly shaped evidence **if a future feature ingests externally supplied snapshots**. V3's public endpoint is not exposed to this because all evaluations use fixed server-owned fixtures.

Concrete examples:
- An empty object or string substituted for the issues array silently behaves as “no issues.”
- A malformed issue without state or labels can be ignored; required checks encoded as an object/string can accidentally satisfy the gate.
- A check observed more than 30 seconds after a snapshot claims it was captured can be treated as trustworthy if it is not too far beyond current evaluation time. This inconsistency is not caught by the original freshness-only check.

`hardened_candidate.py` is a separate, non-deployed ingestion wrapper that requires explicit arrays and typed fields, verifies issue shape, rejects invalid revision IDs and allows only 30 seconds of snapshot/check clock skew. It delegates accepted evidence to byte-identical V3 `analyze`. It does not change existing fingerprints, server routes, historical receipts or current deployment. Exact typing is intentionally a proposed integration contract and should be reviewed against each future connector's actual schema. Real connector compatibility is not tested here; the historical demonstration generates an observation shortly after capture, accommodated by the documented clock tolerance.

## Judge-ready wording
“V3 makes a fresh evidence-gated decision rather than trusting a screenshot. We tested the actual server 300 times across six release scenarios; all 300 returned the expected verdict, and tampering with a historical receipt failed closed. We also reproduced the original gate’s documented decision policy across 35 hand-labelled edge cases and ran 1,000 deterministic noise/permutation checks. The separate prototype hardens future external-input validation against malformed evidence; it is not part of this deployed V3.”

Avoid: “100% accurate in production,” “secure against all attacks,” “live GitHub integration,” “real-time Pinecone per visitor,” “remote 2.4ms p95,” or “proven superior to other entries.” 
