"""Render a short silent showcase at a fixed time step using Starlemetry's 3D engine."""
import base64, os, subprocess
from pathlib import Path
from branding import LOCKUP,data_uri
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
FPS,SECONDS=30,6
RENDER=r"""([u,seq])=>{
  const q=worlds[index],s=u*u*(3-2*u),v=seq%2===0?s:1-s;
  const zoom=1.04+v*[1.09,.92,1.37,.63][seq];
  const view=frame();
  Object.assign(view,{
    cx:.656+v*[.096,.104,.122,.087][seq],cy:.50+v*[.155,.075,.32,-.063][seq],
    zoom, radius:.379*zoom, pitch:q.pitch+(u-.5)*[.18,-.24,.2,.12][seq],
    tilt:q.tilt+(u-.5)*[.13,.14,-.18,.12][seq],
    angle:q.yaw+(u-.42)*[.39,.58,.51,.52][seq],shift:.022+u*.098,
    light:q.sun+(u-.36)*[-.35,.29,-.44,-.65][seq]
  });
  engine.draw(model,view);
  const ctx=plate.getContext('2d');
  ctx.drawImage(canvas,0,0,1920,1080);
  const veil=ctx.createLinearGradient(0,0,975,0);
  veil.addColorStop(0,'rgba(2,7,15,.6)');veil.addColorStop(1,'rgba(2,7,15,0)');
  ctx.fillStyle=veil;ctx.fillRect(0,0,975,1080);
  ctx.drawImage(wordmark,111,78,286,43);
  ctx.save();ctx.translate(112,828-18*s);ctx.fillStyle='#29deff';
  ctx.fillRect(0,-9,45,2);
  ctx.font='500 21px Consolas';ctx.letterSpacing='3px';
  ctx.fillText('STANTON '+q.numeral+'   /   '+q.kind.toUpperCase(),65,0);
  ctx.letterSpacing='-4px';ctx.fillStyle='#f4faff';ctx.font='500 112px "Segoe UI"';
  ctx.fillText(q.name,-5,117);ctx.restore();
  const fade=Math.max(seq===0?0:1-u*20,1-(1-u)*(seq===3?11:20),0);
  if(fade>0){ctx.fillStyle='rgba(2,6,12,'+fade+')';ctx.fillRect(0,0,1920,1080)}
  return plate.toDataURL('image/jpeg',.965).split(',')[1];
}"""
def main():
    path=os.environ.get('CHROME',r'C:\Program Files\Google\Chrome\Application\chrome.exe')
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=path,headless=True,args=['--enable-unsafe-swiftshader','--disable-extensions','--disable-background-networking'])
        page=b.new_page(viewport={'width':1920,'height':1080})
        page.goto((ROOT/'Stanton-preview.html').as_uri())
        page.evaluate("async src=>{window.wordmark=new Image();wordmark.src=src;await wordmark.decode()}",data_uri(LOCKUP))
        page.wait_for_function('model && !busy')
        page.evaluate("pause(true);window.plate=document.createElement('canvas');plate.width=1920;plate.height=1080")
        cmd=['ffmpeg','-hide_banner','-loglevel','error','-n','-f','image2pipe','-framerate',str(FPS),'-codec:v','mjpeg','-i','pipe:0',
             '-an','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-threads','8','-crf','16','-preset','fast',
             '-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709','-movflags','+faststart',str(ROOT/'Stanton.mp4')]
        ff=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        try:
            for seq,k in enumerate([3,1,0,2]):
                page.evaluate('k=>choose(k)',k)
                frames=FPS*SECONDS
                for i in range(frames):
                    payload=page.evaluate(RENDER,[i/(frames-1),seq])
                    ff.stdin.write(base64.b64decode(payload))
                print('Shot',seq+1,'of 4 rendered',flush=True)
        finally:
            ff.stdin.close()
            code=ff.wait()
            b.close()
        if code:raise RuntimeError('Encoder stopped early')

if __name__=='__main__':main()
