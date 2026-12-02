"""Inline the pinned Lucide assets and an original KernelSwarm vector mark.

Install dependency with npm --ignore-scripts; no external icon CDN at runtime.
"""
import hashlib
import json
import re
import shutil
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
WEB=ROOT/'src/kernelswarm/web'
SOURCE=ROOT/'.build/frontend-icons/node_modules/lucide-static'
NAMES=['blocks','chart-no-axes-combined','folder-search','book-open','check','triangle-alert','user-round','workflow','cpu']
MARK='''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 76 60" fill="none" role="img" aria-label="KernelSwarm 蜂群轨道标志">
<g stroke="currentColor" stroke-width="2" stroke-linejoin="miter">
<path d="M31 5 48 15v20L31 45 14 35V15Z"/>
<path d="m31 17 7 4v9l-7 4-7-4v-9Z"/>
<path d="m48 29 12 7v14l-12 7-12-7v-8M14 28 4 22V10L14 4l11 6"/>
</g>
<path d="M6 51C25 49 50 30 69 9" stroke="currentColor" stroke-width="2.6"/>
<path d="m60 11 11-5-4 12" fill="currentColor"/>
</svg>'''


def main():
    package=json.loads((SOURCE/'package.json').read_text('utf-8'))
    assert package['version']=='1.81.0'
    icons={}
    for name in NAMES:
        source=(SOURCE/'icons'/f'{name}.svg').read_text('utf-8')
        svg=source[source.index('<svg'):].strip()
        svg=re.sub(r'\s+class="[^"]*"','',svg)
        svg=re.sub(r'\s+',' ',svg)
        icons[name]=svg
    p=WEB/'app.js';js=p.read_text('utf-8')
    if '/* Lucide registry end */' in js:
        js=js.split('/* Lucide registry end */',1)[1].lstrip()
    registry='/* Lucide Static 1.81.0, ISC. License: vendor/lucide/LICENSE */\n'
    registry+='const ICONS='+json.dumps(icons,ensure_ascii=False,separators=(',',':'))+';\n'
    registry+='function icon(name){return (ICONS[name]||ICONS.cpu).replace("<svg",\'<svg class="ui-icon" aria-hidden="true" focusable="false"\');}\n/* Lucide registry end */\n'
    js=js.replace("${status==='done'?'✓':status==='failed'?'!':String(i+1).padStart(2,'0')}","${status==='done'?icon('check'):status==='failed'?icon('triangle-alert'):String(i+1).padStart(2,'0')}")
    js=js.replace("${e.role==='指挥官'?'人':e.role==='Leader'?'L':'✧'}","${icon(e.role==='指挥官'?'user-round':e.role==='Leader'?'workflow':'cpu')}")
    p.write_text(registry+js,'utf-8')
    p=WEB/'index.html';html=p.read_text('utf-8')
    mark=re.sub(r' role="img" aria-label="[^"]+"',' aria-hidden="true" focusable="false"',MARK)
    html=re.sub(r'<span class="mark" aria-hidden="true">[\s\S]*?</span>','<span class="mark" aria-hidden="true">'+mark+'</span>',html,count=1)
    navs=iter(['blocks','chart-no-axes-combined','folder-search','book-open'])
    html=re.sub(r'<span class="nav-icon" aria-hidden="true">[\s\S]*?</span>',lambda m:'<span class="nav-icon" aria-hidden="true">'+icons[next(navs)]+'</span>',html)
    html=html.replace('<span>◌</span>','<span class="empty-symbol" aria-hidden="true">'+icons['workflow']+'</span>')
    p.write_text(html,'utf-8')
    vendor=WEB/'vendor/lucide';vendor.mkdir(parents=True,exist_ok=True)
    shutil.copy2(SOURCE/'LICENSE',vendor/'LICENSE')
    evidence=ROOT/'.hallmark';evidence.mkdir(exist_ok=True)
    (evidence/'kernelswarm-mark.svg').write_text(MARK,'utf-8')
    (evidence/'icon-sources.json').write_text(json.dumps({'library':'lucide-static','version':package['version'],'license':'ISC','icons':NAMES,'offline_inline':True,'files':{n:hashlib.sha256((SOURCE/'icons'/f'{n}.svg').read_bytes()).hexdigest() for n in NAMES},'mark':'original KernelSwarm artwork; three linked cells and an orbit'},ensure_ascii=False,indent=2),'utf-8')
    print('Embedded 9 Lucide icons and the original KernelSwarm mark')


if __name__=='__main__':main()
