# Release Rescuer V4 candidate — operator evidence intake
An offline, local-only extension of the actual V3 release policy. It is not deployed and does not expose an arbitrary-input public route. It never authenticates to a connector or approves a release. Intended for an operator who already has independently authenticated, sanitized JSON evidence.

## The demonstration: reject → repair → review
Run `python3 operator_gate/demo_report.py` in the public repository layout (or `python3 Hackmas_V4_OperatorGate/demo_report.py` locally). This runs both actual CLI entry points with fixed synthetic timestamps and emits exact observed outputs, including input digests, evidence, decision reasons and exit codes.

| Synthetic step | Existing V3 original CLI | V4 candidate local CLI |
|---|---|---|
| Wrong issue-feed schema: object rather than array | READY FOR REVIEW | REJECTED (exit 3) |
| Corrected issue array reveals open release blocker #7 | BLOCKED | BLOCKED (exit 2) |
| Corrected feed confirms blocker closed | READY FOR REVIEW | READY FOR REVIEW (exit 0) |

A malformed feed shouldn’t be interpreted as a clean release. V4 adds an explicit schema and clock-consistency gate, then delegates to the byte-identical, SHA-256-pinned original decision engine. The original public V3 uses server-owned fixtures only; this is a future **local intake** improvement, not a publicly exposed V3 exploit.

## Operator usage
Place this directory beside the unchanged `demo_v3/runtime` in the public repository. The development layout `Hackmas_DemoV3/runtime` is also supported. Python 3, standard library only. No credentials and no network required.

```bash
python3 operator_gate/gate.py < sanitized_snapshot.json
# Synthetic replay only (refuses clock override for connector-labelled input)
python3 operator_gate/gate.py --fixture-now 2026-12-26T19:00:00Z < synthetic_fixture.json
python3 operator_gate/test_gate.py
```

Exit 0: READY FOR REVIEW; never deploy automatically. Exit 2: BLOCKED; review reasons and next action. Exit 3: REJECTED; repair input and independently verify the evidence. Reports are single-line JSON. Input is capped at 64 KiB, 12 structural levels, 4,000 nodes, 512 characters per string, 64 required checks, 256 checks and 128 issues. Duplicate keys and nonfinite numbers are rejected. Snapshot arrays and typed fields are explicitly validated, with at most 30 seconds capture/check clock skew. No raw input or source URLs are printed, but the local decision report includes check names/reasons provided in the evidence; treat the report as potentially private and do not publish operator input. A SHA-256 digest identifies exact input bytes; it is **not** a signature or source authentication.

## Reproducible results
`test_output.txt` records nine passing subprocess test methods covering missing proofs, malformed and oversized JSON, duplicate fields, future-clock evidence, corrected blockers, schema errors, and safe exit/reason behavior. `demo_results.json` contains measured outcomes from the exact three-stage synthetic workflow. Clock replay is refused for connector-labelled inputs. No production CI, real connector payload compatibility, network performance, or comparison to competitors was tested. The public API remains unchanged.
