"""Render the three player guides as one self-contained, offline help page."""
import base64
from html import escape
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
DOCS=ROOT/'docs'
GUIDES=['INSTALL','USER-GUIDE','FEATURES']

def data(file,mime):
    return 'data:image/'+mime+';base64,'+base64.b64encode(file.read_bytes()).decode('ascii')

def inline(line):
    line=escape(line)
    line=re.sub(r'\*\*([^*]+)\*\*',r'<strong>\1</strong>',line)
    line=re.sub(r'\x60([^\x60]+)\x60',r'<code>\1</code>',line)
    line=re.sub(r'\[([^\]]+)\]\((#[a-z0-9-]+)\)',r'<a href="\2">\1</a>',line)
    return re.sub(r'\[([^\]]+)\]\((https://[^)]+)\)',r'<a href="\2" rel="noreferrer" target="_blank">\1</a>',line)

def render(file, *, images=True):
    # Only the small Markdown subset used by the bundled guides is needed.
    parts=[]
    listing=None
    for line in (DOCS/file).read_text('utf8').splitlines()+['']:
        kind='ul' if line.startswith('- ') else 'ol' if re.match(r'\d+\. ',line) else None
        if listing!=kind:
            if listing:parts.append('</'+listing+'>')
            if kind:parts.append('<'+kind+'>')
            listing=kind
        if not line:continue
        if kind:
            parts.append('<li>'+inline(line.split(' ',1)[1])+'</li>')
        elif line.startswith('#'):
            prefix,title=line.split(' ',1)
            tag='h'+str(len(prefix))
            anchor=re.sub('[^a-z0-9]+','-',title.lower()).strip('-')
            parts.append(f'<{tag} id="{anchor}">{inline(title)}</{tag}>')
        elif line.startswith('!['):
            if not images:continue
            text,path=re.fullmatch(r'!\[(.+)\]\((screenshots/[\w-]+\.(?:jpg|png))\)',line).groups()
            parts.append('<img alt="'+escape(text)+'" src="'+data(DOCS/path,'png' if path.endswith('.png') else 'jpeg')+'">')
        else:
            parts.append('<p>'+inline(line)+'</p>')
    return '\n'.join(parts)

def build(destination=ROOT/'START HERE.html'):
    from xml.etree import ElementTree
    version=ElementTree.parse(ROOT/'bridge/Starlemetry.csproj').findtext('PropertyGroup/Version')
    template=(ROOT/'tools/guide.html').read_text('utf8')
    template=template.replace('<head>',f'<head>\n<meta name="starlemetry-version" content="{version}">')
    body='\n'.join(render(name+'.md') for name in GUIDES)
    logo=data(ROOT/'brand/Starlemetry-horizontal.svg','svg+xml')
    template=template.replace('GUIDE_ICON',data(ROOT/'brand/Starlemetry-app.svg','svg+xml'))
    destination.write_text(template.replace('<!--GUIDES-->',body).replace('LOGO_URL',logo),encoding='utf8')

if __name__=='__main__':build()
