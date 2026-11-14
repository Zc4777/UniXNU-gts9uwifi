from pathlib import Path
import hashlib,json,shutil,re,urllib.request
C=Path(__file__).resolve().parents[1];R=C/'work/wifi-gpu177';R.mkdir(exist_ok=True);H=Path.home()/'unixnu-work';D=H/'UniXNU-gts9uwifi';P=D/'package'
for n in ['backups','sources','tests','refs','kernel','metadata']:(R/n).mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if not (R/'baseline.json').exists():
    inv={str(p.relative_to(D)):sha(p) for folder in ['package','scripts','configs'] for p in (D/folder).rglob('*') if p.is_file()}
    for n in ['board.toml','feeds.toml','proprietary-files.txt']:inv[n]=sha(D/n)
    (R/'baseline.json').write_text(json.dumps(dict(base=176,files=inv),indent=2))
    for n in ['package/GtsGmuStartup74.cpp','package/GtsGmuPreflight74.h','package/GtsGmuFirmware74.h','package/WifiProbe.cpp','scripts/build-gts-legacy-display.py','scripts/build-gts-gmu-context72.py']:
        p=R/'backups'/n;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(D/n,p)
    for n in ['payload.img','checks.json']:shutil.copyfile(C/'work/wifi176/metadata'/n,R/'metadata'/n)
hdr=(P/'GtsGmuFirmware74.h').read_text();fw=bytes(int(x,16) for x in re.findall(r'0x([0-9a-fA-F]+)',hdr.split('gtsGmuFirmware74[]={',1)[1].split('};',1)[0]));digest=hashlib.sha256(fw).hexdigest();assert len(fw)==66844 and digest=='1a2a419c39046d3141fc5fed5aa7f971de2db40cc7a1d89693c3e26fad64dd98'
text='// Exact Samsung GMU; encoded canonical data isolated as in the proven SQE87 source.\n#include <stdint.h>\nstatic constexpr size_t GtsGmuBytes177=66844;\nstatic const char gtsGmuHex177[] __attribute__((section("__DATA,__gts_gmu177"),aligned(4096),used))=\n'
text+='\n'.join('"'+fw.hex()[i:i+128]+'"' for i in range(0,len(fw)*2,128))+';\n'
text+='static const uint8_t gtsGmuDigest177[32] __attribute__((section("__DATA,__gts_gmu177"),used))={'+','.join('0x'+digest[i:i+2] for i in range(0,64,2))+'};\n'
(P/'GtsGmuFirmware177.h').write_text(text)
p=P/'GtsGmuPreflight74.h';s=p.read_text().replace('#include "GtsGmuFirmware74.h"','#include "GtsGmuFirmware177.h"').replace('sizeof(gtsGmuFirmware74)','GtsGmuBytes177').replace('gtsGmuExpectedSha74','gtsGmuDigest177');p.write_text(s)
p=P/'GtsGmuStartup74.cpp';s=p.read_text().replace('#include "GtsGmuValidated76.h"','#include "GtsGmuValidated76.h"\n#include "GtsGpuFirmware86.h"')
s=s.replace('static const GtsGmuValidated76 gtsValidated76={gtsGmuFirmware74,sizeof(gtsGmuFirmware74),gtsPrepared74.blocks,15};','static GtsGmuValidated76 gtsValidated76={nullptr,GtsGmuBytes177,gtsPrepared74.blocks,15};\nstatic uint8_t *gtsGmuOwned177;')
s=s.replace(' unsigned status=gtsPrepare74(&inputs,gtsGmuFirmware74,sizeof(gtsGmuFirmware74),&gtsPrepared74);', ''' gtsGmuOwned177=static_cast<uint8_t *>(IOMallocData(GtsGmuBytes177));
 if(!gtsGmuOwned177){kprintf("GTSGMU177 refused=allocation\\n");return;}
 GtsGpuFirmwareResult86 decoded={};
 unsigned decode=gts_gpu_decode86(gtsGmuHex177,sizeof(gtsGmuHex177)-1,GtsGmuBytes177,gtsGmuDigest177,gtsGmuOwned177,GtsGmuBytes177,&decoded);
 kprintf("GTSGMU177 decode=%u verified=%u bytes=%llu bad-char=%llu pair=%x source=%p owned=%p sha=%02x%02x%02x%02x\\n",decode,decoded.verified,(uint64_t)decoded.decoded,(uint64_t)decoded.bad_character,decoded.observed_pair,gtsGmuHex177,gtsGmuOwned177,decoded.digest[0],decoded.digest[1],decoded.digest[2],decoded.digest[3]);
 if(decode || !decoded.verified)return;
 gtsValidated76.firmware=gtsGmuOwned177;
 unsigned status=gtsPrepare74(&inputs,gtsGmuOwned177,GtsGmuBytes177,&gtsPrepared74);''')
s=s.replace('sizeof(gtsGmuFirmware74)','GtsGmuBytes177');assert 'gtsGmuFirmware74' not in s;p.write_text(s)
def get(url):return urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Codex-port-source'}),timeout=45).read()
repo='agcarbajo/ubuntu-galaxy-tab-s9-ultra';rev='ab3240123ce64f9be08f5e225cd27f53835d0589'
for n in ['scripts/stage-release-firmware.py','scripts/build-kernel.sh','scripts/build-rootfs.sh','docs/development-notes.md']:
    try:data=get('https://raw.githubusercontent.com/'+repo+'/'+rev+'/'+n)
    except urllib.error.HTTPError:continue
    p=R/'refs/ubuntu'/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
repo='UniXNU/UniXNU-sheng';rev='1108068537d5396edb2c63b2f8c6f5b97b0a4bbc'
for n in ['firmware/wcn7850/manifest.json','scripts/make-wifi-fw.py','scripts/build-wifi-userspace.py','scripts/check-wifi-dma.py']:
    data=get('https://raw.githubusercontent.com/'+repo+'/'+rev+'/'+n);p=R/'refs/sheng'/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
for n in ['GtsGmuStartup74.cpp','GtsGmuPreflight74.h','GtsGmuFirmware177.h']:shutil.copyfile(P/n,R/'sources'/n)
print('STAGED177 isolated GMU source with verified owned decode, canonical bytes unchanged',flush=True)
