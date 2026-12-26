from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
p=Path(__file__).resolve().parent
im=Image.new('RGB',(1200,630)); px=im.load()
for y in range(630):
 for x in range(1200):
  t=max(0,1-((x-970)**2+(y-60)**2)**.5/1000);px[x,y]=(int(13+18*t),int(23+30*t),int(39+16*t))
d=ImageDraw.Draw(im);fm='/usr/share/fonts/truetype/dejavu/DejaVuSans';F=lambda s,b=False:ImageFont.truetype(fm+('-Bold.ttf' if b else '.ttf'),s)
ink='#f0f5fe';sub='#aec4d8';mint='#7bf4ba';red='#ff9188';line='#395570';gold='#ffcc75'
d.rounded_rectangle((62,48,108,94),12,fill='#235444');d.text((71,53),'✓',font=F(28,True),fill=mint);d.text((123,56),'Release Rescuer',font=F(29,True),fill=ink);d.rounded_rectangle((940,50,1138,94),20,fill='#174534',outline='#40876b',width=2);d.text((962,61),'LIVE LAB V3',font=F(20,True),fill=mint)
d.text((62,135),'Stop bad releases',font=F(66,True),fill=ink);d.text((62,210),'before they ship.',font=F(66,True),fill=mint);d.text((66,300),'Run the actual policy • Inspect verifiable evidence',font=F(26),fill=sub)
for x,tag,title,col,detail in [(63,'01','BLOCKED',red,'Find the missing check'),(430,'02','VERIFY',gold,'Check the same release'),(797,'03','READY',mint,'Human reviews the proof')]:
 d.rounded_rectangle((x,372,x+340,533),18,fill='#18283d',outline=line,width=2);d.text((x+24,391),tag,font=F(20,True),fill=sub);d.text((x+24,427),title,font=F(34,True),fill=col);d.text((x+24,485),detail,font=F(19),fill=sub)
d.text((63,572),'FLY.IO SPRITES   ×   PINECONE     |     Synthetic release lab • 20 original tests passed',font=F(19,True),fill=sub)
im.save(p/'social-v3.png',optimize=True)
print('Social preview 1200x630', (p/'social-v3.png').stat().st_size,'bytes')
