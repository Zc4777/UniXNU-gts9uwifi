from pathlib import Path
import hashlib
import json
import re
import subprocess
import tomllib
import urllib.request

workspace=Path(__file__).resolve().parents[1]
out=workspace/'work/sm8550-peers'
reports=json.loads((out/'audit.json').read_text())
for report in reports:
    repo=report['repository'];base=out/repo.replace('/','__')
    file=base/'package/GpuPowerProbe.cpp'
    if file.exists():
        data=file.read_bytes();text=data.decode()
        print('CODE',repo,'bytes',len(data),'sha',hashlib.sha256(data).hexdigest()[:16],
            'coherenceProbe',bool(re.search(r'void coherenceProbe\(',text)),
            'pool',bool(re.search(r'NativeAdrenoPool(Register|Add)|gpu-pool',text)))
    record=base/'porting.toml'
    if record.exists():
        try:
            records=tomllib.loads(record.read_text()).get('area',[])
        except Exception as error:
            print('RECORD ERROR',repo,str(error));continue
        selected=[r for r in records if r.get('id') in ('gpu','display','memory-dma','memory')]
        (base/'gpu-areas.json').write_text(json.dumps(selected,ensure_ascii=False,indent=2))
        for area in selected:
            print('AREA',repo,area.get('id'),area.get('status'))
            for finding in area.get('findings',[]):
                if re.search(r'coheren|gpu-pool|direct|fence|cache|preempt|frame|[0-9].*ms',finding,re.I):
                    print(' FIND',finding[:600])
            for evidence in area.get('evidence',[]):
                result=evidence.get('result','')
                if re.search(r'coheren|H d|W d|fps|[0-9].*ms|preempt|frame',result,re.I):
                    print(' EVIDENCE',json.dumps(evidence,ensure_ascii=False)[:750])

repo='UniXNU/UniXNU-sheng'
head=subprocess.check_output(['git','ls-remote','https://github.com/'+repo+'.git','HEAD'],text=True).split()[0]
pin=out/'pinned-sheng';pin.mkdir(exist_ok=True)
for name in ('package/GpuPowerProbe.cpp','porting.toml','board.toml'):
    url='https://raw.githubusercontent.com/'+repo+'/'+head+'/'+name
    request=urllib.request.Request(url,headers={'User-Agent':'UniXNU-source-audit'})
    with urllib.request.urlopen(request,timeout=25) as response:data=response.read()
    target=pin/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
(pin/'source.json').write_text(json.dumps({'repository':repo,'revision':head},indent=2))
print('PINNED',head,flush=True)
