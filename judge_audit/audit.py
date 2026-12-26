"""Reproducible offline synthetic audit; no network except localhost HTTP."""
import argparse, copy, hashlib, http.client, json, os, random, shutil, statistics
import subprocess, sys, tempfile, time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from hardened_candidate import analyze as candidate, V3
from rescuer import analyze as baseline

HERE = Path(__file__).resolve().parent
PUBLIC = next((p for p in (HERE.parent, HERE.parent / "Hackmas_PublicRepo") if (p / "live_verified").is_dir()), None)
if PUBLIC is None: raise RuntimeError("Historical live_verified directory required")
NOW = datetime(2026,12,26,19,0,tzinfo=timezone.utc)
S = "a"*40
OTHER = "b"*40
READY, BLOCKED, REJECTED = "READY FOR REVIEW", "BLOCKED", "REJECTED"

def at(sec):
    return (NOW+timedelta(seconds=sec)).isoformat()
def check(name="unit-tests", sha=S, result="success", status="completed", observed=-70):
    return dict(name=name,head_sha=sha,conclusion=result,status=status,observed_at=at(observed))
def fixture():
    return dict(repo="example/release-demo",head=S,mode="fixture",captured_at=at(-60),complete=True,
                required_checks=["unit-tests","release-manifest"],checks=[check(),check("release-manifest")],issues=[])
def with_fields(**fields):
    x=fixture();x.update(fields);return x
def altered(index, **kw):
    x=fixture();x["checks"][index].update(kw);return x
def appended(*items):
    return with_fields(checks=fixture()["checks"]+list(items))
def labelled():
    # Hand-labelled before running; clock windows inclusive and 30s snapshot skew explicit.
    return [
      ("valid_release",READY,fixture()),
      ("missing_required",BLOCKED,with_fields(checks=[check()])),
      ("no_checks",BLOCKED,with_fields(checks=[])),
      ("wrong_head",BLOCKED,altered(1,head_sha=OTHER)),
      ("incomplete",BLOCKED,with_fields(complete=False)),
      ("stale_exact_15_min",READY,with_fields(captured_at=at(-900),checks=[check(observed=-901),check("release-manifest",observed=-901)])),
      ("stale_15_min_plus_1",BLOCKED,with_fields(captured_at=at(-901),checks=[check(observed=-902),check("release-manifest",observed=-902)])),
      ("future_exact_30",READY,with_fields(captured_at=at(30))),
      ("future_31",BLOCKED,with_fields(captured_at=at(31))),
      ("future_check_31",BLOCKED,with_fields(captured_at=at(25),checks=[check(observed=31),check("release-manifest",observed=31)])),
      ("future_check_30",READY,with_fields(captured_at=at(25),checks=[check(observed=30),check("release-manifest",observed=30)])),
      ("failed",BLOCKED,altered(1,conclusion="failure")),
      ("cancelled",BLOCKED,altered(1,conclusion="cancelled")),
      ("neutral",BLOCKED,altered(1,conclusion="neutral")),
      ("skipped",BLOCKED,altered(1,conclusion="skipped")),
      ("timeout",BLOCKED,altered(1,conclusion="timed_out")),
      ("queued_optimistic_conclusion",BLOCKED,altered(1,status="queued")),
      ("running_no_conclusion",BLOCKED,altered(1,status="in_progress",conclusion=None)),
      ("duplicate_exact",READY,appended(check())),
      ("duplicate_conflict",BLOCKED,appended(check(result="failure"))),
      ("duplicate_status_conflict",BLOCKED,appended(check(status="queued"))),
      ("newer_failure",BLOCKED,appended(check(result="failure",observed=-69))),
      ("older_failure",READY,appended(check(result="failure",observed=-71))),
      ("wrong_sha_failure_irrelevant",READY,appended(check(sha=OTHER,result="failure",observed=-69))),
      ("nonrequired_failure_irrelevant",READY,appended(check("optional",result="failure",observed=-69))),
      ("open_blocker",BLOCKED,with_fields(issues=[dict(number=1,state="open",labels=["release-blocker"])])),
      ("closed_blocker",READY,with_fields(issues=[dict(number=1,state="closed", labels=["release-blocker"])])),
      ("open_nonblocker",READY,with_fields(issues=[dict(number=1,state="open",labels=["bug"])])),
      ("errors_accumulate",BLOCKED,with_fields(complete=False,checks=[],issues=[dict(number=1,state="open",labels=["release-blocker"])])),
      ("bad_repo",REJECTED,with_fields(repo="../repo/extra")),
      ("bad_sha",REJECTED,with_fields(head="not-a-commit")),
      ("unknown_mode",REJECTED,with_fields(mode="live")),
      ("empty_required",REJECTED,with_fields(required_checks=[])),
      ("duplicate_required",REJECTED,with_fields(required_checks=["unit-tests","unit-tests"])),
      ("naive_capture",REJECTED,with_fields(captured_at="2026-12-26T18:59:00")),
      # Additional schema/time integrity requirements for any future untrusted ingestion.
      ("issues_empty_object",REJECTED,with_fields(issues={})),
      ("issues_empty_string",REJECTED,with_fields(issues="")),
      ("issues_null",REJECTED,with_fields(issues=None)),
      ("issue_missing_state",REJECTED,with_fields(issues=[dict(number=1,labels=["release-blocker"])])),
      ("issue_missing_labels",REJECTED,with_fields(issues=[dict(number=1,state="open")])),
      ("issue_labels_object",REJECTED,with_fields(issues=[dict(number=1,state="open",labels={})])),
      ("issue_labels_string",REJECTED,with_fields(issues=[dict(number=1,state="open",labels="bug")])),
      ("issue_number_boolean",REJECTED,with_fields(issues=[dict(number=True,state="open",labels=["release-blocker"])])),
      ("issue_state_unknown",REJECTED,with_fields(issues=[dict(number=1,state="pending",labels=["release-blocker"])])),
      ("required_checks_string",REJECTED,with_fields(required_checks="A",checks=[check("A")])),
      ("required_checks_object",REJECTED,with_fields(required_checks={"unit-tests":1,"release-manifest":2})),
      ("checks_object",REJECTED,with_fields(checks={})),
      ("checks_bad_unrelated_row",REJECTED,appended({"name":"other"})),
      ("checks_bad_head",REJECTED,altered(1,head_sha="bad")),
      ("complete_integer",REJECTED,with_fields(complete=1)),
      ("observation_skew_exact_30",READY,altered(1,observed_at=at(-30))),
      ("observation_skew_31",REJECTED,altered(1,observed_at=at(-29))),
    ]
