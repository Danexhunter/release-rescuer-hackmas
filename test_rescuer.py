import unittest
import copy
from datetime import datetime, timezone
from rescuer import analyze,render
NOW=datetime(2026,12,26,9,10,tzinfo=timezone.utc)
SHA="a"*40
def fixture():
    return {"repo":"example/release-demo","head":SHA,"mode":"fixture","captured_at":"2026-12-26T09:09:00Z","complete":True,
        "required_checks":["unit-tests","security-scan"],"issues":[],"checks":[{"name":n,"head_sha":SHA,"status":"completed","conclusion":"success","observed_at":"2026-12-26T09:08:00Z"} for n in ["unit-tests","security-scan"]]}
class Test(unittest.TestCase):
    def status(self,x):return analyze(x,NOW)["status"]
    def test_ready(self):self.assertEqual(self.status(fixture()),"READY FOR REVIEW")
    def test_missing(self):
        x=fixture();x["checks"].pop();self.assertEqual(self.status(x),"BLOCKED")
    def test_wrong_sha(self):
        x=fixture();x["checks"][0]["head_sha"]="b"*40;self.assertEqual(self.status(x),"BLOCKED")
    def test_incomplete(self):
        x=fixture();x["complete"]=False;self.assertEqual(self.status(x),"BLOCKED")
    def test_stale(self):
        x=fixture();x["captured_at"]="2026-12-25T09:09:00Z";self.assertEqual(self.status(x),"BLOCKED")
    def test_conflicting(self):
        x=fixture();y=copy.deepcopy(x["checks"][0]);y["conclusion"]="failure";x["checks"].append(y);self.assertEqual(self.status(x),"BLOCKED")
    def test_newer_failure(self):
        x=fixture();y=copy.deepcopy(x["checks"][0]);y["observed_at"]="2026-12-26T09:09:00Z";y["conclusion"]="failure";x["checks"].append(y);self.assertEqual(self.status(x),"BLOCKED")
    def test_issue(self):
        x=fixture();x["issues"]=[{"number":1,"state":"open","labels":["release-blocker"]}];self.assertEqual(self.status(x),"BLOCKED")
    def test_closed_issue(self):
        x=fixture();x["issues"]=[{"number":1,"state":"closed","labels":["release-blocker"]}];self.assertEqual(self.status(x),"READY FOR REVIEW")
    def test_fixture_label(self):self.assertIn("SIMULATED FIXTURE",render(analyze(fixture(),NOW)))
    def test_no_checks_error(self):
        x=fixture();x["required_checks"]=[]
        with self.assertRaises(ValueError):analyze(x,NOW)
    def test_future_check(self):
        x=fixture();x["checks"][0]["observed_at"]="2027-01-01T09:08:00Z";self.assertEqual(self.status(x),"BLOCKED")
if __name__=="__main__":unittest.main()
