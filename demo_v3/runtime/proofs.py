"""Fixed historical receipt verification. No network code in this module."""
import hashlib
import json
import os
import stat
from datetime import datetime, timezone
from pathlib import Path

RECORDS = (
    {"phase": "blocked", "id": "e6ea7b26bcb60e9-blocked",
     "sha256": "2bcb909ff419fbe6ffb3a3ac3b20a7034aa36568a5ad71f5a175d2f620b74eac",
     "status": "BLOCKED", "receipt_file_sha256": "b8975f3d6dc341fc7d4c8c050d59fd5bcb24adda17dc3096ca7de7c76128b334"},
    {"phase": "ready", "id": "e6ea7b26bcb60e9-ready",
     "sha256": "fcee3d2df758b43c205378974cbeecc33da0e7ea02c096335e326b2b0a019dbf",
     "status": "READY FOR REVIEW", "receipt_file_sha256": "a3615ea9a7904527f8f197201b7b21898028149cfb413df9def9e592e6ca6691"},
)
HEAD = "6cfc93d2761f91bd63bcf1f578c4d1e4d33c8510"
SIMILAR_SHA = "7472009ed903fcf72780fbcf7f4e98ddeda83d34cd5668a68a2b395da70b5a79"

def read_regular(path, max_bytes):
    """No symlinks or non-regular files. Never follow a request-controlled path."""
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size > max_bytes:
            raise ValueError("Unsupported file")
        with os.fdopen(fd, "rb", closefd=False) as fp:
            result = fp.read(max_bytes + 1)
        if len(result) > max_bytes: raise ValueError("File too large")
        return result
    finally:
        os.close(fd)

def read_pinned(path, digest):
    raw = read_regular(path, 32_768)
    if hashlib.sha256(raw).hexdigest() != digest:
        raise RuntimeError("Historical receipt integrity failed")
    return json.loads(raw)

def historical(root):
    root = Path(root)
    records = []
    for expected in RECORDS:
        report = read_pinned(root / (expected["phase"]+".json"), expected["receipt_file_sha256"])
        if (report.get("evidence_id"), report.get("evidence_sha256"), report.get("status"),
            report.get("head"), report.get("mode")) != (
                expected["id"], expected["sha256"], expected["status"], HEAD, "connector"):
            raise RuntimeError("Historical receipt identity mismatch")
        records.append({
            "id": expected["id"], "sha256": expected["sha256"], "status": expected["status"],
            "head": HEAD, "captured_at": report["captured_at"],
            "receipt_file_sha256": expected["receipt_file_sha256"],
        })
    similar = read_pinned(root / "similar.json", SIMILAR_SHA)
    matches = similar.get("matches", [])
    if len(matches) != 2 or {x["id"] for x in matches} != {r["id"] for r in records}:
        raise RuntimeError("Historical retrieval receipt mismatch")
    return records, matches

def proof(root, refreshed_receipt):
    records, matches = historical(root)
    refreshed_at = None
    # This file can only be written by the local operator CLI, never by public HTTP.
    try:
        receipt = json.loads(read_regular(refreshed_receipt, 32_768))
    except (OSError, ValueError, TypeError):
        receipt = None
    expected_refresh = [{k: r[k] for k in ("id", "sha256", "status", "head")} for r in records]
    if isinstance(receipt, dict):
        try:
            stamp = datetime.fromisoformat(receipt["refreshed_at"])
            if (stamp.tzinfo is not None and stamp <= datetime.now(timezone.utc)
                and receipt.get("kind") == "operator-read-only-pinecone-refresh"
                and receipt.get("synthetic") is True and receipt.get("connector") == "Pinecone"
                and receipt.get("records") == expected_refresh and receipt.get("reads") == 2):
                refreshed_at = receipt["refreshed_at"]
        except (KeyError, ValueError, TypeError):
            pass
    return {
        "verified": True, "kind": "historical-connector-proof", "synthetic": True,
        "connector": "Pinecone", "records": records, "similarity_matches": matches,
        "refreshed_at": refreshed_at, "refresh_verified": refreshed_at is not None,
        "connector_calls_this_request": 0,
        "note": ("Historical connector reports and retrieval receipt matched their pinned file hashes and identities. "
                 "Public requests do not contact Pinecone. A refresh timestamp, if present, records a separate "
                 "operator-initiated read of those same historical IDs, not a new release or CI run."),
    }
