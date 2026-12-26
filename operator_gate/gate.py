"""Operator-local evidence intake; stdin only, no external I/O or release action."""
import argparse, hashlib, json, sys, math
from datetime import datetime, timezone
from validation import analyze, InvalidEvidence, timestamp

MAX_BYTES = 65536
MAX_DEPTH = 12
MAX_ITEMS = 4000
MAX_STRING = 512
MAX_CHECKS = 256
MAX_REQUIRED = 64
MAX_ISSUES = 128
VERSION = "v4-operator-candidate"
EXIT = {"READY FOR REVIEW":0, "BLOCKED":2, "REJECTED":3}

def reject(msg):
    raise InvalidEvidence(msg)

def unique_object(pairs):
    obj = {}
    for k,v in pairs:
        if k in obj: reject("Duplicate JSON member")
        obj[k]=v
    return obj

def forbidden_constant(_):
    reject("Nonfinite JSON number")

def bounded_shape(value):
    pending=[(value,0)]
    count=0
    while pending:
        node, depth=pending.pop()
        count+=1
        if count>MAX_ITEMS or depth>MAX_DEPTH: reject("JSON structure exceeds limit")
        if isinstance(node,str) and (len(node)>MAX_STRING or any(ord(c)<32 or 0xD800<=ord(c)<=0xDFFF for c in node)):
            reject("Invalid or oversized string")
        if isinstance(node,float) and not math.isfinite(node): reject("Nonfinite JSON number")
        if isinstance(node,dict):
            pending.extend((k,depth+1) for k in node)
            pending.extend((v,depth+1) for v in node.values())
        if isinstance(node,list): pending.extend((v,depth+1) for v in node)
    if isinstance(value,dict):
        for k,cap in (("checks",MAX_CHECKS),("issues",MAX_ISSUES),("required_checks",MAX_REQUIRED)):
            if isinstance(value.get(k),list) and len(value[k])>cap: reject("Evidence array exceeds limit")

def intake(raw, replay_at=None):
    now=datetime.now(timezone.utc)
    response=dict(version=VERSION, source="operator-supplied JSON; authenticity not verified",
                  mode="local-only", input_sha256=None, evaluated_at=now.isoformat(),
                  connector_calls=0, model_calls=0, release_writes=0)
    try:
        if len(raw)>MAX_BYTES:reject("Input exceeds 64 KiB")
        response["input_sha256"]=hashlib.sha256(raw).hexdigest()
        try:
            snapshot=json.loads(raw.decode("utf-8"),object_pairs_hook=unique_object,parse_constant=forbidden_constant)
        except (UnicodeError,json.JSONDecodeError,RecursionError,ValueError) as exc:
            if isinstance(exc,InvalidEvidence):raise
            reject("Malformed UTF-8 JSON")
        bounded_shape(snapshot)
        if replay_at is not None:
            if not isinstance(snapshot,dict) or snapshot.get("mode")!="fixture":reject("Clock override permitted only for synthetic fixtures")
            try: now=timestamp(replay_at)
            except (ValueError,OverflowError):reject("Invalid replay timestamp")
            response["evaluated_at"]=now.isoformat()
        report=analyze(snapshot,now)
        response.update(status=report["status"], validation="accepted", supplied_evidence_mode=report["mode"],
                        next_action=report["next_action"], blockers=[{k:r[k] for k in ("reason","action")} for r in report["blockers"]],
                        evidence=[{k:r[k] for k in ("check","status")} for r in report["evidence"]],
                        evidence_authenticity="not verified; independently authenticate source before approval")
    except InvalidEvidence as exc:
        response.update(status="REJECTED",validation="rejected",reason=str(exc),
                        next_action="Repair and independently verify the evidence, then resubmit locally", blockers=[],evidence=[])
    except (KeyError,TypeError,AttributeError,ValueError,OverflowError,RecursionError):
        response.update(status="REJECTED",validation="rejected",reason="Invalid evidence structure or timestamp",
                        next_action="Repair and independently verify the evidence, then resubmit locally",blockers=[],evidence=[])
    # Local operator can inspect check names, but no raw payload, URL or source details are echoed.
    packed=json.dumps(response,ensure_ascii=True,separators=(",",":"))
    if len(packed)>131072:
        response.update(status="REJECTED",validation="rejected",reason="Report exceeds output limit",
                        next_action="Reduce evidence to required scope and resubmit", blockers=[],evidence=[])
        response.pop("supplied_evidence_mode",None)
        response.pop("evidence_authenticity",None)
    return response

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--fixture-now",help="Deterministic UTC clock for synthetic fixtures only")
    a=p.parse_args()
    raw=sys.stdin.buffer.read(MAX_BYTES+1)
    result=intake(raw,a.fixture_now)
    print(json.dumps(result,ensure_ascii=True,separators=(",",":")))
    return EXIT[result["status"]]

if __name__=="__main__":sys.exit(main())
