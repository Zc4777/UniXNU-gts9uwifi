from pathlib import Path
import hashlib,json,shutil
C=Path(__file__).resolve().parents[1];R=C/'work/wifi-gpu177';H=Path.home()/'unixnu-work';D=H/'UniXNU-gts9uwifi';P=D/'package'
shutil.copyfile(C/'work/GtsWifiPreflight177.h',P/'GtsWifiPreflight177.h')
p=P/'WifiProbe.cpp';s=(R/'backups/package/WifiProbe.cpp').read_text().replace('#include "BootResetCore.h"','#include "BootResetCore.h"\n#include "GtsWifiPreflight177.h"')
insert=r'''
// Inspect the currently running apps SMMU after UFS/USB have acquired their
// contexts. This stage performs NO SMMU writes and never starts endpoint DMA.
void inspectDma177() {
 Window w={};if(!mapWindow(w,0x15000000,0x100000)){kprintf("GTSWIFI177 smmu-map=failed\n");return;}
 auto r=[&](size_t o){return w.va[o/4];};
 uint32_t cr0=r(0),id0=r(0x20),id1=r(0x24),id2=r(0x28),gf=r(0x48);
 unsigned slots=id0&255,banks=id1&255;size_t page=(id1>>31)?65536:4096,pages=size_t(1)<<(((id1>>28)&7)+1);
 kprintf("GTSWIFI177 smmu-readonly=1 cr0=%x id=%x/%x/%x gfsr=%x slots=%u banks=%u\n",cr0,id0,id1,id2,gf,slots,banks);
 if((id0&(1u<<8)) || banks>128 || !banks || (pages+banks)*page>0x100000){release(w);return;}
 bool used[128]={};unsigned available=0,first=slots,matched=0;
 for(unsigned i=0;i<slots;++i){uint32_t smr=r(0x800+4*i),s2=r(0xc00+4*i);
  if((smr&0x80000000u) && !(s2&0x30000) && (s2&255)<banks)used[s2&255]=true;
  if(gtsWifiSid177(smr,0x1401)){++matched;kprintf("GTSWIFI177 sid1401-match slot=%u smr=%x s2cr=%x\n",i,smr,s2);}
  if(!smr && (s2&0x30000)==0x20000){++available;if(first==slots)first=i;}
 }
 unsigned free=0,firstBank=banks;
 for(unsigned i=(id1>>16)&255;i<banks;++i){size_t b=(pages+i)*page;
  // Two aligned 32-bit reads suffice for a diagnostic of quiescent roots.
  if(!used[i] && !(r(b)&1) && !r(b+0x20) && !r(b+0x24) && !r(b+0x28) && !r(b+0x2c)){
   if(free++==0){firstBank=i;kprintf("GTSWIFI177 free-bank=%u cbar=%x cba2r=%x sctlr=%x fsr=%x\n",i,r(page+4*i),r(page+0x800+4*i),r(b),r(b+0x58));}
  }
 }
 kprintf("GTSWIFI177 dma-inventory matches=%u free-slots=%u first-slot=%u free-banks=%u first-bank=%u enabled=0\n",matched,available,first,free,firstBank);
 release(w);
}

// Memory decode only: inspect BHI/MHI before introducing a DMA domain and
// firmware worker. Root and endpoint BME stay clear throughout this stage.
void inspectEndpoint177(volatile uint32_t *a,volatile uint32_t *c,volatile uint32_t *d) {
 inspectDma177();
 if(c[0]!=0x110717cbu || (c[1]&4) || (d[1]&4)){kprintf("GTSWIFI177 refused=identity-or-bme\n");return;}
 c[1]=(c[1]&0xffffu)&~6u;
 uint32_t saved=c[4];c[4]=0xffffffffu;__asm__ volatile("dsb sy":::"memory");uint32_t mask=c[4];c[4]=saved;
 GtsWifiBar177 bar={};if(!gtsWifiBar177(mask,&bar)){kprintf("GTSWIFI177 refused=bar-mask mask=%x\n",mask);return;}
 volatile uint32_t *r=a+0x200/4;
 r[2]=bar.address;r[3]=0;r[4]=bar.address+bar.size-1;r[8]=0;r[5]=bar.address;r[6]=0;r[0]=0;r[1]=1u<<31;
 __asm__ volatile("dsb sy":::"memory");
 if(!(r[1]&(1u<<31))){kprintf("GTSWIFI177 refused=atu\n");return;}
 d[0x20/4]=((bar.address+bar.size-1)&0xfff00000u)|((bar.address>>16)&0xfff0);
 c[4]=bar.address|bar.flags;if((bar.flags&6)==4)c[5]=0;
 c[1]=((c[1]&0xffffu)&~4u)|2u;__asm__ volatile("dsb sy":::"memory");
 if(c[4]!=(bar.address|bar.flags) || (c[1]&6)!=2){kprintf("GTSWIFI177 refused=bar-readback\n");return;}
 Window w={};if(!mapWindow(w,bar.address,bar.size)){kprintf("GTSWIFI177 refused=bar-map\n");return;}
 auto m=w.va;uint32_t bhi=m[0x28/4],bhie=m[0x2c/4];
 kprintf("GTSWIFI177 bar=%x size=%x subsystem=%x command=%x/%x mhiver=%x mhicfg=%x bhioff=%x bhieoff=%x ctrl=%x status=%x dma=0 firmware=0\n",bar.address,bar.size,c[0x2c/4],c[1]&0xffff,d[1]&0xffff,m[2],m[4],bhi,bhie,m[0x38/4],m[0x48/4]);
 if(bhi>=0x100 && !(bhi&3) && bhi<=bar.size-0x40)kprintf("GTSWIFI177 bhi-version=%x/%x execution-env=%x image-status=%x\n",m[bhi/4],m[(bhi+4)/4],m[(bhi+0x28)/4],m[(bhi+0x2c)/4]);
 native_wifi_stats[0]=18;release(w);
}
'''
s=s.replace('void bringUp(Window &gcc, Window &tlmm) {',insert+'\nvoid bringUp(Window &gcc, Window &tlmm) {')
s=s.replace('if(native_wifi_stats[15]!=0x110717cbu)native_wifi_stats[0]=-18;','if(native_wifi_stats[15]!=0x110717cbu)native_wifi_stats[0]=-18;\n        else inspectEndpoint177(a,config.va,d);')
s=s.replace('// v176: Samsung X910 power/PCIe probe only. No endpoint DMA or firmware execution.','// v177: Samsung power/PCIe, memory-only BHI and read-only DMA inventory.\n// Endpoint DMA and firmware execution remain disabled pending this observation.')
p.write_text(s)
for fn in ['build-gts-legacy-display.py','build-gts-gmu-context72.py']:
 p=D/'scripts'/fn;s=p.read_text()
 if 'GtsGmuFirmware177.h' not in s:
  if fn=='build-gts-legacy-display.py':s=s.replace("sources.extend(peripheral_sources)","sources.extend(peripheral_sources)\nsources.extend([ROOT/'kits/gts9uwifi/GtsGmuFirmware177.h',ROOT/'kits/gts9uwifi/GtsWifiPreflight177.h'])")
  else:s=s.replace("headers=", "headers=",1) # existing report inventories all local headers below
 p.write_text(s)
