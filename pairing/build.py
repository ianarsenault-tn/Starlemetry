"""Generate the HTTPS client from the same MFD sources embedded in the PC."""
from pathlib import Path
import argparse, hashlib, json, re, shutil
import sys
from previous import previous_assets

here = Path(__file__).resolve().parent
studio = here.parent / 'studio'
sys.path.insert(0,str(studio))
from build_live import atlas_script,bundle
out = here / 'public'
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--previous-mobile',type=Path,help='Verified pairing/public folder from the preceding release')
args=parser.parse_args()
out.mkdir(exist_ok=True)

# A phone can open the map for the first time after the Worker has changed.
# Retain only the previous immutable map and thumbnail directory. Do not copy
# old HTML, other scripts, settings or unknown files into the public directory.
retained=previous_assets(args.previous_mobile,out)

def read(name):
    return (studio / name).read_text(encoding='utf8')

css = ''.join(read('mfd'+part+'.css') for part in ('', '.combat', '.icons', '.display', '.workspace'))
css += read('navigation.css') + read('switcher.css') + read('mfd.adaptive.css')
html = read('touch.html').replace('<!--MFD-->', read('mfd.html')+read('navigation.html')+read('mfd.adaptive.html'))
html = html.replace('/*STYLE*/', css + read('direct-phone.css'))
html = html.replace('<script>/*JS*/</script>', '<script src="/app.js"></script>')
html = html.replace('</main>', '<div hidden id="mfRecovery"><button class="mfPrimary" id="mfRetry">Try again</button><button id="mfForget">Forget this PC</button></div></main>',1)
html = html.replace('<title>', '<link rel="icon" href="/mark.svg"><meta name="robots" content="noindex"><title>')
html = html.replace('<small>Starlemetry / Touch MFD</small>', '<header><img width="42" height="42" src="/mark.svg" alt=""><small>Starlemetry / Touch MFD</small></header>')
js = '\n;\n'.join(read(name+'.js') for name in
    ('action-info', 'mfd.icons', 'mfd.combat', 'switcher', 'flight', 'mfd.adaptive', 'mfd.workspace', 'mfd', 'mfd.poll', 'direct', 'direct-phone'))
assert '<script src="/app.js">' in html and 'id="mfd"' in html
(out/'index.html').write_text(html, encoding='utf8')
generated=set(retained)
for name,content in retained.items():
    (out/name).write_bytes(content)
def asset(kind,data,suffix):
    name=kind+'-'+hashlib.sha256(data).hexdigest()+suffix
    (out/name).write_bytes(data)
    generated.add(name)
    return '/'+name

# Fetch a single public directory only when it becomes visible. Per-location
# thumbnail URLs would reveal what part of the map the player is exploring.
thumbs=json.loads(read('thumbs.json'))
if not all(url.startswith('data:image/webp;base64,') for url in thumbs.values()):
    raise ValueError('Expected embedded WebP thumbnail data')
thumb_path=asset('thumbs',json.dumps(thumbs,separators=(',',':')).encode('ascii'),'.json')
atlas=atlas_script(bundle(),thumb_path).encode('utf8')
path=asset('atlas',atlas,'.js')
# Already-open 0.13 tabs still load the unversioned URL.
(out/'atlas.js').write_bytes(atlas)
if js.count("script.src='/atlas.js'")!=1:raise ValueError('Missing hosted map script reference')
(out/'app.js').write_text(js.replace("script.src='/atlas.js'",f"script.src='{path}'"),encoding='utf8')
for file in out.iterdir():
    if file.name not in generated and re.fullmatch(r'(atlas-[a-f0-9]{64}\.js|thumbs-[a-f0-9]{64}\.json)',file.name):
        file.unlink()
shutil.copyfile(here.parent/'brand'/'Starlemetry.svg', out/'mark.svg')
