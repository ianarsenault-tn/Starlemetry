"""The dashboard, desktop icon and vector exports use the same orbital mark."""
import base64
from pathlib import Path

BRAND=Path(__file__).resolve().parents[1]/'brand'
PALETTE=Path(__file__).with_name('palette.css').read_text('utf8')
MARK=(BRAND/'Starlemetry.svg').read_text('utf8')
ART=MARK.split('>',1)[1].rsplit('</svg>',1)[0]

# Draw the lettering as outlines so it stays identical offline and on other platforms.
GLYPHS={
    'S':(18,'M17.6 0v4H5.8Q4 4 4 6t1.8 2h6.6Q18 8 18 13.8v.4Q18 20 12.2 20H.5v-4h11.7q1.8 0 1.8-2t-1.8-2H5.8Q0 12 0 6.2v-.4Q0 0 5.8 0Z'),
    'T':(19,'M0 0h19v4h-7.3v16H7.3V4H0Z'),
    'A':(22,'M0 20 9 0h4l9 20h-4.8L11 5.4 4.8 20ZM7.7 17l1.6-3.7h3.4l1.6 3.7Z'),
    'R':(19,'M0 20V0h12q6 0 6 6v1.5q0 4.8-4.7 5.7L19 20h-5.5L8 13.5H5.9V9.7H12q1.8 0 1.8-2V6q0-2-1.8-2H4.3v16Z'),
    'L':(16,'M0 0h4.4v16H16v4H0Z'),
    'E':(17,'M0 0h17v4H0ZM0 8h15.5v3.9H4.3V16H17v4H0Z'),
    'M':(23,'M0 20V0h4.4l7.1 10.2L18.6 0H23v20h-4.3V7.2L11.5 17 4.3 7.2V20Z'),
    'Y':(21,'M0 0h5.2l5.3 8.4L15.8 0H21l-8.3 12.5V20H8.3v-7.5Z')
}
def lettering():
    paths=[]
    x=0
    for i,c in enumerate('STARLEMETRY'):
        width,path=GLYPHS[c]
        color='#29deff' if i<4 else '#edf7ff'
        paths.append(f'<path transform="translate({x})" fill="{color}" d="{path}"/>')
        x+=width+(4 if i==1 else 6)
    return x-6,'\n  '.join(paths)
WIDTH,TYPE=lettering()

def svg(width,height,body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="Starlemetry">{body}</svg>'

LOCKUP=svg(84+WIDTH*1.25,64,ART+f'  <g transform="translate(84 19.5) scale(1.25)">{TYPE}</g>\n')
TILE=svg(80,80,'<rect width="80" height="80" rx="18" fill="#0a1d30"/>'+f'<g transform="translate(8 8)">{ART}</g>')
def data_uri(asset):
    return 'data:image/svg+xml;base64,'+base64.b64encode(asset.encode()).decode('ascii')

def branded(template):
    favicon=f'<link rel="icon" type="image/svg+xml" href="{data_uri(TILE)}">'
    # Keep the emblem visible when narrow screens collapse the name.
    logo=MARK.replace('<svg ','<svg class="emblem" ')+(
        f'<svg class="wordmark" aria-hidden="true" viewBox="0 0 {WIDTH} 20">{TYPE}</svg>')
    return template.replace('<!--FAVICON-->',favicon+'\n<style>'+PALETTE+'</style>').replace('<!--IDENTITY-->',logo)

def export():
    import os,struct
    from playwright.sync_api import sync_playwright
    (BRAND/'Starlemetry-horizontal.svg').write_text(LOCKUP,encoding='utf8')
    (BRAND/'Starlemetry-app.svg').write_text(TILE,encoding='utf8')
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get('CHROME',r'C:\Program Files\Google\Chrome\Application\chrome.exe'),
                  headless=True,args=['--disable-background-networking','--disable-extensions'])
        page=browser.new_page()
        def render(asset,size):
            page.set_viewport_size({'width':size,'height':size})
            page.set_content('<style>body{margin:0}svg{display:block;width:100%;height:100%}</style>'+asset)
            return page.screenshot(omit_background=True)
        (BRAND/'Starlemetry.png').write_bytes(render(MARK,1024))
        sizes=(16,20,24,32,40,48,64,128,256)
        header=bytearray(struct.pack('<HHH',0,1,len(sizes)))
        body=bytearray()
        for n in sizes:
            png=render(TILE,n)
            header.extend(struct.pack('<BBBBHHII',n%256,n%256,0,0,1,32,len(png),6+16*len(sizes)+len(body)))
            body.extend(png)
        (BRAND/'Starlemetry.ico').write_bytes(header+body)
        browser.close()
    print('Starlemetry artwork exported')

if __name__=='__main__':export()
