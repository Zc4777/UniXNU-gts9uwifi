from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess,sys,json
C=Path(__file__).resolve().parents[1];R=C/'work/audio-path-v173'
B=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-11/f-tab-s9-ultra-wifi');O=B.parent.parent/'2026-11-12/f-tab-s9-ultra-wifi'
base=(B/'work/test-clock112-arm64.py').read_text().split('state={};writes=[];reads=[]',1)[0]
base=base.replace("B=Path(__file__).resolve().parent.parent;R=B/'work/gpu-process-render-v112'",f'B=Path({str(B)!r});R=Path({str(R)!r})')
basepath=C/'work/arm64_base173.py';basepath.write_text(base)
jobs=[]
for name in ['battery','refresh','dcvs','fence','desktop-ring','cache','trust','panel','installer','audio','firmware']:
    p=O/f'work/test-{name}172-arm64.py'
    if not p.exists():p=B/f'work/test-{name}172-arm64.py'
    s=p.read_text().replace('C=Path(__file__).resolve().parents[1]',f'C=Path({str(O)!r})')
    s=s.replace("(B/'work/test-clock112-arm64.py').read_text()",f'Path({str(basepath)!r}).read_text()')
    if name=='firmware':
        s="from pathlib import Path\nimport struct,json,hashlib\nC=Path("+repr(str(O))+')\n'+base+s[s.index('emu.mem_map(0x200000,'):]
    s=s.replace('172-arm64.json','173-arm64.json').replace('audio172-arm64.json','audio173-arm64.json')
    target=C/f'work/test-{name}173-arm64.py';target.write_text(s);jobs.append(target)
def run(p):
    r=subprocess.run([sys.executable,str(p)],capture_output=True,text=True)
    print(p.name,r.returncode,r.stdout,r.stderr,flush=True)
    return dict(test=p.name,exit=r.returncode,stdout=r.stdout,stderr=r.stderr)
with ThreadPoolExecutor(max_workers=3) as pool:results=list(pool.map(run,jobs))
(R/'tests/final-arm64-tests173.json').write_text(json.dumps(results,indent=2))
assert all(r['exit']==0 for r in results)
print('PASS173 final packed ARM6411 regression groups')
