from pathlib import Path
import hashlib,json,struct,shutil
C=Path(__file__).resolve().parents[1];R=C/'work/wifi178';H=Path.home()/'unixnu-work';D=H/'UniXNU-gts9uwifi';P=D/'package'
for n in ['backups','sources','tests','kernel','metadata','firmware','refs']:(R/n).mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if not (R/'baseline.json').exists():
 inv={str(p.relative_to(D)):sha(p) for folder in ['package','scripts','configs'] for p in (D/folder).rglob('*') if p.is_file()}
 for n in ['board.toml','feeds.toml','proprietary-files.txt']:inv[n]=sha(D/n)
 (R/'baseline.json').write_text(json.dumps(dict(base=177,files=inv),indent=2))
 for n in ['package/WifiProbe.cpp','scripts/build-gts-legacy-display.py']:
  p=R/'backups'/n;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(D/n,p)
 for n in ['payload.img','checks.json']:shutil.copyfile(C/'work/wifi-gpu177/metadata'/n,R/'metadata'/n)
# The firmware release and API2 file are byte-identical to the upstream pin.
M=json.loads((C/'work/wifi-gpu177/tests/official-firmware.json').read_text());firm=C/'work/wifi-gpu177/firmware'
files={n:(firm/n).read_bytes() for n in ['amss.bin','m3.bin','board-2.bin']}
for n,data in files.items():assert hashlib.sha256(data).hexdigest()==M['files'][n]['sha256']
d=files['board-2.bin'];assert d.startswith(b'QCA-ATH12K-BOARD\0');offset=20;matches=[]
want=b'bus=pci,vendor=17cb,device=1107,subsystem-vendor=17cb,subsystem-device=1107,qmi-chip-id=2,qmi-board-id=255'
while offset+8<=len(d):
 typ,n=struct.unpack_from('<II',d,offset);assert offset+8+n<=len(d);body=d[offset+8:offset+8+n];offset+=8+(n+3)//4*4
 if typ!=0:continue
 j=0;names=[]
 while j+8<=len(body):
  ident,n=struct.unpack_from('<II',body,j);assert j+8+n<=len(body);value=body[j+8:j+8+n];j+=8+(n+3)//4*4
  if ident==0:names.append(value)
  elif ident==1:
   if want in names:matches.append(value)
   names=[]
assert offset==len(d) and len(matches)==1 and matches[0].startswith(b'\x7fELF')
files['board.bin']=matches[0];manifest={}
codes=[('amss.bin','amss'),('m3.bin','m3'),('board-2.bin','board2'),('board.bin','board')]
assembly=['// Official firmware; redistributable terms retained in Notice.',' .section __DATA,__wlan_fw178,regular']
header=['// SPDX-License-Identifier: BSD-2-Clause-Patent','#pragma once','#include <stdint.h>','#include <stddef.h>']
for name,tag in codes:
 data=files[name];file=P/f'GtsWifiFw178-{tag}.bin';file.write_bytes(data);digest=hashlib.sha256(data).digest();manifest[name]=dict(bytes=len(data),sha256=digest.hex())
 assembly+=['.p2align 12',f'.globl _gts_wifi_fw_{tag}178',f'_gts_wifi_fw_{tag}178:',f'.incbin "{file.name}"',f'.globl _gts_wifi_fw_{tag}178_end',f'_gts_wifi_fw_{tag}178_end:']
 header.append(f'extern "C" const uint8_t gts_wifi_fw_{tag}178[],gts_wifi_fw_{tag}178_end[];')
header+=['struct GtsWifiFirmwareRecord178 {const char *name;const uint8_t *begin,*end;size_t bytes;uint8_t sha[32];};','static const GtsWifiFirmwareRecord178 gtsWifiFirmware178[] __attribute__((section("__DATA,__wlan_meta178"),used))={']
for name,tag in codes:
 item=manifest[name];header.append('{"'+name+'",gts_wifi_fw_'+tag+'178,gts_wifi_fw_'+tag+'178_end,'+str(item['bytes'])+',{'+','.join('0x'+item['sha256'][i:i+2] for i in range(0,64,2))+'}},')