def result(fn,x):
    try:return fn(x,NOW)["status"]
    except (ValueError,KeyError,TypeError,AttributeError):return REJECTED
def run_cli(x,temp):
    p=temp/"fixture.json"
    p.write_text(json.dumps(x))
    cp=subprocess.run([sys.executable,str(V3/"rescuer.py"),str(p),"--fixture-now",NOW.isoformat()],
                      capture_output=True,timeout=4)
    return json.loads(cp.stdout)["status"] if cp.returncode==0 else REJECTED

def metamorphic():
    # Expected outcomes follow policy for a single check; unrelated noise and
    # permutations must not affect the label. Not representative production data.
    r=random.Random(260126)
    counts={"baseline_pass":0,"candidate_pass":0,"total":0}
    for i in range(1000):
        kind=i%4
        expected=READY if kind in (0,1) else BLOCKED
        x=fixture()
        if kind==1:x["checks"].append(check(result="failure",observed=-71))
        if kind==2:x["checks"].append(check(result="failure",observed=-69))
        if kind==3:x["checks"].append(check(result="failure"))
        for j in range(r.randint(0,12)):
            x["checks"].append(check(name=r.choice(["unit-tests","release-manifest","optional"]),sha=OTHER,
                                result=r.choice(["failure","success",None]),observed=r.randint(-120,-61)))
        r.shuffle(x["checks"]);r.shuffle(x["required_checks"])
        counts["total"]+=1
        counts["baseline_pass"]+=result(baseline,x)==expected
        counts["candidate_pass"]+=result(candidate,x)==expected
    return counts

def request(port,path):
    t=time.perf_counter()
    conn=http.client.HTTPConnection("127.0.0.1",port,timeout=5)
    try:
        conn.request("GET",path)
        resp=conn.getresponse()
        data=resp.read()
        elapsed=(time.perf_counter()-t)*1000
        return resp.status,dict(resp.getheaders()),data,elapsed
    finally:conn.close()
def p95(vals):
    return sorted(vals)[int(.95*len(vals))-1]
