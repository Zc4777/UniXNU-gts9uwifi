from pathlib import Path
import urllib.request,json,hashlib,re
C=Path(__file__).resolve().parents[1];R=C/'work/wifi-gpu177';F=R/'firmware';F.mkdir(exist_ok=True)
base='https://git.ti.com/cgit/processor-firmware/ti-linux-firmware/plain/'
commit='6fb33265936075ee1bb5a31786a4fe1b30fdd001'
records=[]
for n in ['amss.bin','m3.bin','board-2.bin','board.bin','regdb.bin']:
    url=base+'ath12k/WCN7850/hw2.0/'+n+'?id='+commit
    try:
        data=urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Codex-firmware-fetch'}),timeout=60).read()
    except Exception as e:print(n,type(e).__name__,str(e)[:80],flush=True);continue
    assert not data[:100].lstrip().lower().startswith((b'<!doctype',b'<html')),n
    (F/n).write_bytes(data);r=dict(name=n,url=url,bytes=len(data),sha256=hashlib.sha256(data).hexdigest());records.append(r);print(r,flush=True)
    if n=='amss.bin':
        tags=[x.decode('ascii','replace') for x in re.findall(rb'[\x20-\x7e]{15,}',data) if b'WLAN.HMT' in x];print('FW_TAGS',tags[:6],flush=True)
(R/'refs/firmware177-manifest.json').write_text(json.dumps(dict(source='TI official linux-firmware mirror',revision=commit,files=records),indent=2))
