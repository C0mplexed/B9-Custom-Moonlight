import subprocess, wave, math, tempfile, pathlib
import numpy as np
from PIL import Image,ImageDraw,ImageFont
base=pathlib.Path(__file__).parent/'app'
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'; bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
labels=['VÄNSTER FRAM','CENTER','HÖGER FRAM','HÖGER BAK','VÄNSTER BAK','SUBWOOFER (LFE)']; mapping=[0,2,1,5,4,3]
positions=[(105,100),(320,82),(535,100),(535,270),(105,270),(320,310)]
for size,name in [(80,'icon.png'),(130,'largeIcon.png')]:
 im=Image.new('RGB',(size,size),'#14283b'); d=ImageDraw.Draw(im);d.rounded_rectangle((size*.14,size*.14,size*.86,size*.86),radius=size*.12,outline='#75e6b7',width=max(2,size//25)); d.text((size/2,size/2),'5.1',font=ImageFont.truetype(bold,int(size*.27)),fill='white',anchor='mm'); im.save(base/name)
with tempfile.TemporaryDirectory() as td:
 p=pathlib.Path(td); sr=48000; duration=20; a=np.zeros((sr*duration,6),dtype=np.float32)
 for i,ch in enumerate(mapping):
  start=1+i*3; t=np.arange(int(2.4*sr))/sr; env=np.minimum(np.minimum(t/.04,(2.4-t)/.04),1).clip(0,1); gate=(np.mod(t,.65)<.45); # soft envelope at every pulse
  local=np.mod(t,.65); pulse=np.minimum(np.minimum(local/.025,(.45-local)/.025),1).clip(0,1)
  a[start*sr:start*sr+len(t),ch]=.12*np.sin(2*np.pi*(60 if ch==3 else 520)*t)*env*pulse
 # use raw PCM with explicitly declared channel order FL FR FC LFE BL BR
 (p/'audio.raw').write_bytes((a*32767).astype('<i2').tobytes())
 with (p/'video.raw').open('wb') as f:
  for sec in range(duration):
   idx=(sec-1)//3 if sec>=1 else -1; idx=idx if idx<6 else -1
   im=Image.new('RGB',(640,360),'#101721'); d=ImageDraw.Draw(im); d.text((320,20),'B9  /  DOLBY DIGITAL 5.1',font=ImageFont.truetype(bold,17),fill='#b9ccdb',anchor='mm')
   for j,(x,y) in enumerate(positions):
    active=j==idx; d.rounded_rectangle((x-53,y-22,x+53,y+22),radius=8,fill='#236a50' if active else '#263747',outline='#8ef0c3' if active else '#647889',width=2); d.text((x,y),['FL','C','FR','SR','SL','LFE'][j],font=ImageFont.truetype(bold,20),fill='white',anchor='mm')
   d.text((320,174),labels[idx] if idx>=0 else ('START' if sec==0 else 'KLART'),font=ImageFont.truetype(bold,28),fill='white',anchor='mm');d.text((320,210),'Lyssna på markerad kanal',font=ImageFont.truetype(font,15),fill='#a8bac9',anchor='mm')
   raw=im.tobytes();f.write(raw*10)
 for rate in [448,640]:
  subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','640x360','-r','10','-i',str(p/'video.raw'),'-f','s16le','-ar','48000','-ac','6','-channel_layout','5.1','-i',str(p/'audio.raw'),'-c:v','libx264','-preset','fast','-profile:v','baseline','-pix_fmt','yuv420p','-r','30','-c:a','ac3','-b:a',str(rate)+'k','-movflags','+faststart',str(base/f'ac3-{rate}.mp4')],check=True)
