import http.client
import json
import shutil
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
from datetime import datetime,timezone

from engine import evaluate, SCENARIOS
from proofs import proof, historical
from server import DemoServer
from refresh_proof import refresh

HERE=Path(__file__).resolve().parent
RECEIPTS=HERE.parent.parent/"Hackmas_PublicRepo"/"live_verified"
# On GitHub V3 is nested inside original repo; for offline run, find receipts through parent.
if not RECEIPTS.is_dir(): RECEIPTS=HERE.parent.parent/"live_verified"

class RuntimeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.td=tempfile.TemporaryDirectory()
        cls.root=Path(cls.td.name)/"public"; cls.root.mkdir()
        for f in ("blocked.json","ready.json","similar.json","blocked.html","ready.html"):
            shutil.copyfile(RECEIPTS/f, cls.root/f)
        (cls.root/"index.html").write_text("updated index")
        (cls.root/"social-v3.png").write_bytes(b"image")
        (cls.root/"secret.txt").write_text("private file")
        cls.server=DemoServer(("127.0.0.1",0),cls.root)
        cls.port=cls.server.server_port
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close();cls.thread.join(3);cls.td.cleanup()

    def request(self, path, method="GET", headers=None, body=None):
        conn=http.client.HTTPConnection("127.0.0.1",self.port,timeout=4)
        try:
            conn.request(method,path,headers=headers or {},body=body)
            resp=conn.getresponse()
            return resp.status, dict(resp.getheaders()), resp.read()
        finally: conn.close()

    def test_real_http_all_six(self):
        for scenario in SCENARIOS:
            with self.subTest(scenario=scenario):
                status,hdr,body=self.request("/api/run?scenario="+scenario)
                self.assertEqual(status,200)
                r=json.loads(body)
                self.assertEqual(r["scenario"],scenario)
                self.assertEqual(r["status"],"READY FOR REVIEW" if scenario=="pass" else "BLOCKED")
                self.assertEqual(len(r["trace"]),6)
                self.assertIs(r["synthetic"],True)
                self.assertIs(r["integrity"]["verified"],True)
                self.assertEqual(r["integrity"]["actual_sha256"],r["integrity"]["expected_sha256"])
                self.assertEqual(r["connector_calls"],0)
                self.assertEqual(r["release_writes"],0)
                self.assertEqual(r["model_calls"],0)
                self.assertEqual(hdr["Cache-Control"],"no-store, max-age=0")
                self.assertTrue(r["next_action"])
                self.assertEqual(len(r["evidence"]),2)
                if scenario=="pass": self.assertFalse(r["blockers"])
                else: self.assertTrue(r["blockers"])

    def test_fresh_run_ids_and_times(self):
        a=json.loads(self.request("/api/run?scenario=pass")[2])
        b=json.loads(self.request("/api/run?scenario=pass")[2])
        self.assertNotEqual(a["run_id"],b["run_id"])
        self.assertNotEqual(a["evaluated_at"],b["evaluated_at"])
        self.assertEqual(a["head"],b["head"])
        self.assertEqual(a["status"],b["status"])

    def test_meaningful_failure_specific_actions(self):
        for case, action in (("stale","Refresh the connector snapshot"),("issue","Resolve issue #7")):
            val=json.loads(self.request("/api/run?scenario="+case)[2])
            self.assertEqual(val["next_action"],action)
        self.assertIn("older revision",json.loads(self.request("/api/run?scenario=wrong")[2])["trace"][2]["detail"])
        self.assertIn("contradictory",json.loads(self.request("/api/run?scenario=conflict")[2])["trace"][2]["detail"])

    def test_no_cache_even_conditional_and_updated_bytes(self):
        status,hdr,body=self.request("/?v=3",headers={"If-Modified-Since":"Wed, 31 Dec 2030 23:59:59 GMT","If-None-Match":"*"})
        self.assertEqual((status,body),(200,b"updated index"))
        self.assertEqual(hdr["Cache-Control"],"no-store, max-age=0")
        (self.root/"index.html").write_text("updated again")
        try:
            r=self.request("/index.html? v=3".replace(" ",""),headers={"If-Modified-Since":"Wed, 31 Dec 2030 23:59:59 GMT"})
            self.assertEqual((r[0],r[2]),(200,b"updated again"))
        finally: (self.root/"index.html").write_text("updated index")
        self.assertNotIn("Last-Modified",hdr)
        self.assertNotIn("ETag",hdr)
        r=self.request("/social-v3.png")
        self.assertEqual(r[1]["Cache-Control"],"public, max-age=300")

    def test_proof_historical_receipts(self):
        r=self.request("/api/proof")
        self.assertEqual(r[0],200)
        body=json.loads(r[2])
        self.assertTrue(body["verified"]);self.assertTrue(body["synthetic"])
        self.assertEqual(len(body["records"]),2)
        self.assertEqual(len(body["similarity_matches"]),2)
        self.assertEqual(body["connector_calls_this_request"],0)
        self.assertEqual(r[1]["Cache-Control"],"no-store, max-age=0")

    def test_proof_tamper_fails_closed(self):
        f=self.root/"ready.json"; original=f.read_bytes()
        f.write_bytes(original+b" ")
        try: self.assertEqual(self.request("/api/proof")[0],503)
        finally:f.write_bytes(original)

    def test_wrong_queries_paths_methods_and_symlinks(self):
        for url in ("/api/run","/api/run?scenario=bad","/api/run?scenario=pass&scenario=missing",
                    "/api/run?scenario=%70ass","/api/run?user=example","/api/run?scenario=pass&x=1",
                    "/api/proof?scenario=pass","/?unknown=x","/?v=3&x=1"):
            with self.subTest(url=url): self.assertEqual(self.request(url)[0],400)
        for url in ("/secret.txt","/../secret.txt","/%2e%2e/secret.txt","/.git/config",
                    "/runtime/server.py","/api/refresh","/foo","/api/run/"):
            with self.subTest(url=url): self.assertEqual(self.request(url)[0],404)
        for method in ("POST","PUT","PATCH","DELETE","OPTIONS","TRACE"):
            with self.subTest(method=method): self.assertEqual(self.request("/api/run?scenario=pass",method)[0],405)
        self.assertEqual(self.request("/api/run?scenario=pass",method="HEAD")[0],405)
        self.assertEqual(self.request("/api/run?scenario=pass",body=b"x")[0],400)
        f=self.root/"icon.svg"; f.symlink_to(self.root/"secret.txt")
        try:self.assertEqual(self.request("/icon.svg")[0],404)
        finally:f.unlink()
        s,_,b=self.request("/",method="HEAD"); self.assertEqual((s,b),(200,b""))

    def test_pure_handlers_need_no_network(self):
        with patch("socket.create_connection",side_effect=RuntimeError("Forbidden network")), \
             patch("urllib.request.urlopen",side_effect=RuntimeError("Forbidden network")):
            for case in SCENARIOS: self.assertIn(evaluate(case)["status"],("BLOCKED","READY FOR REVIEW"))
            self.assertTrue(proof(self.root,self.root/"absent.json")["verified"])

    def test_refresh_receipt_is_fixed_not_public_command(self):
        local=Path(self.td.name)/"refresh_receipt.json"
        records,_=historical(self.root)
        good={"kind":"operator-read-only-pinecone-refresh","synthetic":True,"connector":"Pinecone",
              "reads":2,"records":[{k:x[k] for k in ("id","sha256","status","head")} for x in records],
              "refreshed_at":datetime.now(timezone.utc).isoformat()}
        local.write_text(json.dumps(good))
        self.assertTrue(proof(self.root,local)["refresh_verified"])
        good["records"][0]["sha256"]="0"*64
        local.write_text(json.dumps(good))
        self.assertFalse(proof(self.root,local)["refresh_verified"])
        class FakeMemory:
            def __init__(self):self.ids=[]
            def get(self,id):
                self.ids.append(id)
                return {"head":"bad"}
        fake=FakeMemory()
        with self.assertRaises(RuntimeError):refresh(self.root,fake)
        # Stops at the first mismatched fixed ID, with no writes or retries.
        self.assertEqual(fake.ids,["e6ea7b26bcb60e9-blocked"])

if __name__=="__main__": unittest.main()
