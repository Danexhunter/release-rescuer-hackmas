"""Run only inside the authorized Hack-mas Sprite; real gateway round-trip,
synthetic release fixture grounded in actual local checks. Never calls GitHub.
"""
from datetime import datetime,timezone
import hashlib,json,pathlib,subprocess,sys,tempfile
from rescuer import analyze,render
from pinecone_memory import Memory,discover,sha256
ROOT=pathlib.Path(__file__).resolve().parent
def utc():return datetime.now(timezone.utc).isoformat()
def run_demo(memory,output):
    output.mkdir(exist_ok=True,parents=True)
    memory.ensure_index()
    with tempfile.TemporaryDirectory() as td:
        payload=pathlib.Path(td)/"release.txt"
        payload.write_text("synthetic release payload\n")
        sha=hashlib.sha1(payload.read_bytes()).hexdigest()
        manifest=hashlib.sha256(payload.read_bytes()).hexdigest()
        test=subprocess.run([sys.executable,"-m","unittest","-q"],cwd=ROOT,capture_output=True,timeout=15)
        if test.returncode:raise RuntimeError("Unit tests did not pass")
        snap={"repo":"example/release-demo","head":sha,"mode":"connector","source":"synthetic-ci-demo",
            "captured_at":utc(),"complete":True,"required_checks":["unit-tests","release-manifest"],"issues":[],
            "checks":[{"name":"unit-tests","head_sha":sha,"status":"completed","conclusion":"success","observed_at":utc()}]}
        run_id=hashlib.sha256(utc().encode()).hexdigest()[:15]
        reports=[]
        for phase in ("blocked","ready"):
            if phase=="ready":
                if hashlib.sha256(payload.read_bytes()).hexdigest()!=manifest:raise RuntimeError("Manifest verification failed")
                snap["checks"].append({"name":"release-manifest","head_sha":sha,"status":"completed","conclusion":"success","observed_at":utc()})
                snap["captured_at"]=utc()
            id=f"{run_id}-{phase}"
            memory.put(id,snap,"unit tests release manifest missing evidence" if phase=="blocked" else "verified manifest release review ready")
            recovered=memory.wait_get(id,snap)
            report=analyze(recovered)
            report["demo_note"]="Synthetic release payload, actual local checks and live Pinecone read; not a GitHub CI integration."
            report["evidence_id"]=id
            report["evidence_sha256"]=sha256(recovered)
            expected="BLOCKED" if phase=="blocked" else "READY FOR REVIEW"
            if report["status"]!=expected:raise RuntimeError(f"Unexpected {phase} gate")
            (output/f"{phase}.json").write_text(json.dumps(report,indent=2))
            (output/f"{phase}.html").write_text(render(report))
            reports.append(report)
        similar=memory.similar("release manifest")
        matches=similar.get("matches",[])
        (output/"similar.json").write_text(json.dumps({"matches":[{"id":m["id"],"score":m["score"]} for m in matches]},indent=2))
        return {"blocked":reports[0]["status"],"ready":reports[1]["status"],"same_head":reports[0]["head"]==reports[1]["head"],"retrieval_matches":len(matches)}
if __name__=="__main__":print(json.dumps(run_demo(Memory(discover()),ROOT/"live_demo"),indent=2))
