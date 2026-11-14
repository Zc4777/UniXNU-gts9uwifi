from pathlib import Path
import json
import re
import urllib.request

workspace=Path(__file__).resolve().parents[1]
out=workspace/'work/sm8550-peers'
source=json.loads((out/'pinned-sheng/source.json').read_text())
for name in ('reports/ipados27-gpu.md','reports/ipados27-touch-frame-gaps.md','package/CpuFreqProbe.cpp'):
    request=urllib.request.Request('https://raw.githubusercontent.com/'+source['repository']+'/'+source['revision']+'/'+name,
        headers={'User-Agent':'UniXNU-source-audit'})
    try:
        with urllib.request.urlopen(request,timeout=25) as response:data=response.read()
        path=out/'pinned-sheng'/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
        print('SOURCE',name,'bytes',len(data))
        for n,line in enumerate(data.decode(errors='replace').splitlines(),1):
            if re.search(r'coheren|direct scan|cpu.*boost|GPU.*60|0\.20 ms|[0-9].*fps|gpu-pool|metal-flow',line,re.I):
                print(n,line[:330])
    except Exception as error:print('UNAVAILABLE',name,error)

for name in ('UniXNU__UniXNU-sheng','MoyuZJ912__UniXNU-aston','markakash__UniXNU-ishtar',
             'matejkoo217__UniXNU-fuxi','RiverKawa271828__UniXNU-m2381','Janit8r__UniXNU-rmx3823-new'):
    path=out/name/'gpu-areas.json'
    if not path.exists():continue
    for area in json.loads(path.read_text()):
        if area.get('id')=='gpu':
            print('GPU_STATUS',name,area.get('status'))
            print('LIMITS',json.dumps(area.get('limits',[]),ensure_ascii=False)[:900])

root=out/'pinned-sheng'
cpu=root/'package/CpuFreqProbe.cpp'
if cpu.exists():
    for n,line in enumerate(cpu.read_text().splitlines(),1):
        if re.search(r'gpu.*boost|boost.*gpu|mode == 4|mode.*4|2 of 4|60 percent|300000|touch',line,re.I):
            print('CPU',n,line[:250])
