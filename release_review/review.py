"""Compare two independently collected, sanitized release snapshots locally.

Output is a change report, never approval, source authentication or a release action.
"""
import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
OP = next((p for p in (HERE.parent / "operator_gate", HERE.parent / "Hackmas_V4_OperatorGate")
           if (p / "gate.py").is_file()), None)
if OP is None:
    raise RuntimeError("Install beside the V4 operator gate")
sys.path.insert(0, str(OP))
from gate import bounded_shape, unique_object, forbidden_constant, MAX_BYTES
from validation import analyze, timestamp, InvalidEvidence

VERSION = "release-review-candidate-1"
EXIT = {"READY FOR REVIEW": 0, "BLOCKED": 2, "REJECTED": 3}

def require(ok, reason):
    if not ok:
        raise InvalidEvidence(reason)

def parse(raw):
    require(len(raw) <= MAX_BYTES, "Snapshot exceeds input limit")
    try:
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object,
                          parse_constant=forbidden_constant)
    except (ValueError, UnicodeError, RecursionError):
        raise InvalidEvidence("Malformed snapshot")
    bounded_shape(data)
    require(isinstance(data, dict), "Snapshot must be an object")
    return data

def result(before_raw, after_raw, fixture_now=None):
    out = dict(version=VERSION, status="REJECTED", scope="local evidence comparison; source authenticity not verified",
               release_writes=0, connector_calls=0, approval_required=True,
               previous_sha256=hashlib.sha256(before_raw).hexdigest(),
               current_sha256=hashlib.sha256(after_raw).hexdigest())
    try:
        before, after = parse(before_raw), parse(after_raw)
        now = datetime.now(timezone.utc)
        if fixture_now:
            require(before.get("mode") == after.get("mode") == "fixture",
                    "Clock override is only for synthetic fixtures")
            now = timestamp(fixture_now)
        # Historic decision is evaluated as of the earlier observation, never as permission to ship now.
        earlier, later = timestamp(before["captured_at"]), timestamp(after["captured_at"])
        require(earlier < later, "Current capture must be strictly newer")
        require(earlier <= now + timedelta(seconds=30), "Previous capture is future-dated")
        p, c = analyze(before, earlier), analyze(after, now)
        require(before["repo"] == after["repo"] and before["head"] == after["head"],
                "Repository or commit changed; run a new baseline")
        require(before["mode"] == after["mode"], "Evidence mode changed")
        require(set(before["required_checks"]) == set(after["required_checks"]),
                "Required-check policy changed; run a new baseline")
        old = {r["reason"]: r["action"] for r in p["blockers"]}
        new = {r["reason"]: r["action"] for r in c["blockers"]}
        # Incomplete, stale or future-dated evidence cannot establish a genuine cleared blocker.
        reliable = (before["complete"] is True and after["complete"] is True
                    and timedelta(seconds=-30) <= now - later <= timedelta(minutes=15))
        old_checks = {r["check"]: r["status"] for r in p["evidence"]}
        new_checks = {r["check"]: r["status"] for r in c["evidence"]}
        cleared = sorted(old.keys() - new.keys()) if reliable else []
        out.update(status=c["status"], before_status=p["status"], after_status=c["status"],
                   previous_scope="historical decision evaluated at earlier capture",
                   current_scope="current decision evaluated at review time",
                   previous_capture=earlier.isoformat(), current_capture=later.isoformat(),
                   comparison_reliable=reliable, source="operator-supplied; independently authenticate before approval",
                   cleared=cleared, no_longer_observed_unconfirmed=[] if reliable else sorted(old.keys()-new.keys()),
                   introduced=sorted(new.keys()-old.keys()), remaining=sorted(new.keys() & old.keys()),
                   check_changes=[dict(check=k,before=old_checks[k],after=new_checks[k])
                                  for k in sorted(old_checks) if old_checks[k]!=new_checks[k]],
                   current_blockers=[dict(reason=k,action=new[k]) for k in sorted(new)],
                   next_action=c["next_action"])
        require(len(json.dumps(out, ensure_ascii=True)) <= 131072, "Report exceeds output limit")
        return out
    except InvalidEvidence as e:
        reason = str(e)
    except (AttributeError, KeyError, TypeError, ValueError, OverflowError, RecursionError):
        reason = "Invalid snapshot structure or timestamp"
    return {k:out[k] for k in ("version","scope","release_writes","connector_calls","approval_required",
                               "previous_sha256","current_sha256")} | dict(status="REJECTED",reason=reason)

def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("previous", type=Path)
    cli.add_argument("current", type=Path)
    cli.add_argument("--fixture-now")
    a = cli.parse_args()
    try:
        with a.previous.open("rb") as p, a.current.open("rb") as c:
            report = result(p.read(MAX_BYTES + 1), c.read(MAX_BYTES + 1), a.fixture_now)
    except OSError:
        report = dict(version=VERSION,status="REJECTED",reason="Unable to read snapshots",
                      approval_required=True,release_writes=0,connector_calls=0)
    print(json.dumps(report,ensure_ascii=True,sort_keys=True))
    return EXIT[report["status"]]

if __name__ == "__main__":
    sys.exit(main())
