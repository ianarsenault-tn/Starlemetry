"""Generate the HTTPS client from the same MFD sources embedded in the PC."""
from pathlib import Path
import shutil
import sys

here = Path(__file__).resolve().parent
studio = here.parent / 'studio'
sys.path.insert(0,str(studio))
from build_live import atlas_script,bundle
out = here / 'public'
out.mkdir(exist_ok=True)

def read(name):
    return (studio / name).read_text(encoding='utf8')

css = ''.join(read('mfd'+part+'.css') for part in ('', '.combat', '.icons', '.display'))
css += read('navigation.css') + read('switcher.css')
html = read('touch.html').replace('<!--MFD-->', read('mfd.html')+read('navigation.html'))
html = html.replace('/*STYLE*/', css + read('direct-phone.css'))
html = html.replace('<script>/*JS*/</script>', '<script src="/app.js"></script>')
html = html.replace('<title>', '<link rel="icon" href="/mark.svg"><meta name="robots" content="noindex"><title>')
html = html.replace('<small>Starlemetry / Touch MFD</small>', '<header><img width="42" height="42" src="/mark.svg" alt=""><small>Starlemetry / Touch MFD</small></header>')
js = '\n;\n'.join(read(name+'.js') for name in
    ('action-info', 'mfd.icons', 'mfd.combat', 'switcher', 'mfd', 'direct', 'direct-phone'))
assert '<script src="/app.js">' in html and 'id="mfd"' in html
(out/'index.html').write_text(html, encoding='utf8')
(out/'app.js').write_text(js, encoding='utf8')
(out/'atlas.js').write_text(atlas_script(bundle()), encoding='utf8')
shutil.copyfile(here.parent/'brand'/'Starlemetry.svg', out/'mark.svg')
