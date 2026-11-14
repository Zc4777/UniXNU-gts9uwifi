from pathlib import Path
import urllib.request,json,hashlib
C=Path(__file__).resolve().parents[1];R=C/'work/fix175/refs';hdr={'User-Agent':'Codex-source-audit'}
def get(url):return urllib.request.urlopen(urllib.request.Request(url,headers=hdr),timeout=40).read()
sources={
 'UniXNU/UniXNU':['docs/porting/network.md','docs/drivers/ath12k-wifi.md','docs/porting/platform.md'],
 'UniXNU/Ath12kWifi':['README.md','AGENTS.md','include/nw_abi.h','src/nw_wifi.c'],
 'UniXNU/UniXNU-sheng':['package/WifiProbe.cpp','package/WifiNet.cpp','scripts/build-ath12k-wifi.py','proprietary-files.txt'],
 'torvalds/linux':['drivers/power/sequencing/pwrseq-qcom-wcn.c','drivers/net/wireless/ath/ath12k/pci.c'],
}
records=[]
for repo,paths in sources.items():
    rev=json.loads(get('https://api.github.com/repos/'+repo+'/commits/HEAD'))['sha']
    print(repo,rev,flush=True)
    for path in paths:
        try:data=get('https://raw.githubusercontent.com/'+repo+'/'+rev+'/'+path)
        except urllib.error.HTTPError as e:
            print('skip',path,e.code,flush=True);continue
        p=R/repo.replace('/','__')/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
        records.append(dict(repo=repo,revision=rev,path=path,sha256=hashlib.sha256(data).hexdigest()))
(R/'wifi-upstream-revisions.json').write_text(json.dumps(records,indent=2))
print('wifi upstream files',len(records),flush=True)