header.append('};');(P/'GtsWifiManifest178.h').write_text('\n'.join(header)+'\n');(P/'GtsWifiFirmware178.S').write_text('\n'.join(assembly)+'\n')
shutil.copyfile(firm/'Notice.txt',P/'GtsWifiFw178-Notice.txt')
for n in ['GtsWifiDma178.cpp','GtsWifiDma178.h','GtsWifiDmaPolicy178.h','GtsWifiFirmware178.cpp','GtsWifiFirmware178.h','GtsWifiRuntime178.cpp']:shutil.copyfile(C/'work'/n,P/n)
p=P/'WifiProbe.cpp';s=(R/'backups/package/WifiProbe.cpp').read_text();s=s.replace('extern "C" int gts_wifi_power176(void);','extern "C" int gts_wifi_power176(void);\nextern "C" void gts_wifi_run178(volatile uint32_t *,volatile uint32_t *,volatile uint32_t *,volatile uint32_t *,size_t);')
s=s.replace('void inspectEndpoint177(volatile uint32_t *a,volatile uint32_t *c,volatile uint32_t *d) {','void inspectEndpoint177(volatile uint32_t *a,volatile uint32_t *c,volatile uint32_t *d,volatile uint32_t *parf) {')
s=s.replace('native_wifi_stats[0]=18;release(w);','native_wifi_stats[0]=18;\n gts_wifi_run178(c,d,parf,m,bar.size); // retains every MMIO mapping and DMA lease for this boot\n release(w);')
s=s.replace('inspectEndpoint177(a,config.va,d);','inspectEndpoint177(a,config.va,d,f);');p.write_text(s)
p=D/'scripts/build-gts-legacy-display.py';s=(R/'backups/scripts/build-gts-legacy-display.py').read_text();s=s.replace("'ShengAudioService','WifiProbe']:","'ShengAudioService','WifiProbe','GtsWifiDma178','GtsWifiFirmware178','GtsWifiRuntime178']:")
s=s.replace("if unit=='WifiProbe':command+=", "if unit.startswith('GtsWifi'):command+=['-I',str(ROOT/'kits/ArmSmmu4K'),'-I',str(ROOT/'refer/Adreno740'),'-I',str(ROOT/'drivers/Ath12kWifi/include')]\n    if unit=='WifiProbe':command+=")
s=s.replace("bsd=json.loads(","fw_asm=ROOT/'kits/gts9uwifi/GtsWifiFirmware178.S';fw_obj=OUT/'GtsWifiFirmware178.data.o'\nrun(['xcrun','clang','-target','arm64-apple-ios17.0','-c',fw_asm,'-o',fw_obj],cwd=fw_asm.parent)\nperipheral_objects.append(fw_obj);peripheral_sources.append(fw_asm)\nperipheral_sources.extend(sorted((ROOT/'kits/gts9uwifi').glob('GtsWifiFw178-*')))\nperipheral_sources.extend([ROOT/'kits/gts9uwifi'/n for n in ['GtsWifiDma178.h','GtsWifiDmaPolicy178.h','GtsWifiFirmware178.h','GtsWifiManifest178.h','AppsSmmuLock.h']])\nbsd=json.loads(",1)
assert "'GtsWifiRuntime178'" in s;p.write_text(s)
for n in ['WifiProbe.cpp','GtsWifiDma178.cpp','GtsWifiDma178.h','GtsWifiDmaPolicy178.h','GtsWifiFirmware178.cpp','GtsWifiFirmware178.h','GtsWifiRuntime178.cpp','GtsWifiManifest178.h','GtsWifiFirmware178.S']:shutil.copyfile(P/n,R/'sources'/n)
shutil.copyfile(p,R/'sources/build-gts-legacy-display.py');shutil.copyfile(firm/'Notice.txt',R/'firmware/Notice.txt')
manifest=dict(repository=M['repository'],revision=M['revision'],files=manifest,board_fallback=dict(API2_exact_name=want.decode(),ELF_wrapper_preserved=True,from_official_board2=True,Samsung_HMT2_used=False),hardware_verified=False)
(R/'firmware/manifest.json').write_text(json.dumps(manifest,indent=2));print('STAGED178 private DMA / firmware / Ath12k runtime with diagnostic scan',flush=True)
