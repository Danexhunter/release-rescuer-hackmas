"""Build a static replay from the immutable verified receipts and actual policy-generated fixtures."""
import copy,json,pathlib,sys
from datetime import datetime,timezone
ROOT=pathlib.Path(__file__).resolve().parent
repo=ROOT.parent if (ROOT.parent/'rescuer.py').is_file() else ROOT.parent/'Hackmas_PublicRepo'
sys.path.insert(0,str(repo))
from rescuer import analyze

def make_cases():
 now=datetime(2026,12,26,9,28,tzinfo=timezone.utc); stamp=now.isoformat(); sha='a'*40
 def check(name,head=sha,conclusion='success'):
  return {'name':name,'head_sha':head,'status':'completed','conclusion':conclusion,'observed_at':stamp}
 base={'repo':'example/release-demo','head':sha,'mode':'fixture','captured_at':stamp,'complete':True,'required_checks':['unit-tests','release-manifest'],'issues':[],'checks':[check('unit-tests'),check('release-manifest')]}
 cases=[]
 for key,name,explain,mutation in [
  ('missing','Missing manifest check','No proof that the release artifact matches what was tested.',lambda s:s['checks'].pop()),
  ('wrong','Wrong commit','A passing check for yesterday’s code cannot prove today’s release is safe.',lambda s:s['checks'][1].update(head_sha='b'*40)),
  ('stale','Outdated evidence','An old snapshot cannot establish the current release state.',lambda s:s.update(captured_at='2026-12-26T08:28:00+00:00')),
  ('conflict','Conflicting test results','Two different conclusions at the same time are not trustworthy.',lambda s:s['checks'].append(check('release-manifest',conclusion='failure'))),
  ('issue','Open release blocker','A serious known issue is still open, even if every test is green.',lambda s:s['issues'].append({'number':7,'state':'open','labels':['release-blocker']})),
  ('pass','Everything verified','All required checks match this commit with current, complete evidence and no open blocker.',lambda s:None),
 ]:
  snap=copy.deepcopy(base);mutation(snap);report=analyze(snap,now);assert report['status']==('READY FOR REVIEW' if key=='pass' else 'BLOCKED')
  cases.append({'id':key,'name':name,'explain':explain,'report':report})
 return cases

def payload():
 receipts=ROOT if (ROOT/'blocked.json').is_file() else repo/'live_verified';before=json.loads((receipts/'blocked.json').read_text());after=json.loads((receipts/'ready.json').read_text());similar=json.loads((receipts/'similar.json').read_text());assert before['head']==after['head'] and before['status']=='BLOCKED' and after['status']=='READY FOR REVIEW';assert {m['id'] for m in similar['matches']}=={before['evidence_id'],after['evidence_id']};return {'before':before,'after':after,'similar':similar,'cases':make_cases()}

if __name__=='__main__':
 data=json.dumps(payload(),ensure_ascii=False).replace('</','<\\/');template=(ROOT/'template.html').read_text();assert template.count('__VERIFIED_PAYLOAD__')==1;(ROOT/'index.html').write_text(template.replace('__VERIFIED_PAYLOAD__',data));print('Rendered real evidence replay and six engine-generated scenarios')
