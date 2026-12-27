import copy, json, subprocess, sys, tempfile, unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
NOW="2026-12-26T19:00:00Z"
HEAD="a"*40
def pair():
    def snapshot(captured, test_passed, issue_open):
        return dict(repo="example/release-demo", head=HEAD,mode="fixture",captured_at=captured,
                    complete=True,required_checks=["unit-tests","release-manifest"],
                    checks=[dict(name=n,head_sha=HEAD,status="completed",conclusion=("success" if test_passed or n=="release-manifest" else "failure"),observed_at=captured) for n in ("unit-tests","release-manifest")],
                    issues=[dict(number=7,state="open" if issue_open else "closed",labels=["release-blocker"])])
    return snapshot("2026-12-26T18:50:00Z", False, True),snapshot("2026-12-26T18:59:00Z", True, False)
def run(before,after,clock=NOW):
    with tempfile.TemporaryDirectory() as t:
        p,c=Path(t)/"p.json",Path(t)/"c.json"
        for item,path in ((before,p),(after,c)):
            path.write_bytes(item if isinstance(item,bytes) else json.dumps(item).encode())
        args=[sys.executable,str(HERE/"review.py"),str(p),str(c)]
        if clock: args+=["--fixture-now",clock]
        proc=subprocess.run(args,capture_output=True,timeout=5)
        assert not proc.stderr,proc.stderr
        return proc.returncode,json.loads(proc.stdout)
class Review(unittest.TestCase):
    def expect(self,a,b,status):
        code,r=run(a,b)
        self.assertEqual(r["status"],status)
        self.assertEqual(code,{"READY FOR REVIEW":0,"BLOCKED":2,"REJECTED":3}[status])
        self.assertTrue(r["approval_required"])
        self.assertEqual(r["release_writes"],0)
        self.assertEqual(r["connector_calls"],0)
        return r
    def test_repaired(self):
        a,b=pair();r=self.expect(a,b,"READY FOR REVIEW")
        self.assertEqual(r["before_status"],"BLOCKED")
        self.assertEqual(r["cleared"],["Open release blocker #7","Required check: unit-tests"])
        self.assertEqual(r["check_changes"],[dict(check="unit-tests",before="unverified",after="passed")])
    def test_new_blocker(self):
        a,b=pair();b["issues"]=[dict(number=8,state="open",labels=["release-blocker"])]
        r=self.expect(a,b,"BLOCKED")
        self.assertEqual(r["introduced"],["Open release blocker #8"])
        self.assertEqual(len(r["cleared"]),2)
    def test_unchanged_blocker(self):
        a,b=pair();b["issues"][0]["state"]="open"
        r=self.expect(a,b,"BLOCKED");self.assertEqual(r["remaining"],["Open release blocker #7"])
    def test_policy_drift(self):
        a,b=pair();b["required_checks"].remove("unit-tests")
        r=self.expect(a,b,"REJECTED");self.assertIn("policy changed",r["reason"])
    def test_different_commit(self):
        a,b=pair();b["head"]="b"*40
        self.assertIn("commit changed",self.expect(a,b,"REJECTED")["reason"])
    def test_different_repo(self):
        a,b=pair();b["repo"]="example/other"
        self.assertIn("commit changed",self.expect(a,b,"REJECTED")["reason"])
    def test_reverse_clock(self):
        a,b=pair();self.assertIn("strictly newer",self.expect(b,a,"REJECTED")["reason"])
    def test_incomplete(self):
        a,b=pair();b["complete"]=False
        r=self.expect(a,b,"BLOCKED");self.assertFalse(r["comparison_reliable"])
        self.assertEqual(r["cleared"],[]);self.assertEqual(len(r["no_longer_observed_unconfirmed"]),2)
    def test_previous_incomplete(self):
        a,b=pair();a["complete"]=False
        r=self.expect(a,b,"READY FOR REVIEW");self.assertFalse(r["comparison_reliable"]);self.assertEqual(r["cleared"],[])
    def test_stale(self):
        a,b=pair();code,r=run(a,b,"2026-12-26T19:16:00Z")
        self.assertEqual(code,2);self.assertFalse(r["comparison_reliable"]);self.assertEqual(r["cleared"],[])
    def test_missing_check(self):
        a,b=pair();b["checks"].pop(0)
        r=self.expect(a,b,"BLOCKED");self.assertEqual(r["remaining"],["Required check: unit-tests"])
    def test_required_reorder(self):
        a,b=pair();b["required_checks"].reverse()
        self.assertEqual(len(self.expect(a,b,"READY FOR REVIEW")["cleared"]),2)
    def test_connector_replay_refused(self):
        a,b=pair();b["mode"]="connector"
        self.assertIn("Clock override",self.expect(a,b,"REJECTED")["reason"])
    def test_malformed(self):
        a,b=pair();self.expect(a,b'{"complete":true,"complete":false}',"REJECTED")
        self.expect(a,b'x'*65537,"REJECTED");self.expect(a,b'{"x":NaN}',"REJECTED")
    def test_schema(self):
        a,b=pair();b["issues"]={};self.expect(a,b,"REJECTED")
    def test_no_false_ready_for_future_check(self):
        a,b=pair();b["checks"][0]["observed_at"]="2026-12-26T18:59:31Z"
        self.expect(a,b,"REJECTED")
if __name__=="__main__":unittest.main(verbosity=2)
