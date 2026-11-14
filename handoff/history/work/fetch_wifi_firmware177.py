from pathlib import Path
import urllib.request,json,hashlib
C=Path(__file__).resolve().parents[1];R=C/'work/wifi-gpu177';F=R/'refs/firmware';F.mkdir(exist_ok=True)
def get(url):return urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Codex-firmware-audit'}),timeout=60).read()
repo='kvalo/ath11k-firmware'
info=json.loads(get('https://api.github.com/repos/'+repo));branch=info['default_branch'];rev=json.loads(get('https://api.github.com/repos/'+repo+'/commits/'+branch))['sha']
tree=json.loads(get('https://api.github.com/repos/'+repo+'/git/trees/'+rev+'?recursive=1'));paths=[x['path'] for x in tree['tree'] if x['type']=='blob' and 'WCN7850/hw2.0' in x['path']]
(F/'tree.json').write_text(json.dumps(dict(repo=repo,revision=rev,paths=paths),indent=2))
print(repo,rev);print('\n'.join(paths),flush=True)
