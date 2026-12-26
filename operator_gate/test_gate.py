import copy, hashlib, json, subprocess, sys, unittest
from pathlib import Path
from datetime import datetime, timezone
from validation import V3

HERE=Path(__file__).resolve().parent
NOW="2026-12-26T19:00:00Z"
HEAD="a"*40
def fixture():
    return dict(repo="example/release-demo",head=HEAD,mode="fixture",captured_at="2026-12-26T18:59:00Z",
                complete=True,required_checks=["unit-tests","release-manifest"],issues=[],
                checks=[dict(name=n,head_sha=HEAD,status="completed",conclusion="success",observed_at="2026-12-26T18:58:50Z")
                        for n in ("unit-tests","release-manifest")])
def run(raw,replay=True):
    args=[sys.executable,str(HERE/"gate.py")]+(["--fixture-now",NOW] if replay else [])
    p=subprocess.run(args,input=raw,capture_output=True,timeout=5)
    assert not p.stderr,p.stderr
    return p.returncode,json.loads(p.stdout)
def encode(s):return json.dumps(s).encode()
def compare(snapshot):
    # Same immutable original gate, called directly through its actual CLI.
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        f=Path(td)/"fixture.json";f.write_bytes(encode(snapshot))
        p=subprocess.run([sys.executable,str(V3/"rescuer.py"),str(f),"--fixture-now",NOW],capture_output=True,timeout=5)
    return json.loads(p.stdout)["status"] if p.returncode==0 else "REJECTED"
class GateTests(unittest.TestCase):
    def expect(self,raw,expected,reason=None):
        code,resp=run(raw)
        self.assertEqual(resp["status"],expected)
        self.assertEqual(code,{"READY FOR REVIEW":0,"BLOCKED":2,"REJECTED":3}[expected])
        self.assertEqual(resp["release_writes"],0)
        self.assertEqual(resp["connector_calls"],0)
        self.assertEqual(resp["model_calls"],0)
        self.assertIn("authenticity not verified",resp["source"])
        if reason:self.assertEqual(resp["reason"],reason)
        return resp
    def test_valid_and_missing(self):
        x=fixture();r=self.expect(encode(x),"READY FOR REVIEW")
        self.assertEqual(r["input_sha256"],hashlib.sha256(encode(x)).hexdigest())
        self.assertEqual(compare(x),"READY FOR REVIEW")
        x["checks"].pop();r=self.expect(encode(x),"BLOCKED")
        self.assertIn("release-manifest",r["next_action"])
        self.assertEqual(compare(x),"BLOCKED")
    def test_repaired_proof_journey(self):
        x=fixture();x["issues"]={}
        self.assertEqual(compare(x),"READY FOR REVIEW")
        self.expect(encode(x),"REJECTED","Issues array required")
        x["issues"]=[dict(number=7,state="open",labels=["release-blocker"])]
        self.expect(encode(x),"BLOCKED")
        x["issues"][0]["state"]="closed"
        self.expect(encode(x),"READY FOR REVIEW")
    def test_clock_skew(self):
        x=fixture();x["checks"][0]["observed_at"]="2026-12-26T18:59:31Z"
        self.assertEqual(compare(x),"READY FOR REVIEW")
        self.expect(encode(x),"REJECTED","Check observation exceeds snapshot clock-skew tolerance")
        x["checks"][0]["observed_at"]="2026-12-26T18:59:30Z"
        self.expect(encode(x),"READY FOR REVIEW")
    def test_duplicate_json(self):self.expect(b'{"issues":[],"issues":{}}',"REJECTED","Duplicate JSON member")
    def test_bad_inputs(self):
        for raw in (b'\xff',b'{"bad":NaN}',b'{"bad":1e999}',b'{} trailing',b'['*10000+b']'*10000,b'x'*65537,b'"'+b'x'*513+b'"'):
            with self.subTest(raw=raw[:20]):self.expect(raw,"REJECTED")
    def test_schema_boundaries(self):
        for k,val in (("complete",1),("issues",""),("required_checks",{"unit-tests":1}),("checks",[None]),
                      ("checks",[{"name":"other"}]),("issues",[dict(number=True,state="closed",labels=[])])):
            x=fixture();x[k]=val
            with self.subTest(k=k):self.expect(encode(x),"REJECTED")
    def test_temporal_and_nonreplay_connector(self):
        x=fixture();x["mode"]="connector"
        self.expect(encode(x),"REJECTED","Clock override permitted only for synthetic fixtures")
        code,result=run(encode(x),False)
        self.assertIn(code,(0,2))
        self.assertNotIn("live",result["source"])
    def test_no_secret_echo_on_timestamp_error(self):
        x=fixture();x["captured_at"]="example-private-value"
        r=self.expect(encode(x),"REJECTED","Invalid capture timestamp")
        self.assertNotIn("example-private-value",json.dumps(r))
    def test_array_bound(self):
        x=fixture();x["checks"]*=130
        self.expect(encode(x),"REJECTED","Evidence array exceeds limit")
if __name__=="__main__":unittest.main(verbosity=2)
