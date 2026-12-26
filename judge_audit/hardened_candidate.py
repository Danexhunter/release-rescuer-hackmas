"""Separate candidate ingestion validation; does not replace the published V3."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
BASE = Path(__file__).resolve().parent.parent
V3 = next((p for p in (BASE / "demo_v3" / "runtime", BASE / "Hackmas_DemoV3" / "runtime")
           if (p / "rescuer.py").is_file()), None)
if V3 is None:
    raise RuntimeError("Place this audit beside demo_v3/runtime or Hackmas_DemoV3/runtime")
sys.path.insert(0, str(V3))
from rescuer import analyze as original_analyze, timestamp, SHA, REPO

def require(condition, description):
    if not condition:
        raise ValueError(description)

def analyze(snapshot, now=None):
    """Validate shape and temporal consistency before delegating unchanged policy."""
    now = now or datetime.now(timezone.utc)
    require(isinstance(snapshot, dict), "Snapshot object required")
    require(isinstance(snapshot.get("repo"), str) and REPO.fullmatch(snapshot["repo"]), "Invalid repository")
    require(isinstance(snapshot.get("head"), str) and SHA.fullmatch(snapshot["head"]), "Invalid commit")
    require(isinstance(snapshot.get("mode"), str) and snapshot["mode"] in {"fixture", "connector"}, "Invalid evidence type")
    require(isinstance(snapshot.get("captured_at"), str), "Timestamp required")
    captured = timestamp(snapshot["captured_at"])
    required = snapshot.get("required_checks")
    require(isinstance(required, list) and bool(required) and all(isinstance(x, str) and x.strip() for x in required)
            and len(set(required)) == len(required), "Explicit unique check list required")
    require(isinstance(snapshot.get("checks"), list), "Checks array required")
    require(isinstance(snapshot.get("issues"), list), "Issues array required")
    require(type(snapshot.get("complete")) is bool, "Completeness flag must be Boolean")
    for check in snapshot["checks"]:
        require(isinstance(check, dict), "Check object required")
        require(isinstance(check.get("name"), str) and check["name"].strip(), "Check name required")
        require(isinstance(check.get("head_sha"), str) and SHA.fullmatch(check["head_sha"]), "Check commit required")
        require(isinstance(check.get("status"), str) and check["status"].strip(), "Check status required")
        require("conclusion" in check and (check["conclusion"] is None or isinstance(check["conclusion"], str)), "Check conclusion required")
        require(isinstance(check.get("observed_at"), str), "Check timestamp required")
        observed = timestamp(check["observed_at"])
        require(observed <= captured + timedelta(seconds=30), "Check observation exceeds snapshot clock-skew tolerance")
    for issue in snapshot["issues"]:
        require(isinstance(issue, dict), "Issue object required")
        require(type(issue.get("number")) is int and issue["number"] >= 1, "Positive integer issue number required")
        require(issue.get("state") in ("open", "closed"), "Issue state required")
        labels = issue.get("labels")
        require(isinstance(labels, list) and all(isinstance(x, str) and x.strip() for x in labels), "Issue label array required")
    return original_analyze(snapshot, now)
