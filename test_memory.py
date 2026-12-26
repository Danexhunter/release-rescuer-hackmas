import unittest
from pinecone_memory import *
from demo_live import run_demo
import tempfile,pathlib
class TestMemory(unittest.TestCase):
    def test_internal(self):
        self.assertEqual(gateway_url({"match":"connected","connector":{"gateway_base_url":"http://sprite.internal/v1/gateway/pinecone/abc"}}),"http://sprite.internal/v1/gateway/pinecone/abc")
    def test_refuse_external(self):
        with self.assertRaises(RuntimeError):gateway_url({"match":"connected","connector":{"gateway_base_url":"https://example.com/v1/gateway/pinecone/abc"}})
    def test_refuse_unconnected(self):
        with self.assertRaises(RuntimeError):gateway_url({"match":"restricted"})
    def test_vector(self):
        v=vector("unit manifest ready");self.assertAlmostEqual(sum(x*x for x in v),1);self.assertEqual(v,vector("unit manifest ready"))
    def test_hash(self):
        self.assertEqual(sha256({"a":1,"b":2}),sha256({"b":2,"a":1}))
    def test_tamper(self):
        m=Memory("http://sprite.internal/v1/gateway/pinecone/abc")
        m.request=lambda *args:{"vectors":{"bad":{"metadata":{"payload":"{}","sha256":"wrong","kind":"release-evidence","synthetic":True}}}}
        with self.assertRaises(RuntimeError):m.get("bad")
    def test_roundtrip_decoding(self):
        m=Memory("http://sprite.internal/v1/gateway/pinecone/abc")
        snapshot={"mode":"connector","source":"synthetic-ci-demo"}
        m.request=lambda *args:{"vectors":{"id":{"metadata":{"payload":canonical(snapshot),"sha256":sha256(snapshot),"kind":"release-evidence","synthetic":True}}}}
        self.assertEqual(m.get("id"),snapshot)
    def test_missing_vector(self):
        m=Memory("http://sprite.internal/v1/gateway/pinecone/abc");m.request=lambda *args:{"vectors":{}}
        with self.assertRaises(LookupError):m.get("missing")
if __name__=="__main__":unittest.main()
