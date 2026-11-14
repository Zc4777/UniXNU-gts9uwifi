from pathlib import Path
import json, urllib.request
R=Path(__file__).resolve().parent/'audio-refs173'
def get(url):
    req=urllib.request.Request(url,headers={'User-Agent':'Codex-audio-debug'})
    return urllib.request.urlopen(req,timeout=30).read()
repo='linux-msm/audioreach-topology'
data=json.loads(get('https://api.github.com/repos/'+repo+'/git/trees/main?recursive=1'))
(R/'topology-tree.json').write_text(json.dumps(data))
paths=[i['path'] for i in data['tree'] if i['type']=='blob' and any(s in i['path'].lower() for s in ['sm8550','samsung','i2s','token'])]
print('\n'.join(paths))
for p in paths:
    if any(s in p.lower() for s in ['sm8550','samsung','subgraph-device-i2s','token']):
        b=get('https://raw.githubusercontent.com/'+repo+'/main/'+p)
        target=R/'topology'/p;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(b)
        print(p, len(b))
