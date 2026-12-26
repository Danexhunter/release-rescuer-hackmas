from pathlib import Path
import subprocess,tempfile,shutil,time,urllib.request,os
p=Path(__file__).resolve().parent; repo=(p.parent/'Hackmas_PublicRepo/live_verified') if (p.parent/'Hackmas_PublicRepo/live_verified').exists() else p.parent/'live_verified'
with tempfile.TemporaryDirectory() as td:
 root=Path(td);shutil.copy(p/'index.html',root/'index.html');shutil.copy(p/'social-v3.png',root/'social-v3.png')
 for item in repo.glob('*'):
  if item.is_file() and item.name!='index.html':shutil.copy(item,root/item.name)
 source=p.parent/'Hackmas_ReleaseRescuer_Verified.zip';shutil.copy(source,root/'source.zip') if source.exists() else None
 server=subprocess.Popen(['python',str(p/'runtime/server.py'),'--root',td,'--port','18891'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
 try:
  for _ in range(30):
   try:
    with urllib.request.urlopen('http://127.0.0.1:18891/?v=3',timeout=.5) as r:assert r.headers['Cache-Control']=='no-store, max-age=0';assert b'LIVE RELEASE LAB V3' in r.read();break
   except OSError:time.sleep(.1)
  else:raise RuntimeError('Server not reachable')
  subprocess.run(['node',str(p/'test_frontend.js')],check=True,env={**os.environ,'TEST_BASE':'http://127.0.0.1:18891'})
 finally:
  server.terminate();server.wait(timeout=5);print(server.stdout.read())
