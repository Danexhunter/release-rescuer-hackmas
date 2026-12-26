# Release Rescuer V3 server runtime

This directory adds genuine real-time server execution without modifying the verified original policy engine. 
Every public API run uses a new UTC evaluation timestamp, a fixed safe synthetic artifact, real local schema and integrity checks, and the unchanged Python gate. No public request can trigger a connector call, model call, file write, or deployment. Neither the default server nor its imported gate depends on any third-party packages.

## Run
Use the existing public demo files (including verified historical blocked/ready/similar JSON) at the chosen static root:

```sh
python3 runtime/server.py --root /home/sprite/release-rescuer-hackmas/live_demo --host 0.0.0.0 --port 8080
```

The original policy source hash is verified at startup and on every run. Historical receipts are matched to pinned file hashes and their original known IDs/digests. A single-threaded HTTP server serves an explicit static path allowlist and two exact GET API routes; it does not expose the runtime directory. It rejects request bodies, ambiguous paths, unwanted methods, unknown queries and symlinks. HTML and APIs always serve bytes with no-store/max-age=0, including conditional requests, while static social images use a bounded five-minute cache. The service does not log public request paths or IPs.

## API

- `GET /api/run?scenario=missing|wrong|stale|conflict|issue|pass` returns fresh policy output, next action, six-step trace, synthetic identifier, SHA-256 fixture verification, UTC timestamp, run ID and duration. The scenario parameters are exact enum values, and arbitrary input is not accepted.
- `GET /api/proof` verifies the two historical receipt files and original similarity retrieval report locally and clearly labels them historical. The optional refresh fields concern operator-initiated checks only.
- Public endpoints never perform live connector reads, external HTTP, real GitHub CI or deployment actions.

## Operator-only historical proof refresh

If the contest Sprite already has the authorized, scoped Pinecone connector and the operator elects to refresh the two existing records, use this command inside the Sprite:

```sh
python3 runtime/refresh_proof.py --root /home/sprite/release-rescuer-hackmas/live_demo --confirm-local-read
```

It accesses only two exact historical IDs through the existing internal gateway helper using GET, checks the pinned canonical payload hashes, checks release identifiers and timestamps, and replays the original decisions at their original capture timestamps. It writes only a safe local receipt outside the static directory. It does not upsert, create indexes, run queries, call a model or return raw provider metadata. No HTTP route invokes the command; no user-submitted fixture can cause this read.

## Tests

Run `python3 -m unittest -v test_runtime` inside this directory in the local source checkout or repository (where the original receipts remain available in the sibling root). Tests start an actual local HTTPServer and exercise all six scenarios; they verify fresh run IDs, expected failure remediation, no-store and conditional HTTP behavior, historical proof and tampering, bounded static files, request allowlists, symlink refusal, and zero-network handlers. The operator CLI is tested with a fake invalid reader only; production connector refresh is separate from these tests.

The original verified release evidence concerns a synthetic release. This runtime does not connect to a real GitHub repository and never deploys anything.
