"""Read-only comparison of public UniXNU SM8550 device sources."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib
import json
import re
import tomllib
import urllib.error
import urllib.request

workspace = Path(__file__).resolve().parents[1]
out = workspace / 'work/sm8550-peers'
out.mkdir(exist_ok=True)

def get(url):
    request = urllib.request.Request(url,headers={'User-Agent':'UniXNU-SM8550-source-audit','Accept':'application/vnd.github+json'})
    with urllib.request.urlopen(request,timeout=25) as response:
        return response.read(8*1024*1024)

registry = get('https://raw.githubusercontent.com/UniXNU/UniXNU/main/devices.toml')
(out / 'devices.toml').write_bytes(registry)
devices = tomllib.loads(registry.decode()).get('device',[])
rows = [r for r in devices if str(r.get('soc','')).upper()=='SM8550']
(out / 'sm8550-registry.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
for row in rows:
    print(json.dumps({k:row.get(k) for k in ('name','repository','summary','record_state')},ensure_ascii=False),flush=True)

selected = ['UniXNU/UniXNU-sheng','MoyuZJ912/UniXNU-aston','markakash/UniXNU-ishtar',
    'matejkoo217/UniXNU-fuxi','UNIXNU-FUXI/unixnu-fuxi','mansar1337/UniXNU-vermeer',
    'RiverKawa271828/UniXNU-m2381','Janit8r/UniXNU-rmx3823-new',
    '111027866/UniXNU-sheng','16Crow/UniXNU-sheng','4545189wj/unixnu-sheng']
for row in rows:
    if row.get('name') in ('phy120','pje110','nx729j','gts9u','sheng-macos') and row.get('repository') not in selected:
        selected.append(row['repository'])

def audit(repo):
    base = out / repo.replace('/','__')
    base.mkdir(exist_ok=True)
    report = {'repository':repo,'files':{},'errors':[]}
    try:
        tree = json.loads(get('https://api.github.com/repos/'+repo+'/git/trees/HEAD?recursive=1'))
        (base / 'tree.json').write_text(json.dumps(tree))
        report['head']=tree['sha']
        paths = [r['path'] for r in tree.get('tree',[]) if r.get('type')=='blob']
        candidates = [p for p in paths if p in ('README.md','porting.toml','board.toml','unixnu.lock') or
            re.search(r'(^|/)(GpuPowerProbe\.cpp|.*[Gg]pu.*\.(cpp|h)|.*[Gg][Oo][Pp].*\.cpp|.*[Pp]erf.*\.md|.*[Gg]pu.*\.md|.*[Cc]oheren.*\.(cpp|md))$',p)]
        # Source candidates first, bounded so a repository cannot turn the audit
        # into a crawl of generated object trees or unrelated vendored sources.
        candidates = sorted(candidates,key=lambda p:(p!='porting.toml',p!='README.md','GpuPowerProbe.cpp' not in p,len(p)))[:14]
        for name in candidates:
            try:
                data=get('https://raw.githubusercontent.com/'+repo+'/'+tree['sha']+'/'+name)
                target=(base / name).resolve()
                if not target.is_relative_to(base.resolve()):
                    raise ValueError('path outside audit directory')
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(data)
                text=data.decode('utf-8',errors='replace')
                matches=[]
                for line_number,line in enumerate(text.splitlines(),1):
                    if re.search(r'io_coherent|coherenceProbe|walk_coherent|gpu-pool|gpu-preempt|gpu-dcvs|gpu-prime|gpu-direct|NativeAdrenoPool|shader.*cache|Metal.*(working|pending|validated)|GPU.*(working|pending|validated)',line,re.I):
                        matches.append({'line':line_number,'text':line[:230]})
                report['files'][name]={'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'matches':matches[:40]}
            except Exception as error:
                report['errors'].append(name+': '+str(error))
    except Exception as error:
        report['errors'].append(str(error))
        # Raw public content remains accessible when the shared unauthenticated
        # GitHub API budget is exhausted. Read known source paths without API.
        for name in ('README.md','porting.toml','board.toml','package/GpuPowerProbe.cpp','package/GpuCoherenceProbe.cpp'):
            try:
                data=get('https://raw.githubusercontent.com/'+repo+'/HEAD/'+name)
                target=base/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
                text=data.decode('utf-8',errors='replace')
                matches=[{'line':n,'text':line[:230]} for n,line in enumerate(text.splitlines(),1)
                    if re.search(r'io_coherent|coherenceProbe|walk_coherent|gpu-pool|gpu-preempt|gpu-dcvs|gpu-prime|gpu-direct|NativeAdrenoPool|shader.*cache|Metal.*(working|pending|validated)|GPU.*(working|pending|validated)',line,re.I)]
                report['files'][name]={'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'matches':matches[:40]}
            except Exception as error:
                report['errors'].append(name+': '+str(error))
    (base / 'audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
    return report

with ThreadPoolExecutor(max_workers=4) as pool:
    reports=list(pool.map(audit,selected))
(out / 'audit.json').write_text(json.dumps(reports,ensure_ascii=False,indent=2))
for report in reports:
    print('PEER',report['repository'],report.get('head','?'),'files',len(report['files']),'errors',report['errors'][:2],flush=True)
