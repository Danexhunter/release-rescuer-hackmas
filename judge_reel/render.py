"""Render a silent evidence reel using exact saved HTTP receipts, not a screen recording."""
from PIL import Image, ImageDraw, ImageFont
import json, pathlib, textwrap
P=pathlib.Path(__file__).resolve().parent
R=json.loads((P/'run_receipt.json').read_text())
W,H=1280,720
bg='#0b1118'; panel='#111c26'; line='#2b3d4c'; white='#eef5fa'; muted='#a8bbc9'; mint='#8bdebb'; red='#ff8e90'
fonts='/usr/share/fonts/truetype/dejavu/'
def font(n,b=False,m=False):
 return ImageFont.truetype(fonts+('DejaVuSansMono.ttf' if m else 'DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf'),n)
def make(i,kicker):
 im=Image.new('RGB',(W,H),bg);d=ImageDraw.Draw(im)
 d.text((58,42),'RELEASE RESCUER',font=font(24,True),fill=mint)
 d.text((1220,47),f'HACK-MAS 2026  /  {i:02d} OF 05',font=font(17,m=True),fill=muted,anchor='ra')
 d.line((58,87,1222,87),fill=line,width=2)
 d.text((58,111),kicker,font=font(21,True),fill=muted)
 d.line((58,651,1222,651),fill=line,width=2)
 d.text((58,670),'RECORDED EVIDENCE · LOCAL V3 SYNTHETIC FIXTURE EXECUTION',font=font(16,m=True),fill=muted)
 d.text((1222,670),'NO RELEASE WRITES',font=font(16,m=True),fill=mint,anchor='ra')
 return im,d
def txt(d,xy,s,n=24,b=False,c=white,m=False):
 d.text(xy,s,font=font(n,b,m),fill=c)
def box(d,y,title,detail,color=white):
 d.rounded_rectangle((58,y,1222,y+84),radius=12,fill=panel,outline=line,width=1)
 txt(d,(79,y+16),title,19,True,c=muted)
 txt(d,(79,y+43),detail,24,True,c=color)
def save(im,i):im.save(P/f'frame_{i:02d}.png')
im,d=make(1,'01   THE PROBLEM')
txt(d,(58,168),'Green tests are not',61,True)
txt(d,(58,243),'proof of a safe release.',61,True,c=mint)
txt(d,(58,353),'A manifest can be missing, stale or attached to the wrong commit.',27,c=muted)
box(d,428,'THE RELEASE GATE','Match evidence to the exact artifact before approval.')
txt(d,(58,553),'The next three cards summarize real HTTP responses from V3.',23,c=muted)
save(im,1)
for i,k,kick,title in [(2,'missing','02   MISSING EVIDENCE','Unit tests pass. Manifest missing.'),(3,'wrong','03   WRONG REVISION','A valid manifest, but for old code.'),(4,'pass','04   CORRECTED FIXTURE','All required evidence matches.')]:
 r=R[k]; color=red if r['status']=='BLOCKED' else mint
 im,d=make(i,kick)
 txt(d,(58,167),title,39,True)
 txt(d,(58,232),r['status'],53,True,c=color)
 # Display exact server evidence, not simulated screenshots.
 for j,e in enumerate(r['evidence']):
  box(d,314+j*91,e['check'].upper(),e['status'].upper(),mint if e['status']=='passed' else red)
 txt(d,(58,505),'NEXT ACTION',18,True,c=muted)
 txt(d,(58,531),r['next_action'],26,True)
 txt(d,(58,597),'RUN '+r['run_id']+'  /  '+r['evaluated_at'].replace('T',' ')[:19]+' UTC',19,c=muted,m=True)
 save(im,i)
im,d=make(5,'05   EVIDENCE & REPRODUCIBILITY')
txt(d,(58,161),'Proof, not a screenshot.',49,True,c=mint)
txt(d,(58,238),'Pinecone historical connector receipts: verified',31,True)
for j,r in enumerate(R['proof']['records']):
 box(d,291+j*91,r['status'],r['id']+'  /  SHA-256 '+r['sha256'][:12]+'…')
txt(d,(58,482),f"{len(R['proof']['similarity_matches'])} saved similarity matches · no fresh provider request",24,c=muted)
txt(d,(58,532),'Run the actual lab on Fly.io',26,True)
txt(d,(58,569),'release-rescuer-hackmas-cal4b.sprites.app/?v=3',22,c=mint,m=True)
save(im,5)
