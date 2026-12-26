"""A fresh deterministic fixture run, evaluated by the original verified gate.

No I/O other than the engine-source integrity check; no GitHub, Pinecone,
model, or deployment operations are performed by a public visitor's run.
"""
import hashlib
import json
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from rescuer import analyze

ENGINE_SHA256 = "6ec15d9e6167c15672ac17b0eed33f810be231b8ae882e28e35bfbfbc574ce26"
SCENARIOS = ("missing", "wrong", "stale", "conflict", "issue", "pass")
CURRENT = b'{"app":"release-rescuer-demo","release_note":"Synthetic release artifact. No external changes.","version":"v3-current"}'
PREVIOUS = b'{"app":"release-rescuer-demo","release_note":"Synthetic release artifact. No external changes.","version":"v3-previous"}'
CURRENT_SHA256 = "a5565efbddf4cddcdad9ad9e9ef707353d6f05d5b8de014490a12e9928b5b89b"
PREVIOUS_SHA256 = "56c8dcc0cf7ec86b0ca2942d8ca635689f4af5bb6326c4c653008235e41304bf"

def sha256(raw):
    return hashlib.sha256(raw).hexdigest()

def verify_engine():
    if sha256((Path(__file__).resolve().parent / "rescuer.py").read_bytes()) != ENGINE_SHA256:
        raise RuntimeError("Original decision-engine integrity check failed")

def evaluate(scenario):
    if scenario not in SCENARIOS:
        raise ValueError("Unknown scenario")
    started = time.perf_counter()
    now = datetime.now(timezone.utc)
    stamp = now.isoformat()
    expected = CURRENT_SHA256
    actual = sha256(CURRENT)
    prev_digest = sha256(PREVIOUS)
    verified = actual == expected and prev_digest == PREVIOUS_SHA256
    if not verified:
        raise RuntimeError("Synthetic artifact fixture integrity check failed")
    # A real local unit check of the fixture's structure and distinct revisions.
    decoded = json.loads(CURRENT)
    prior = json.loads(PREVIOUS)
    unit_pass = (
        decoded == {
            "app": "release-rescuer-demo",
            "release_note": "Synthetic release artifact. No external changes.",
            "version": "v3-current",
        }
        and prior["app"] == decoded["app"] and prior["version"] != decoded["version"]
    )
    head = hashlib.sha1(CURRENT).hexdigest()
    prev_head = hashlib.sha1(PREVIOUS).hexdigest()
    def check(name, revision, conclusion):
        return {"name": name, "head_sha": revision, "status": "completed",
                "conclusion": conclusion, "observed_at": stamp}
    checks = [check("unit-tests", head, "success" if unit_pass else "failure")]
    if scenario != "missing":
        revision = prev_head if scenario == "wrong" else head
        manifest_ok = prev_digest == PREVIOUS_SHA256 if scenario == "wrong" else actual == expected
        checks.append(check("release-manifest", revision, "success" if manifest_ok else "failure"))
    if scenario == "conflict":
        # Deliberate conflicting fixture evidence, not a claim of an actual test failure.
        checks.append(check("release-manifest", head, "failure"))
    snapshot = {
        "repo": "example/release-demo", "head": head, "mode": "fixture",
        "captured_at": (now - timedelta(hours=1)).isoformat() if scenario == "stale" else stamp,
        "complete": True, "required_checks": ["unit-tests", "release-manifest"],
        "checks": checks, "issues": (
            [{"number": 7, "state": "open", "labels": ["release-blocker"]}]
            if scenario == "issue" else []
        ),
    }
    # Every visitor request executes the unchanged original analyzer.
    report = analyze(snapshot, now)
    trace = [
        {"step": 1, "kind": "pass", "title": "Load the exact synthetic release",
         "detail": f"Validated a server-owned artifact against its pinned SHA-256 ({actual[:12]}…)."},
        {"step": 2, "kind": "pass" if unit_pass else "fail", "title": "Run a local fixture unit check",
         "detail": "Checked the artifact schema and verified that the two synthetic revisions are distinct."},
    ]
    manifest_detail = {
        "missing": "The synthetic scenario omits the required manifest result. A passing unit check cannot substitute for it.",
        "wrong": "The older revision has a valid manifest, but its release identifier differs from the current artifact.",
        "conflict": "The fixture contains simultaneous contradictory manifest results. The gate cannot establish a trustworthy pass.",
    }.get(scenario, "The current artifact SHA-256 matches the pinned manifest for this revision.")
    trace.append({
        "step": 3, "kind": "fail" if scenario in ("missing", "wrong", "conflict") else "pass",
        "title": "Match the release manifest", "detail": manifest_detail,
    })
    trace.append({
        "step": 4, "kind": "fail" if scenario == "stale" else "pass",
        "title": "Check evidence freshness",
        "detail": "The fixture is one hour old, beyond the gate’s 15-minute limit."
                  if scenario == "stale" else "The fixture’s captured timestamp is current for this evaluation.",
    })
    trace.append({
        "step": 5, "kind": "fail" if scenario == "issue" else "pass",
        "title": "Check unresolved release blockers",
        "detail": "Synthetic issue #7 remains open with the release-blocker label."
                  if scenario == "issue" else "The selected fixture has no open release-blocking issue.",
    })
    trace.append({
        "step": 6, "kind": "pass" if report["status"] == "READY FOR REVIEW" else "fail",
        "title": "Return the gate decision",
        "detail": report["next_action"] + ". No release is deployed automatically.",
    })
    return {
        "scenario": scenario, "synthetic": True, "mode": "live-server-fixture",
        "status": report["status"], "next_action": report["next_action"],
        "blockers": [{"reason": x["reason"], "action": x["action"]} for x in report["blockers"]],
        "evidence": [{"check": x["check"], "status": x["status"]} for x in report["evidence"]],
        "evaluated_at": stamp, "captured_at": report["captured_at"],
        "run_id": uuid.uuid4().hex[:20], "head": report["head"], "trace": trace,
        "integrity": {"expected_sha256": expected, "actual_sha256": actual, "verified": verified},
        "engine_sha256": ENGINE_SHA256, "duration_ms": round((time.perf_counter()-started)*1000, 3),
        "connector_calls": 0, "model_calls": 0, "release_writes": 0,
        "note": "Fresh, server-executed synthetic fixture evaluation; not a live repository or connector read.",
    }
