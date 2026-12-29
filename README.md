# Release Rescuer 🎄

**Stop bad releases before they ship.** A developer can have green tests and still be about to release the wrong artifact. Release Rescuer is an evidence-first personal release-readiness agent built on Fly.io Sprites for Hack-mas 2026. It checks whether the evidence actually belongs to the intended release, whether it is fresh, complete and consistent, and whether blockers remain. It reports **BLOCKED** or **READY FOR REVIEW**, with an explanation and next action. It never deploys or merges code itself.

## Judge the project in 60 seconds

**[Open the live release-audit lab on Fly.io](https://release-rescuer-hackmas-cal4b.sprites.app/?v=3)**, no account required.

1. Select **Run a live release audit** and run the missing-manifest scenario. See the gate block a release even though its unit check passes.
2. Choose an evidence mismatch or contradictory-check scenario. See why a green check from an older commit is not a valid release decision.
3. Press **Try corrected fixture & recheck**. A second actual evaluation returns a fresh run ID and READY FOR REVIEW only when the required evidence is present and valid.
4. **Inspect verified evidence** to see the two previously written and retrieved Pinecone records; **Download audit JSON** to inspect the fresh decision and its provenance.

### Recorded evidence (if the live lab is unavailable)

The completed demo remains inspectable through its saved, public-safe receipts, without a running Sprite:

- [1. BLOCKED — missing release manifest](live_verified/blocked.json)
- [2. READY FOR REVIEW — manifest repaired](live_verified/ready.json)
- [3. Pinecone retrieval — both evidence records found](live_verified/similar.json)
- [4. Six actual server evaluations, with run IDs and timestamps](demo_v3/deployment_receipt.json)

These are historical results from synthetic release fixtures, not a live evaluation or a new connector call. The Fly.io lab above remains the primary submitted demo.

| What you can verify | Evidence |
| --- | --- |
| Six live server-executed scenarios: five deliberately blocked, one ready for review | [Signed-out deployment checks and unique run IDs](demo_v3/deployment_receipt.json) |
| Original gate and connector behavior | [20 original tests](test_rescuer.py) and [connector tests](test_memory.py) |
| Actual Pinecone connector round trip, blocked and corrected snapshots, two similarity matches | [Saved connector reports and receipts](live_verified/) |
| Live runtime, policy and HTTP-boundary tests | [V3 reproducibility instructions](demo_v3/README.md) |
| 300/300 correct local HTTP verdicts, 35/35 documented policy cases and 1,000/1,000 deterministic checks | [Reproducible judge audit and raw results](judge_audit/README.md) |

## Next-step operator workflow (isolated V4 candidate)

The new [operator gate](operator_gate/README.md) demonstrates a local, bounded evidence-intake workflow with explicit rejection reasons. In the measured three-step synthetic example, malformed issue data is **REJECTED**, the corrected feed reveals an actual synthetic blocker (**BLOCKED**), and the feed confirming closure returns **READY FOR REVIEW**. Nine subprocess test methods passed; [reproduce the actual comparison](operator_gate/demo_results.json) with `python3 operator_gate/demo_report.py`.

This separate candidate is not deployed and does not authenticate the source of operator-supplied evidence. The public V3 uses only controlled fixtures. No release is ever automatically deployed.

### Explain what changed between release decisions

[Release Review](release_review/README.md) compares two sanitized snapshots for the same commit and required-check policy. It separates cleared, introduced and unresolved blockers and flags missing or incomplete evidence without mistaking it for a fix. The synthetic walkthrough proves a repair, rejects a weakened policy, and blocks an incomplete update. All 16 subprocess test methods passed; reproduce with `python3 release_review/demo.py`. This candidate is operator-local, not deployed, and does not authenticate an evidence source or authorize deployment.

### How the pieces fit

```mermaid
flowchart LR
    A[Fixture and artifact] --> B[Hash and schema checks]
    B --> C[Release gate]
    C --> D[BLOCKED or READY FOR REVIEW]
    D --> E[Action and audit JSON]
    F[Historical Pinecone receipts] --> G[Hash-verified evidence vault]
```

The public lab executes the deterministic Python gate on the Sprite against controlled synthetic fixtures. It does not contact providers or make changes to real repositories, and it does not claim that a simulated release was deployed. Pinecone stores and retrieves evidence in the separate, verified connector experiment. This boundary lets judges reproduce the decision safely without access to private credentials or real deployments.

The original submitted demo link remains valid. See the [six live evaluations](demo_v3/deployment_receipt.json), [V3 runtime and tests](demo_v3/README.md), and [V2 archive](demo_v2/README.md).

## Demonstrated on a real Sprite

On December 26, 2026, all 20 unit tests passed in the Sprite. The demonstration ran local tests against a synthetic release payload, recorded two snapshots through a real, scoped Pinecone Sprites connector, fetched both back, verified their SHA-256 digests and same-commit identity, and transitioned from BLOCKED to READY FOR REVIEW when the missing manifest check passed. The similarity query retrieved two evidence records. The receipts and the deployed source hashes are in [`live_verified/`](live_verified/).

This is a synthetic, reproducible CI example, not a live GitHub integration or a claim that a real release was deployed. No external model calls, user data or credentials are included. Development and testing used Fly's no-card welcome credit and Pinecone Starter; the public demo executes fixed fixture evaluations and serves verified historical artifacts, rather than granting visitors access to the provider connector or arbitrary compute.

## Run locally

Requires Python 3 and its standard library only.

```sh
python -m unittest -v
python -m http.server 8080 --directory live_verified
```

Open http://localhost:8080 to inspect the saved evidence and the holiday-theme toggle.

## Reproduce the live connector experiment

Create an authorized Sprite with the Pinecone connector attached specifically to that Sprite. The connector gateway keeps provider secrets out of code. Copy the five Python files into one directory inside the Sprite. Run:

```sh
python -m unittest -v
python demo_live.py
```

The runner discovers the trusted internal `sprite-env` gateway, checks the index, verifies and records a synthetic payload, then reads back both snapshots. It fails closed if tokens are absent, the provider can't be reached, or evidence is missing or inconsistent. It generates a local `live_demo` directory. No direct provider fallback is used.

## Architecture

- `rescuer.py`: deterministic release gate and diagnostic HTML rendering.
- `pinecone_memory.py`: bounded gateway operations, evidence digests, 64-dimensional deterministic similarity vectors.
- `demo_live.py`: genuine test and manifest verification plus connector round-trip.
- `test_rescuer.py`, `test_memory.py`: 20 unit tests for policy, provenance, freshness and connector boundaries.
- `live_verified/`: public-safe evidence captured during the verified run.

Developed with AI assistance for Danexhunter's Hack-mas entry. No personal account data, API keys, private repositories, or hidden inputs are in this repository.