def run_http(temp):
    import socket
    root=temp/"public";root.mkdir()
    for name in ("blocked.json","ready.json","similar.json","blocked.html","ready.html"):
        shutil.copyfile(PUBLIC/"live_verified"/name,root/name)
    shutil.copyfile(V3.parent/"index.html",root/"index.html")
    shutil.copyfile(V3.parent/"social-v3.png",root/"social-v3.png")
    with socket.socket() as s:s.bind(("127.0.0.1",0));port=s.getsockname()[1]
    proc=subprocess.Popen([sys.executable,str(V3/"server.py"),"--root",str(root),"--host","127.0.0.1","--port",str(port)],
                          stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    cases=("missing","wrong","stale","conflict","issue","pass")
    try:
        for _ in range(60):
            try:
                assert request(port,"/")[0]==200
                break
            except OSError:time.sleep(.05)
        else:raise RuntimeError("Server startup failed")
        actual=[];engine=[];ids=set();counts={k:0 for k in cases}
        for _ in range(50):
            for k in cases:
                code,h,raw,ms=request(port,"/api/run?scenario="+k)
                assert code==200 and h["Cache-Control"]=="no-store, max-age=0"
                val=json.loads(raw);assert val["scenario"]==k and val["synthetic"] is True
                assert val["status"]==(READY if k=="pass" else BLOCKED)
                assert val["connector_calls"]==val["release_writes"]==val["model_calls"]==0
                assert val["integrity"]["verified"] and val["run_id"] not in ids
                ids.add(val["run_id"]);counts[k]+=1;actual.append(ms);engine.append(val["duration_ms"])
        code,_,data,_=request(port,"/api/proof");proof=json.loads(data)
        assert code==200 and proof["verified"] and len(proof["records"])==2
        # Actual HTTP tamper tests and recovery, without touching published receipts.
        p=root/"ready.json";raw=p.read_bytes();p.write_bytes(raw+b" ")
        tamper=request(port,"/api/proof")[0]
        p.write_bytes(raw);recover=request(port,"/api/proof")[0]
        assert (tamper,recover)==(503,200)
        malformed={"/api/run?scenario=pass&x=1":400,"/api/run?scenario=%70ass":400,
                   "/runtime/server.py":404,"/api/refresh":404,"/api/proof?x=1":400,
                   "/../ready.json":404,"/api/run":400}
        for path,expect in malformed.items():assert request(port,path)[0]==expect
        return {"requests":len(actual),"correct":sum(counts.values()),"case_counts":counts,"distinct_run_ids":len(ids),
                "loopback_http_median_ms":round(statistics.median(actual),3),"loopback_http_p95_ms":round(p95(actual),3),
                "engine_median_ms":round(statistics.median(engine),3),"engine_p95_ms":round(p95(engine),3),
                "proof_receipts_checked":len(proof["records"]),"proof_tamper_http":tamper,"restored_proof_http":recover,
                "invalid_requests_checked":len(malformed)}
    finally:
        proc.terminate()
        try:proc.communicate(timeout=4)
        except subprocess.TimeoutExpired:proc.kill();proc.communicate()
def main():
    parser=argparse.ArgumentParser();parser.add_argument("--output",type=Path,default=HERE/"results.json")
    args=parser.parse_args()
    cases=labelled()
    with tempfile.TemporaryDirectory(prefix="rescuer-audit-") as td:
        temp=Path(td)
        rows=[]
        for name,expected,x in cases:
            a,b=result(baseline,x),result(candidate,x)
            cli=run_cli(x,temp)
            assert cli==a,(name,a,cli)
            rows.append(dict(case=name,expected=expected,baseline=a,baseline_cli=cli,candidate=b))
        http=run_http(temp)
    output={"scope":"Synthetic hand-labelled policy and stricter candidate schema tests, localhost only; no private data or connector/provider calls",
            "baseline_sha256":hashlib.sha256((V3/"rescuer.py").read_bytes()).hexdigest(),
            "cases":rows,"summary":{"cases":len(rows),
                "baseline_pass":sum(x["expected"]==x["baseline"] for x in rows),
                "candidate_pass":sum(x["expected"]==x["candidate"] for x in rows),
                "baseline_false_ready":sum(x["expected"]!=READY and x["baseline"]==READY for x in rows),
                "candidate_false_ready":sum(x["expected"]!=READY and x["candidate"]==READY for x in rows)},
            "metamorphic":metamorphic(),"http":http}
    args.output.write_text(json.dumps(output,indent=2)+"\n")
    print(json.dumps({k:output[k] for k in ("summary","metamorphic","http")},indent=2))
    assert output["summary"]["candidate_pass"]==len(rows)
    assert output["metamorphic"]["baseline_pass"]==output["metamorphic"]["candidate_pass"]==1000
if __name__=="__main__":main()
