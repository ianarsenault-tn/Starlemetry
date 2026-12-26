"""Stage the matching six-page website in a separate preview checkout. Never deploy."""
import argparse
from datetime import date
from html import escape
import json
from pathlib import Path
import re
import subprocess
import sys
from xml.etree import ElementTree

import guide
from guide import ROOT
sys.path.insert(0,str(ROOT/'checks'))
from release_site import (RELEASES, ROUTES, SETUP, VERSION, ZIP, packages, require, validate)


def replace_one(source,pattern,html):
    result,count=re.subn(pattern,lambda m:html,source,flags=re.S)
    require(count==1,'Unexpected site template for '+pattern[:70])
    return result


def refresh_guide(source):
    # Reuse the wording that ships in the app. Never copy embedded screenshot data.
    body=guide.render('USER-GUIDE.md', images=False)
    sections=[
        ('updates','<h2 id="software-updates">Software updates</h2>','<h2 '),
        ('pages','<h3 id="organize-control-pages">Organize control pages</h3>','<h3 '),
        ('exchange','<h3 id="share-or-import-a-layout">Share or import a layout</h3>','<p>For live input,'),
        ('adaptive','<p>Choose <strong>Flight</strong> for adaptive instruments.', '<p>Choose <strong>Star map</strong>')]
    if '<!-- guide:planning -->' in source:
        sections.append(('planning','<h3 id="save-places-and-plan-a-trip">Save places and plan a trip</h3>','<h3 '))
        sections.append(('mining','<h3 id="find-mining-areas">Find mining areas</h3>','<h2 '))
    if '<!-- guide:moments -->' in source:
        sections.append(('moments','<h3 id="bookmark-and-review-a-flight">Bookmark and review a flight</h3>','<p><strong>Gaps</strong>'))
        sections.append(('warnings','<h3 id="choose-flight-warnings">Choose flight warnings</h3>','<h2 '))
    if '<!-- guide:backup -->' in source:
        sections.append(('setup','<h2 id="set-up-your-first-flight">Set up your first flight</h2>','<h2 '))
        sections.append(('backup','<h2 id="back-up-and-restore-settings">Back up and restore settings</h2>','<h2 '))
    for key,start,end in sections:
        i=body.index(start)+(0 if key=='adaptive' else len(start))
        content=body[i:body.index(end,i)].strip()
        require(content and 'data:image' not in content, 'Review the '+key+' section of the guide')
        first,last='<!-- guide:'+key+' -->','<!-- /guide:'+key+' -->'
        block='\n        '.join([first,*content.splitlines(),last])
        source=replace_one(source,first+'.*?'+last,block)
    # Keep phone captures at reading size on wide displays. The guide has a
    # dedicated portrait class and the full-resolution capture is still linked.
    def size_example(match):
        markup=match[0]
        size=re.search(r'<img\b[^>]*width="(\d+)"[^>]*height="(\d+)"',markup)
        if size and int(size[1])<int(size[2]):
            return markup.replace('class="example"','class="example portrait"',1)
        return markup
    return re.sub(r'<figure class="example">.*?</figure>',size_example,source,flags=re.S)


def notes(data,version,published,shots,manual):
    name,heading=escape(version),escape(data['title'])
    time=(f'<time datetime="{published.isoformat()}">{published.day} {published:%b %Y}</time>'
          if published else '<span data-release-preview>Unpublished preview</span>')
    changes='\n        '.join(f'<p><strong>{escape(title)}.</strong> {escape(text)}</p>' for title,text in data['changes'])
    require(changes and data['upgrade'] and heading,'Write the changes and upgrade advice for this version')
    index=next(i for i,s in enumerate(shots) if s[0]==data['image'])
    shot=shots[index]
    img='/media/'+shot[0]+'.'+(shot[4] if len(shot)>4 else 'jpg')+'?v=v'+version
    links=[]
    for label,anchor in data['links']:
        require(re.fullmatch('[a-z0-9-]+',anchor) and f'id="{anchor}"' in manual,'Unknown topic '+anchor)
        links.append(f'<a href="/guide/#{anchor}">{escape(label)}</a>')
    return f"""<article data-tag="v{name}" aria-labelledby="patch-title">
    <div class="patch-meta">
      <h2 id="patch-title">Version {name}</h2>
      {time}
      <a href="{RELEASES}tag/v{name}">GitHub release</a>
    </div>
    <div class="patch-body">
      <div class="changes">
        <h3>{heading}</h3>
        {changes}
      </div>
      <div class="map-preview">
        <button type="button" data-enlarge="{index}" aria-haspopup="dialog" aria-label="Enlarge {escape(shot[1])}"><img src="{img}" loading="lazy" alt="{escape(shot[2])}"></button>
        <p>{escape(data['caption'])}</p>
        {' &middot; '.join(links)}
      </div>
    </div>
    <details class="upgrade">
      <summary>How to update to {name}</summary>
      <p>{escape(data['upgrade'])}</p>
      <p><a href="{RELEASES}download/v{name}/{SETUP}">Download Windows setup</a> &middot; <a href="/guide/#update-or-uninstall">Update instructions</a></p>
    </details>
  </article>"""


