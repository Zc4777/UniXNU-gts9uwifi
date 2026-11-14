from pathlib import Path
import urllib.request,json,hashlib
C=Path(__file__).resolve().parents[1];R=C/'work/fix175';R.mkdir(exist_ok=True)
for n in ['refs','sources','tests','kernel','metadata','backups']:(R/n).mkdir(exist_ok=True)
headers={'User-Agent':'Codex-local-source-audit'}
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=45) as f:return f.read()
repo='agcarbajo/ubuntu-galaxy-tab-s9-ultra'
head=json.loads(get('https://api.github.com/repos/'+repo+'/commits/main'))['sha']
tree=json.loads(get('https://api.github.com/repos/'+repo+'/git/trees/'+head+'?recursive=1'))
(R/'refs/ubuntu-tree.json').write_text(json.dumps(tree))
paths=[x['path'] for x in tree['tree'] if x['type']=='blob']
relevant=[p for p in paths if any(t in p.lower() for t in ['wifi','wlan','ath12','wcn785','sm5714','hardware-status','upstream','sm5440'])]
print('UBUNTU_REV',head);print('\n'.join(relevant))
selected=[p for p in relevant if not p.endswith(('.bin','.xz','.zst','.png','.pdf','.zip','.deb'))]
selected+=['README.md','AGENTS.md','kernel/AGENTS.md','kernel/drivers/AGENTS.md','kernel/patches/AGENTS.md']
records=[]
for p in dict.fromkeys(selected):
    if p not in paths:continue
    data=get('https://raw.githubusercontent.com/'+repo+'/'+head+'/'+p)
    dest=R/'refs/ubuntu'/p;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
    records.append(dict(path=p,sha256=hashlib.sha256(data).hexdigest()))
(R/'refs/revisions.json').write_text(json.dumps(dict(ubuntu=head,files=records),indent=2))
print('FETCHED',len(records))
