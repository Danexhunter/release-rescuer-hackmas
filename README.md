# Release Rescuer 🎄

A small, evidence-first personal release-readiness agent built on Fly.io Sprites for Hack-mas 2026. It reports a release as **BLOCKED** when required evidence is missing, stale, contradictory, or attached to the wrong commit, and **READY FOR REVIEW** only after all required checks are verified. It never deploys or merges code itself.

## Try the live release-audit lab (V3)

**[Run the live audit](https://release-rescuer-hackmas-cal4b.sprites.app/?v=3)**. The Sprite now evaluates six synthetic scenarios with the actual original Python release gate on demand, provides a run ID, timestamp, decision trace and downloadable result, and lets you try a corrected fixture. No public request can invoke a connector or modify a real release. The fixed historical Pinecone evidence is independently protected by receipt hashes.

Reproduce the [V3 runtime and tests](demo_v3/README.md). See the [public deployment receipt](demo_v3/deployment_receipt.json) for the six signed-out, live API evaluations, actual run IDs, and pinned artifact hashes. The original verified source and historical receipts remain unchanged, as does the submitted demo URL.

## Try the interactive demo

**[Open Release Rescuer](https://release-rescuer-hackmas-cal4b.sprites.app/)**. Start the 20-second walkthrough to see the missing check, the recorded evidence verification, and the release-readiness decision. You can also select six offline policy scenarios and inspect the genuine saved Pinecone receipts.

The updated interface is reproducible from [`demo_v2/`](demo_v2/README.md); the original verified agent source and receipts are unchanged.

## Demonstrated on a real Sprite

On December 26, 2026, all 20 unit tests passed in the Sprite. The demonstration ran local tests against a synthetic release payload, recorded two snapshots through a real, scoped Pinecone Sprites connector, fetched both back, verified their SHA-256 digests and same-commit identity, and transitioned from BLOCKED to READY FOR REVIEW when the missing manifest check passed. The similarity query retrieved two evidence records. The receipts and the deployed source hashes are in [`live_verified/`](live_verified/).

This is a synthetic, reproducible CI example, not a live GitHub integration or a claim that a real release was deployed. No external model calls, user data or credentials are included. Development and testing used Fly's no-card welcome credit and Pinecone Starter; the public demo reads static verified artifacts, rather than giving visitors access to the connector or compute.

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
