"""Release evidence with a real, scoped Sprites Pinecone gateway.
No SDK keys; never contacts a provider directly. Mock tests do not prove deploy.
"""
from datetime import datetime,timezone
import hashlib,json,re,subprocess,time
from urllib.parse import urlencode,urlsplit
from urllib.request import Request,build_opener,HTTPRedirectHandler,ProxyHandler

INDEX="release-rescuer-evidence"
NAMESPACE="hackmas-synthetic-demo"
DIM=64

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): raise RuntimeError("Gateway redirect refused")
def gateway_url(found):
    if found.get("match")!="connected":raise RuntimeError("Pinecone connector not connected")
    url=found["connector"]["gateway_base_url"].rstrip("/")
    p=urlsplit(url)
    if p.scheme!="http" or p.netloc!="sprite.internal" or not re.fullmatch(r"/v1/gateway/pinecone/[A-Za-z0-9_-]+",p.path) or p.query or p.fragment:
        raise RuntimeError("Expected internal Pinecone gateway; no direct provider fallback")
    return url

def discover():
    result=subprocess.run(["sprite-env","connectors","find","pinecone"],capture_output=True,text=True,check=True,timeout=15)
    return gateway_url(json.loads(result.stdout))

def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True)
def sha256(x):return hashlib.sha256(canonical(x).encode()).hexdigest()

def vector(text):
    v=[0.0]*DIM
    for word in re.findall("[a-z0-9]+",text.lower()):
        h=hashlib.sha256(word.encode()).digest()
        v[int.from_bytes(h[:4],'big')%DIM]+=1.0
    norm=sum(x*x for x in v)**0.5
    return [x/norm for x in v] if norm else [1.0]+[0.0]*(DIM-1)

class Memory:
    def __init__(self,base):
        self.base=gateway_url({"match":"connected","connector":{"gateway_base_url":base}})
        self.opener=build_opener(ProxyHandler({}),NoRedirect())
    def request(self,method,path,payload=None):
        if method not in ("GET","POST") or not path.startswith("/indexes") or ".." in path:
            raise ValueError("Unsupported gateway request")
        body=canonical(payload).encode() if payload is not None else None
        req=Request(self.base+path,data=body,headers={"Content-Type":"application/json"},method=method)
        with self.opener.open(req,timeout=40) as res:
            return json.load(res)
    def ensure_index(self):
        result=self.request("GET","/indexes")
        existing=[x for x in result.get("indexes",[]) if x.get("name")==INDEX]
        if not existing:
            self.request("POST","/indexes",{"name":INDEX,"dimension":DIM,"metric":"cosine","spec":{"serverless":{"cloud":"aws","region":"us-east-1"}}})
        for i in range(12):
            d=self.request("GET",f"/indexes/{INDEX}")
            if d.get("dimension")!=DIM:raise RuntimeError("Existing index dimensions differ")
            if d.get("status",{}).get("ready"):return
            time.sleep(3)
        raise RuntimeError("Index not ready; no blind writes")
    def put(self,id,record,words):
        if not re.fullmatch(r"[a-z0-9-]{1,100}",id):raise ValueError("Invalid evidence ID")
        data={"namespace":NAMESPACE,"vectors":[{"id":id,"values":vector(words),"metadata":{"payload":canonical(record),"sha256":sha256(record),"kind":"release-evidence","synthetic":True}}]}
        self.request("POST",f"/indexes/{INDEX}/vectors/upsert",data)
    def get(self,id):
        path=f"/indexes/{INDEX}/vectors/fetch?"+urlencode({"ids":id,"namespace":NAMESPACE})
        res=self.request("GET",path)
        metadata=res.get("vectors",{}).get(id,{}).get("metadata")
        if not metadata:raise LookupError("Evidence not present")
        r=json.loads(metadata["payload"])
        if not metadata.get("synthetic") or metadata.get("kind")!="release-evidence" or metadata["sha256"]!=sha256(r):
            raise RuntimeError("Evidence digest or provenance mismatch")
        if r.get("mode")!="connector" or r.get("source")!="synthetic-ci-demo":raise RuntimeError("Unexpected evidence source")
        return r
    def wait_get(self,id,expected):
        for _ in range(10):
            try:
                r=self.get(id)
                if sha256(r)==sha256(expected):return r
            except LookupError: pass
            time.sleep(2)
        raise RuntimeError("Evidence has not propagated or does not match")
    def similar(self,text):
        return self.request("POST",f"/indexes/{INDEX}/query",{"namespace":NAMESPACE,"vector":vector(text),"topK":3,"includeMetadata":False})
