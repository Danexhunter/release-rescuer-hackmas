"""Optional operator-only command. Exactly two fixed GETs, no upserts or queries.

Run inside the authorized Sprite; the connector gateway authenticates using
its pre-scoped identity. Never exposed by server.py; no credentials accepted.
"""
import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from pinecone_memory import discover, Memory, sha256
from proofs import historical
from rescuer import analyze, timestamp

def refresh(root, memory):
    records, _ = historical(root)
    results = []
    for item in records:
        # Memory.get only GETs the fixed index/namespace and specified ID.
        snapshot = memory.get(item["id"])
        if (sha256(snapshot) != item["sha256"] or snapshot.get("head") != item["head"]
            or snapshot.get("captured_at") != item["captured_at"]):
            raise RuntimeError("Fixed connector record does not match historical identity")
        # Evaluate at the original captured timestamp (historical replay, not fresh CI).
        report = analyze(snapshot, timestamp(item["captured_at"]))
        if report["status"] != item["status"]:
            raise RuntimeError("Connector record did not reproduce captured decision")
        results.append({k: item[k] for k in ("id", "sha256", "status", "head")})
    return {"kind": "operator-read-only-pinecone-refresh", "synthetic": True,
            "connector": "Pinecone", "reads": 2, "records": results,
            "refreshed_at": datetime.now(timezone.utc).isoformat()}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path, help="Existing static demo directory")
    parser.add_argument("--confirm-local-read", action="store_true",
                        help="Explicitly perform two connector reads on these fixed historical IDs")
    args = parser.parse_args()
    if not args.confirm_local_read:
        parser.error("--confirm-local-read is required; no reads performed")
    try:
        record = refresh(args.root, Memory(discover()))
        dest = Path(__file__).resolve().parent / "refresh_receipt.json"
        # Do not put this operator-managed file inside the public static directory.
        if args.root.resolve() in dest.parents:
            raise RuntimeError("Refresh receipt must remain outside static directory")
        tmp = dest.with_suffix(".tmp")
        fd = os.open(tmp, os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW, 0o600)
        try:
            with os.fdopen(fd,"w") as fp: json.dump(record,fp,indent=2)
            os.replace(tmp,dest)
        finally:
            if tmp.exists(): tmp.unlink()
        print("Read-only connector refresh verified: 2 fixed records; no external writes.")
    except Exception:
        # Generic error: never print gateway internals or raw provider response.
        raise SystemExit("Connector refresh failed; historical proof unchanged.") from None

if __name__ == "__main__":
    main()