for n in ['WifiProbe.cpp','GtsWifiPreflight177.h','GtsGmuStartup74.cpp','GtsGmuPreflight74.h','GtsGmuFirmware177.h']:shutil.copyfile(P/n,R/'sources'/n)
# Preserve official firmware and its redistributable notice separately until
# the board DMA/fault-handler integration is qualified. No Samsung HMT2 BDF.
f=H/'references/ath12k-firmware177/WCN7850/hw2.0';out=R/'firmware';out.mkdir(exist_ok=True)
release=next((f/'1.1.c7').glob('WLAN.*'));manifest={}
for n,src in [('amss.bin',release/'amss.bin'),('m3.bin',release/'m3.bin'),('board-2.bin',f/'board-2.bin'),('Notice.txt',release/'Notice.txt')]:
 shutil.copyfile(src,out/n);b=src.read_bytes();manifest[n]=dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
expected=json.loads((R/'refs/sheng/firmware/wcn7850/manifest.json').read_text())['files']
for n,v in expected.items():assert manifest[n]==v
(R/'tests/official-firmware.json').write_text(json.dumps(dict(repository='https://git.codelinaro.org/clo/ath-firmware/ath12k-firmware',revision='8664bd3e37fd67ac9b5eaf5c1b02f8069b358843',files=manifest,upstream_manifest_match=True,embedded=False,Samsung_HMT2_BDF_used=False,QRD_ELF_wrapper_required=True),indent=2))
print('STAGED177 GMU isolation and Wi-Fi pre-DMA inspection; no DMA implementation staged',flush=True)