def history(source,article,version,old):
    match=re.search(r'<article data-tag="v([^"]+)".*?</article>',source,re.S)
    require(match and match[1]==old,'Check the current patch notes before staging')
    # A skipped development preview is replaced, never presented as a release.
    if version!=old and 'data-release-preview' not in match[0]:
        previous=match[0].replace('"patch-title"','"patch-title-'+old.replace('.','-')+'"')
        title=escape(re.sub('<[^>]+>','',re.search(r'<h3>(.*?)</h3>',previous)[1]))
        article+=f'\n  <details class="previous-patch">\n    <summary>Version {old} &middot; {title}</summary>\n  {previous}\n  </details>'
    return source[:match.start()]+article+source[match.end():]


def refresh_directory(files):
    # Read the same resolved entries as the app, including parent and duplicate rules.
    # Only current pages change. Counts in historical patch notes belong to that release.
    from map_inventory import coverage
    counts=coverage()
    guide=files['/guide/']
    summary=('<strong>{sites} sites</strong> across {bodies} bodies. <strong>{mapped}</strong> have '
             'approximate positions. The remaining {unplaced} are <strong>Area only</strong>.').format(
                 **counts,unplaced=counts['sites']-counts['mapped'])
    guide=replace_one(guide,r'<strong>\d+ sites</strong> across \d+ bodies\. <strong>\d+</strong> have '
                            r'approximate positions\. The remaining \d+ are <strong>Area only</strong>\.',summary)
    files['/guide/']=replace_one(guide,r'The directory covers \d+ facilities across \d+ stations\.',
                                 'The directory covers {facilities} facilities across {stations} stations.'.format(**counts))
    files['/features/']=replace_one(files['/features/'],r'floor and services for \d+ destinations at Levski',
                                    'floor and services for {levski} destinations at Levski'.format(**counts))
    words='zero one two three four five six seven eight nine'.split()
    n=counts['belts']
    mining='{materials} materials across {worlds} worlds and '.format(**counts)+(words[n] if n<len(words) else str(n))+' belts'
    require(mining in files['/guide/'],'Refresh the mining coverage in docs/USER-GUIDE.md')
    files['/features/']=replace_one(files['/features/'],r'\d+ materials across \d+ worlds and \w+ belts',mining)


def compile_pages(site,version,assets,data,published):
    paths={r:site/r.lstrip('/')/'index.html' for r in ROUTES}
    paths['/site.js']=site/'site.js'
    files={k:p.read_text('utf-8-sig') for k,p in paths.items()}
    js=files['/site.js']
    old=re.search(r"const bundled='v("+VERSION+r")'",js)[1]
    require(tuple(map(int,old.split('.')))<=tuple(map(int,version.split('.'))),'Refusing a version rollback')
    shots=json.loads(re.search(r'const shots=(\[.*?\]);',js,re.S)[1])
    for shot in shots:
        image=shot[0]+'.'+(shot[4] if len(shot)>4 else 'jpg')
        require((site/'media'/image).is_file(),'Missing gallery image '+image)
    files['/site.js']=replace_one(js,"const bundled='v"+re.escape(old)+"'","const bundled='v"+version+"'")
    files['/guide/']=refresh_guide(files['/guide/'])
    refresh_directory(files)
    article=notes(data,version,published,shots,files['/guide/'])
    for route in ROUTES:
        src=files[route]
        if route=='/patch-notes/':
            src=history(src,article,version,old)
            # Leave all previous notes, dates, asset versions and URLs unchanged.
            i=src.index('<article ')
            j=src.rindex('</article>')+len('</article>')
            src=src[:i].replace(old,version)+src[i:j]+src[j:].replace(old,version)
        else:
            # Change only current-version labels, cache keys and release URLs.
            src=re.sub(r'((?:Version |Starlemetry |guide-version">|shows |<strong>|[?&]v=v?|/v))'+
                       re.escape(old)+r'(?![0-9.][0-9])',lambda m:m[1]+version,src)
        for key,asset in [('size',SETUP),('zip-size',ZIP)]:
            src=re.sub('data-'+key+r'>\d+ MiB<',f'data-{key}>{int(assets[asset]/1048576+.5)} MiB<',src)
        files[route]=re.sub(r'data-count>01 / \d+<',f'data-count>01 / {len(shots)}<',src)
    validate(files.__getitem__,version,assets,preview=not published)
    return {paths[k]:v for k,v in files.items()}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site',type=Path,required=True,help='Isolated Pages checkout with the release template')
    parser.add_argument('--date',type=date.fromisoformat,help='Approved publication date, YYYY-MM-DD. Omit for a preview.')
    parser.add_argument('--package-dir',type=Path,help='Local candidate directory with packages and checksums')
    args=parser.parse_args()
    site=args.site.resolve()
    branch=subprocess.check_output(['git','-C',site,'branch','--show-current'],text=True).strip()
    require(branch and branch not in ('gh-pages','main','master') and
            (site/'CNAME').read_text().strip()=='starlemetry.com','Use a separate Pages preview branch')
    version=ElementTree.parse(ROOT/'bridge/Starlemetry.csproj').findtext('PropertyGroup/Version')
    require(re.fullmatch(VERSION,version),'Expected a numbered release')
    data=json.loads((ROOT/'docs/releases'/f'{version}.json').read_text('utf8'))
    output=compile_pages(site,version,packages(args.package_dir or ROOT/'dist'/version),data,args.date)
    require(all(path.resolve().is_relative_to(site) for path in output),'Refusing output outside preview')
    for path,text in output.items():
        path.write_bytes(text.encode('utf8'))
    print('Staged locally in',site,'for',args.date or 'review only')


if __name__=='__main__':
    main()
