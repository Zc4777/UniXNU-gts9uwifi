#!/usr/bin/env python3
"""Bind an owned concrete backend to the unchanged original Legacy lifecycle."""
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'build/native-legacy-display';OUT.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(ROOT/'kits/NativePrelink'))
from native_prelink import macho,backed_offset,exports
def run(cmd,**kw):return subprocess.check_output([str(x) for x in cmd],timeout=90,**kw)
def require(v,why):
    if not v:raise SystemExit(why)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
print(run(['python3',ROOT/'scripts/audit-gts-display-abi.py'],text=True),end='')
assert 'CONFIG_XNU_BOOT_PROGRESS=n' in (ROOT.parent/'.config').read_text(), 'Implement diagnostic-writer handoff before enabling BootProgress'
audit=json.loads((ROOT/'build/display-analysis/mobile-graphics-legacy-abi.json').read_text())
pure=audit['abstract_slots'];methods=audit['methods']
header='''// SPDX-License-Identifier: BSD-2-Clause-Patent
// Opaque ABI storage for the exact original class, not source-level access
// to its private fields. The actual original metadata supplies its full
// Framebuffer/Service/IOService ancestry. Only qualified base prototypes may
// be called from source; opaque entries are original dispatch targets only.
#pragma once
#include <IOKit/IOService.h>
#include <libkern/libkern.h>
struct OriginalLegacySwapRequest;
// iPadOS17 layout retained in official GopFramebuffer before 35ce1b7.
struct OriginalLegacyStateRequest {uint32_t skipRequested,requested,skipPowered,powered;uint8_t changed;uint8_t pad[11];};
static constexpr unsigned kRequestSurfaces=2624,kRequestMasks=792,kRequestRect0=17,kRequestRect1=81,kRequestOptions=804,kRequestDims=816;
class IOMobileFramebufferLegacy : public IOService {
 OSDeclareAbstractStructors(IOMobileFramebufferLegacy)
 unsigned char originalPrivate[0x18a0-sizeof(IOService)];
public:
 // Both fields are qualified by the complete original slot-249 getter.
 // This modifies this object's own mode state, never a vtable or executable.
 void installBootDimensions(uint32_t width,uint32_t height) {
  *reinterpret_cast<uint32_t *>(reinterpret_cast<unsigned char *>(this)+5808)=width;
  *reinterpret_cast<uint32_t *>(reinterpret_cast<unsigned char *>(this)+5812)=height;
 }
 const OriginalLegacySwapRequest *pendingSwapRequest() const {
  const OriginalLegacySwapRequest *request=nullptr;
  memcpy(&request,reinterpret_cast<const unsigned char *>(this)+5480,sizeof(request));return request;
 }
 // The real normal scanout backend removes its pending head before calling
 // slot 295. Slot 312 is a discard path (terminal state 8), not presentation.
 // The queue is a tail queue (head at +5480, tail pointer at +5488, each request's next at +2960 and previous-link at +2968): taking the head
 // moves the next request, if a client already queued one behind it (int-132: swap 3 arrived during swap 2's GPU copy and the old
 // single-entry form refused to retire swap 2, so every wait on it stayed busy), up to the head. The original queue's reference
 // moves to the current-swap slot for the original completion body.
 bool activateOnlyPendingSwap(const OriginalLegacySwapRequest *request) {
  auto self=reinterpret_cast<unsigned char *>(this);
  auto bytes=reinterpret_cast<const unsigned char *>(request);
  const void *current=nullptr,*head=nullptr,*tail=nullptr,*next=nullptr,*previous=nullptr;
  memcpy(&current,self+5472,8);memcpy(&head,self+5480,8);memcpy(&tail,self+5488,8);
  if(!request || current || head!=request)return false;
  memcpy(&next,bytes+2960,8);memcpy(&previous,bytes+2968,8);
  if(previous!=self+5480)return false;
  if(next) {
   const void *link=self+5480;
   memcpy(const_cast<unsigned char *>(reinterpret_cast<const unsigned char *>(next))+2968,&link,8);
  } else if(tail!=bytes+2960)return false;
  memcpy(self+5472,&request,8);
  if(next) {memcpy(self+5480,&next,8);}
  else {const void *empty=nullptr,*emptyTail=self+5480;memcpy(self+5480,&empty,8);memcpy(self+5488,&emptyTail,8);}
  return true;
 }
 void free() override;
 bool init(OSDictionary *properties=nullptr) override;
 IOReturn setProperties(OSObject *) override;
 void systemWillShutdown(IOOptionBits) override;
 IOService *probe(IOService *,SInt32 *) override;
 bool start(IOService *) override;
 void stop(IOService *) override;
 IOWorkLoop *getWorkLoop() const override;
 IOReturn newUserClient(task_t,void *,UInt32,IOUserClient **) override;
 IOReturn setPowerState(unsigned long,IOService *) override;
'''
for i in range(168,358):
    if i==184:header+=' virtual bool isMainDisplay();\n'
    elif i==188:header+=' virtual IOReturn getDotPitch(uint32_t *);\n'
    elif i==213:header+=' virtual IOReturn supportedFrameInfo(uint32_t,uint32_t *,char *,uint32_t *)=0;\n'
    elif i==249:header+=' virtual void getDisplayDimensions(uint32_t *,uint32_t *);\n'
    elif i==290:header+=' virtual void kickSwapQueue();\n'
    elif i==296:header+=' virtual bool validateSwap(const OriginalLegacySwapRequest *);\n'
    elif i==295:header+=' virtual void completeCurrentSwap();\n'
    elif i==337:header+=' virtual IOReturn collectCompletionReports(uint32_t,void *,uint32_t *,uint32_t)=0;\n'
    elif i==288:header+=' virtual bool startHardware();\n'
    elif i==301:header+=' virtual bool getRefreshAttributes(uint64_t *,bool);\n'
    elif i==354:header+=' virtual int applyStateRequest(OriginalLegacyStateRequest *,bool);\n'
    elif i in pure:header+=f' virtual __attribute__((noreturn)) void opaque{i}()=0;\n'
    else:header+=f' virtual __attribute__((deprecated("Unclassified ABI: never call from source"))) void opaque{i}();\n'
header+='};\nstatic_assert(sizeof(IOMobileFramebufferLegacy)==0x18a0,"Actual original instance extent");\n'
header+='\n#define NATIVE_LEGACY_LEAVES(X) '+ ' '.join('X(%d)' % i for i in pure if i not in (213,337)) + '\nstatic constexpr unsigned kLegacyVsyncClients=5592;\n'
(OUT/'OriginalLegacyFramebufferABI.h').write_text(header)
# Export an alias in this own translation unit; llvm-objcopy on Linux cannot globalize Mach-O symbols.
display_source=(ROOT/'drivers/GopFramebuffer/NativeLegacyDisplay.cpp').read_text()
for needle,replacement in [
 ('        // The diagnostic renderer repaints', '        native_legacy_pipeline53(10);\n        // The diagnostic renderer repaints'),
 ('        noteSurface(surface,memory);','        native_legacy_pipeline53(11);\n        noteSurface(surface,memory);'),
 ('        IOMemoryMap *source=memory->map(', '        native_legacy_pipeline53(20);\n        IOMemoryMap *source=memory->map('),
 ('        flush_dcache64((addr64_t)source->getVirtualAddress()', '        native_legacy_pipeline53(21);\n        flush_dcache64((addr64_t)source->getVirtualAddress()'),
 ('        if(half) {\n            if(!native_legacy_prepare_scanout())', '        native_legacy_pipeline53(22);\n        if(half) {\n            if(!native_legacy_prepare_scanout())'),
 ('        uint64_t stored=UINT64_MAX;', '        native_legacy_pipeline53(30);\n        uint64_t stored=UINT64_MAX;')]:
    require(display_source.count(needle)==1,'Unambiguous own-source pipeline trace point '+needle)
    display_source=display_source.replace(needle,replacement)
# Apply only the board-owned map policy; the catalog source is unchanged.
map_needle='provider->mapDeviceMemoryWithIndex(0,kIOMapInhibitCache)'
require(display_source.count(map_needle)==1,'One qualified GOP framebuffer mapping')
display_source=display_source.replace(map_needle,'gts_gop_map65(provider)')
display_source=display_source.replace('#include <pexpert/pexpert.h>','#include <pexpert/pexpert.h>\n#include "../../kits/gts9uwifi/GtsGopMap65.h"')
display_source='extern "C" void native_legacy_pipeline53(unsigned);\n'+display_source
(OUT/'NativeLegacyDisplay.cpp').write_text(display_source+'\n__asm__(".globl _gts_legacy_display_static_init\\n.set _gts_legacy_display_static_init, __GLOBAL__sub_I_NativeLegacyDisplay.cpp");\n')
print(run(['python3',ROOT/'scripts/build-gts-display-object.py','NativeLegacyDisplay'],text=True),end='')
obj=OUT/'NativeLegacyDisplay.o';raw=obj.read_bytes();image=macho(raw)
st=next(p for c,p,_ in image['commands'] if c==2);sy,count,strings,_=struct.unpack_from('<4I',raw,st+8);symbols=[]
for i in range(count):
    ix,kind,section,_,va=struct.unpack_from('<IBBHQ',raw,sy+i*16)
    symbols.append((raw[strings+ix:raw.index(b'\0',strings+ix)].decode(),va,kind))
vtable=next(va for name,va,_ in symbols if name=='__ZTV19NativeLegacyDisplay');relocations={}
for segment in image['segments']:
    for sec in segment['sections']:
        if sec['va']<=vtable<sec['va']+sec['size']:
            ro,rc=struct.unpack_from('<2I',raw,sec['command_offset']+56)
            for i in range(rc):
                offset,bits=struct.unpack_from('<2I',raw,ro+i*8)
                if bits>>27&1 and bits>>28==0 and bits>>25&3==3:relocations[sec['va']+offset]=symbols[bits&0xffffff][0]
compiled=[relocations.get(vtable+16+i*8) for i in range(358)]
require(all(compiled) and vtable+16+358*8 not in relocations,'Exact owned 358-entry vtable')
candidate=Path('/mnt/f/Tab S9 Ultra WIFI/out/gop-display-v48-20261110/reference/kernel.macho')
old=candidate.read_bytes();old_image=macho(old)
names={n:v for v,group in exports(old,old_image).items() for n in group}
def read(va,n):
    at=backed_offset(old_image['segments'],va,n,len(old));return old[at:at+n]
bindings={'__ZN25IOMobileFramebufferLegacyC2EPK11OSMetaClass':0xfffffff0057865cc,
          '__ZN25IOMobileFramebufferLegacyD2Ev':0xfffffff005786618,
          '__ZN25IOMobileFramebufferLegacy10gMetaClassE':0xfffffff006b35940,
          '__ZTV25IOMobileFramebufferLegacy':int(audit['legacy_vptr'],16)-16}
owned=[];native=[]
for i,name in enumerate(compiled):
    expected=int(methods[i]['address'],16)
    if name.startswith(('__ZN19NativeLegacyDisplay','__ZNK19NativeLegacyDisplay')):
        owned.append(i);require(i in (0,1,7,14,84,86,87,141,155,184,188,288,290,296,301) or i in pure,'Only qualified own methods and guarded leaves override')
    elif '25IOMobileFramebufferLegacy' in name:
        require(i not in pure,'No unresolved original abstract backend target');bindings[name]=expected
    else:
        require(i<168 and names.get(name)==expected,'Actual inherited native base symbol '+str(i));native.append(i)
require(owned==sorted([0,1,7,14,84,86,87,141,155,184,188,288,290,296,301]+pure),'Exact owned method set')
undefined={n for n,_,k in symbols if k==1 and 'IOMobileFramebufferLegacy' in n}
require(undefined==set(bindings),'All and only actual original-class imports qualified')
# Exact original IOSurface getters, independently observed through the real
# original swap request. These aliases call original code; no object layout
# is substituted and no original method/vtable is patched.
for name,address,field,wide in [
    ('descriptor',0xfffffff004b9ead0,48,True),('width',0xfffffff004b9ebbc,88,True),
    ('height',0xfffffff004b9ebc4,96,True),('stride',0xfffffff004b9ebd4,104,True),
    ('allocation',0xfffffff004b9ebfc,144,True),('format',0xfffffff004b9ebac,128,False),
    ('planes',0xfffffff004b9ebf4,152,False)]:
    expected=(0xf9400000 if wide else 0xb9400000)|((field//(8 if wide else 4))<<10)
    require(read(address,8)==struct.pack('<2I',expected,0xd65f03c0),'Exact original surface getter '+name)
    bindings['_native_legacy_surface_'+name]=address
# The original display-refresh notification sender (self, timestamp, continuous host time, frame interval): it sends the six-word
# vsync message (type 5) to every client entry queued at +5592, the tail queue that selector 72's registration (slot 208) fills at
# +5512 + type*16. The platform subclass that normally calls it on each panel vblank is not part of this port.
require(read(0xfffffff005796720,16)==bytes.fromhex('ff0302d1fd7b07a9fdc30191a0831ff8') and
        read(0xfffffff005796830,4)==bytes.fromhex('08ed4af9') and
        read(0xfffffff00579685c,16)==bytes.fromhex('e2230091c3008052240080521684ff97') and
        read(0xfffffff005795fbc,4)==bytes.fromhex('0ab182d2'),
        'Original vsync sender, its +5592 queue and six-word drop-allowed async send')
bindings['_native_legacy_vsync_notify']=0xfffffff005796720
# Slot 301 fills the six refresh words that setDisplayRefreshProperties publishes as IOMFBDisplayRefresh (minimum interval, its mach
# time, maximum interval, its mach time, step, its mach time; intervals in 32.32 seconds): the generic body fixes the minimum at
# 0x04444444 (1/60 s), and the render server paces its display timer by it.
require(int(methods[301]['address'],16)==0xfffffff00579ea5c and read(0xfffffff00579ea68,8)==bytes.fromhex('888888d28888a0f2') and
        read(0xfffffff00579ec54,4)==bytes.fromhex('08b544f9'),
        'Original slot-301 refresh words with the 1/60 s minimum, called by setDisplayRefreshProperties')
# setDisplayRefreshProperties itself (self): fills the six words through slot 301 and publishes them as IOMFBDisplayRefresh. Nothing in
# the family calls it (the platform subclass does), so without it the render server falls back to its own 1/60 s heartbeat.
require(read(0xfffffff00579ebb8,16)==bytes.fromhex('ff0302d1fd7b07a9fdc30191a0031ff8') and
        read(0xfffffff00579ed54,16)==bytes.fromhex('086540f90173ff90218c0c9100013fd6'),
        'Original setDisplayRefreshProperties publishing IOMFBDisplayRefresh through setProperty')
bindings['_native_legacy_set_refresh_properties']=0xfffffff00579ebb8
# Both protected destructors/constructors must follow the exact original chain.
def branch(pc):
    word=struct.unpack('<I',read(pc,4))[0];require(word&0xfc000000==0x94000000,'Actual protected base call')
    value=word&0x3ffffff;return pc+4*(value-(1<<26) if value&(1<<25) else value)
require(branch(0xfffffff0057865fc)==0xfffffff00577b510 and branch(0xfffffff005786630)==0xfffffff00577b55c,
        'Original protected Legacy C2/D2 really call their original Service bases')
# Actual caller passes only self at slot 288 and tests bit zero of w0.
require(read(0xfffffff005787ef8,16)==bytes.fromhex('080040f9088144f900013fd6e0000037'),
        'Original bool start_hardware() call and result check')
getter=int(methods[249]['address'],16)
for offset,field in [(0x30,5808),(0x58,5812)]:
    require(struct.unpack('<I',read(getter+offset,4))[0]==0xb9400000|((field//4)<<10)|(8<<5)|8,
            'Actual original width/height getter fields')
require(int(methods[295]['address'],16)==0xfffffff005795b88 and
        read(0xfffffff005795b98,16)==bytes.fromhex('e00740f9280080520101001272d3ff97'),
        'Actual original slot-295 passes true to the normal current completion body')
require(read(0xfffffff00578aa7c,24)==bytes.fromhex('080040f9084545f9030080d2e20303aa0400805200013fd6'),
        'Original completion calls optional report slot 337 with null outputs and zero limit')
require(read(0xfffffff005777e9c,16)==bytes.fromhex('080040f908e142f900013fd6c0000036'),
        'Original isMainDisplay dispatch uses only self and tests boolean bit zero')
asm=OUT/'original-bindings.S';asm.write_text(''.join(f'.globl {name}\n.set {name}, {va:#x}\n' for name,va in sorted(bindings.items())))
sdk=run(['xcrun','--sdk','iphoneos','--show-sdk-path'],text=True).strip()
run(['xcrun','clang','-target','arm64-apple-ios17.0','-c',asm,'-o',OUT/'original-bindings.o'])
import shutil
llvm=Path(shutil.which('llvm-objcopy')).parent;late=OUT/'NativeLegacyDisplay.late.o'
run([llvm/'llvm-objcopy','--remove-section=__DATA,__mod_init_func',obj,late])
def code(data,info):
    sec=next(s for g in info['segments'] for s in g['sections'] if s['name']=='__text');return data[sec['fileoff']:sec['fileoff']+sec['size']]
require(code(raw,image)==code(late.read_bytes(),macho(late.read_bytes())),'Only owned initializer section registration changes')
r=json.loads((ROOT/'build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/iokit/DEVELOPMENT/IOPlatformExpert.cpo.json').read_text().strip().rstrip(','))
cmd=[];args=r['arguments'];i=0;source=ROOT/'kits/gts9uwifi/GtsLegacyDisplay.cpp'
while i<len(args):
    value=args[i]
    if value==r['file']:cmd.append(str(source))
    elif value=='-o':cmd+=['-o',str(OUT/'LegacyDisplayProbe.o')];i+=1
    elif value=='-Xclang' and args[i+1].startswith('-W'):i+=1
    elif not value.startswith('-W'):cmd.append(value)
    i+=1
cmd+=['-Wall','-Wextra','-Werror','-Wno-unused-parameter','-Wno-unnecessary-virtual-specifier','-Wno-c99-designator','-Wno-reorder-init-list',
      '-Wno-deprecated-enum-enum-conversion','-Wno-missing-designated-field-initializers','-mgeneral-regs-only','-I',str(ROOT/'.cache/xnu-work/osfmk')]
run(cmd,cwd=r['directory'])
battery=ROOT/'kits/gts9uwifi/GtsBattery167.cpp'
battery_obj=OUT/'GtsBattery167.o'
battery_late=OUT/'GtsBattery167.late.o'
run([str(battery) if x==str(source) else str(battery_obj) if x==str(OUT/'LegacyDisplayProbe.o') else x for x in cmd],cwd=r['directory'])
run([llvm/'llvm-objcopy','--remove-section=__DATA,__mod_init_func',battery_obj,battery_late])
require(code(battery_obj.read_bytes(),macho(battery_obj.read_bytes()))==code(battery_late.read_bytes(),macho(battery_late.read_bytes())),'Battery text preserved during late initializer staging')
# Board backlight, Samsung ADSP/AudioReach and four CS35L45 amplifiers.
peripheral_sources=[ROOT/'kits/gts9uwifi/GtsDsi170.h',ROOT/'kits/gts9uwifi/GtsCs35l45.h',ROOT/'kits/gts9uwifi/GtsWifiPower176.h',ROOT/'kits/gts9uwifi/WifiPcieTables.h',ROOT/'kits/gts9uwifi/BootResetCore.h'];peripheral_objects=[]
for unit in ['GtsBacklight170','GtsAudioStart170','AdspProbe','AudioProbe','ShengAudioService','WifiProbe','GtsWifiDma178','GtsWifiFirmware178','GtsWifiRuntime178','GtsWifiNet189']:
    src=ROOT/'kits/gts9uwifi'/(unit+'.cpp');target=OUT/(unit+'.o')
    command=[str(src) if x==str(source) else str(target) if x==str(OUT/'LegacyDisplayProbe.o') else x for x in cmd]
    if unit.startswith('GtsWifi'):command+=['-I',str(ROOT/'kits/ArmSmmu4K'),'-I',str(ROOT/'refer/Adreno740'),'-I',str(ROOT/'drivers/Ath12kWifi/include')]
    if unit=='WifiProbe':command+=['-Wno-unused-function','-Wno-unused-const-variable']
    if unit=='AudioProbe':command+=['-Wno-unused-function','-Wno-unused-const-variable']
    run(command,cwd=r['directory'])
    if unit in ['GtsBacklight170','ShengAudioService','GtsWifiNet189']:
        staged=OUT/(unit+'.late.o');run([llvm/'llvm-objcopy','--remove-section=__DATA,__mod_init_func',target,staged])
        require(code(target.read_bytes(),macho(target.read_bytes()))==code(staged.read_bytes(),macho(staged.read_bytes())),'Peripheral text preserved '+unit)
        target=staged
    peripheral_objects.append(target);peripheral_sources.append(src)
fw_asm=ROOT/'kits/gts9uwifi/GtsWifiFirmware178.S';fw_obj=OUT/'GtsWifiFirmware178.data.o'
run(['xcrun','clang','-target','arm64-apple-ios17.0','-c',fw_asm,'-o',fw_obj],cwd=fw_asm.parent)
peripheral_objects.append(fw_obj);peripheral_sources.append(fw_asm)
peripheral_sources.extend(sorted((ROOT/'kits/gts9uwifi').glob('GtsWifiFw178-*')))
peripheral_sources.extend([ROOT/'kits/gts9uwifi'/n for n in ['GtsWifiDma178.h','GtsWifiDmaPolicy178.h','GtsWifiFirmware178.h','GtsWifiManifest178.h','AppsSmmuLock.h']])
bsd=json.loads((ROOT/'build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/bsd/DEVELOPMENT/kern_exec.o.json').read_text().strip().rstrip(','))
for unit in ['AdspFirmware','QcomMdt','FatVolume','QcomSmem','QcomSmp2p','QcomGlink','QcomQmp','QcomRpmh','QcomQrtr','ShengQrtr','ShengGpr','ShengAudioReach','GtsCs35l45','GtsAudioWide170']:
    src=ROOT/'kits/gts9uwifi'/(unit+'.c');target=OUT/(unit+'.o');command=[];args=bsd['arguments'];i=0
    while i<len(args):
        value=args[i]
        if value==bsd['file']:command.append(str(src))
        elif value in ['-o','-MF','-MT','-MJ']:
            if value=='-o':command+=['-o',str(target)]
            i+=1
        elif value=='-Xclang' and args[i+1].startswith('-W'):i+=1
        elif not value.startswith('-W'):command.append(value)
        i+=1
    command+=['-Wall','-Wextra','-Werror','-mgeneral-regs-only','-I',str(ROOT/'.cache/xnu-work/osfmk'),'-I',str(ROOT/'kits/gts9uwifi')]
    run(command,cwd=bsd['directory']);peripheral_objects.append(target);peripheral_sources.append(src)

print(run(['python3',ROOT/'scripts/build-gts-goodix.py'],text=True),end='')
print(run(['python3',ROOT/'scripts/build-gts-edge59.py'],text=True),end='')
run([str(ROOT/'kits/gts9uwifi/GtsDevKeyStore60.cpp') if x==str(source) else str(OUT/'DevKeyStore60.o') if x==str(OUT/'LegacyDisplayProbe.o') else x for x in cmd],cwd=r['directory'])
run([str(ROOT/'kits/gts9uwifi/GtsGpuPlatform76.cpp') if x==str(source) else str(OUT/'GpuPlatform76.o') if x==str(OUT/'LegacyDisplayProbe.o') else x for x in cmd],cwd=r['directory'])
print(run(['python3',ROOT/'scripts/build-gts-gmu-context72.py'],text=True),end='')
gmu72=json.loads((ROOT/'build/gts-gmu72/build-report.json').read_text())
print(run(['python3',ROOT/'scripts/prepare-gts-presenter142.py'],text=True),end='')
print(run(['python3',ROOT/'scripts/build-gts-display-object.py','NativeGOPPresenter'],text=True),end='')
gop=ROOT/'build/native-gop-presenter';gop_late=gop/'NativeGOPPresenter.late.o'
run([llvm/'llvm-objcopy','--remove-section=__DATA,__mod_init_func',gop/'NativeGOPPresenter.o',gop_late])
require(code((gop/'NativeGOPPresenter.o').read_bytes(),macho((gop/'NativeGOPPresenter.o').read_bytes()))==code(gop_late.read_bytes(),macho(gop_late.read_bytes())),'Presenter code preserved by late initializer staging')
print(run(['python3',ROOT/'scripts/build-gts-desktop144.py'],text=True),end='')
desktop144=json.loads((ROOT/'build/gts-desktop144/build-report.json').read_text())
wifi_build=run(['python3',ROOT/'scripts/build-ath12k-wifi.py',ROOT/'drivers/Ath12kWifi',OUT/'ath12k-wifi'],text=True)
wifi_objects=[Path(line.split(' ',1)[1]) for line in wifi_build.splitlines() if line.startswith('OBJ ')]
require(len(wifi_objects)==125,'Pinned Ath12kWifi production object count')
archive=OUT/'libNativeLegacyDisplay.late.a';archive.unlink(missing_ok=True)
run(['xcrun','ar','rcs',archive,late,gop_late,battery_late,*peripheral_objects,*wifi_objects,*[ROOT/p for p in desktop144['objects']],*[ROOT/p for p in gmu72['objects']],OUT/'GpuPlatform76.o',OUT/'original-bindings.o',OUT/'LegacyDisplayProbe.o',OUT/'DevKeyStore60.o',ROOT/'build/apple-key-store-state/NativeKeyStoreEvents.late.o',ROOT/'build/gts-goodix54/NativeHidInput.late.o',ROOT/'build/gts-goodix54/hid-original-bindings.o',ROOT/'build/gts-edge59/GtsHidEdge59.late.o',ROOT/'build/gts-edge59/original-bindings.o'])
sources=[ROOT/'kits/gts9uwifi/GtsGpuPlatform76.cpp',ROOT/'kits/gts9uwifi/GtsGmuShared78.cpp',ROOT/'kits/gts9uwifi/GtsRpmhInspect79.cpp',ROOT/'kits/gts9uwifi/GtsRpmhStage80.cpp',ROOT/'kits/gts9uwifi/GtsRpmhVote81.cpp',ROOT/'kits/gts9uwifi/GtsGmuBandwidth83.cpp',ROOT/'kits/gts9uwifi/GtsRpmhBandwidth83.h',ROOT/'kits/gts9uwifi/GtsGmuCold83.cpp',ROOT/'kits/gts9uwifi/GtsGmuGx84.cpp',ROOT/'kits/gts9uwifi/GtsGpuContext85.cpp',ROOT/'kits/gts9uwifi/GtsGpuInit88.cpp',ROOT/'kits/gts9uwifi/GtsGpuRing93.cpp',ROOT/'kits/gts9uwifi/GtsGpuCp94.cpp',ROOT/'kits/gts9uwifi/GtsGpuCopy95.cpp',ROOT/'kits/gts9uwifi/GtsGpuCopy96.cpp',ROOT/'kits/gts9uwifi/GtsGpuIb97.cpp',ROOT/'kits/gts9uwifi/GtsGpuJob98.cpp',ROOT/'kits/gts9uwifi/GtsGpuAbi102.cpp',ROOT/'kits/gts9uwifi/GtsGpuWire103.cpp',ROOT/'kits/gts9uwifi/GtsGpuPublish104.cpp',ROOT/'kits/gts9uwifi/GtsGpuProcess105.cpp',ROOT/'kits/gts9uwifi/GtsGpuClock106.cpp',ROOT/'kits/gts9uwifi/GtsGpuRender107.cpp',ROOT/'kits/gts9uwifi/GtsGpuClock106.h',ROOT/'kits/gts9uwifi/GtsGpuRender107.h',ROOT/'kits/gts9uwifi/GtsGpuRenderAssets107.h',ROOT/'kits/gts9uwifi/GtsGpuWire103.h',ROOT/'kits/gts9uwifi/GtsGpuAbi102.h',ROOT/'kits/gts9uwifi/GtsGpuJob98.h',ROOT/'kits/gts9uwifi/GtsGpuIb97.h',ROOT/'kits/gts9uwifi/GtsGpuCopy96.h',ROOT/'kits/gts9uwifi/GtsGpuCopy95.h',ROOT/'kits/gts9uwifi/GtsGpuCp94.h',ROOT/'kits/gts9uwifi/GtsGpuRing93.h',ROOT/'kits/gts9uwifi/GtsGpuLayout93Source.h',ROOT/'kits/gts9uwifi/GtsGpuInit88.h',ROOT/'kits/gts9uwifi/GtsGpuInit88Source.h',ROOT/'kits/gts9uwifi/GtsGpuFirmware86.cpp',ROOT/'kits/gts9uwifi/GtsGpuStage85.h',ROOT/'kits/gts9uwifi/GtsGpuPolicy85.h',ROOT/'kits/gts9uwifi/GtsGpuSqe87.h',ROOT/'kits/gts9uwifi/GtsGpuFirmware86.h',ROOT/'scripts/gts-gpu-compat85.py',ROOT/'kits/gts9uwifi/GtsGmuGx84.h',ROOT/'kits/gts9uwifi/GtsGmuGx84Source.h',ROOT/'kits/gts9uwifi/GtsGmuCold83Source.h',ROOT/'kits/gts9uwifi/GtsGmuCold83Platform.h',ROOT/'kits/gts9uwifi/GtsRpmhVote81.h',ROOT/'kits/gts9uwifi/GtsRpmhPolicy81Source.h',ROOT/'kits/gts9uwifi/GtsRpmhStage80.h',ROOT/'kits/gts9uwifi/GtsRailAddress80.h',ROOT/'kits/gts9uwifi/GtsRpmhInspect79.h',ROOT/'kits/gts9uwifi/GtsRpmh79Source.h',ROOT/'kits/gts9uwifi/GtsGmuHfi78.h',ROOT/'kits/gts9uwifi/GtsSmmuFault77.h',ROOT/'kits/gts9uwifi/GtsGmuValidated76.h',ROOT/'kits/gts9uwifi/GtsGmuShared75.h',ROOT/'kits/gts9uwifi/GtsGmuStage76.h',ROOT/'kits/gts9uwifi/GtsGmuFault75Source.h',ROOT/'scripts/gts-gmu-compat75.py',ROOT/'kits/gts9uwifi/GtsGmuStartup74.cpp',ROOT/'kits/gts9uwifi/GtsGmuPreflight74.h',ROOT/'kits/gts9uwifi/GtsGmuVotes74Source.h',ROOT/'kits/gts9uwifi/GtsGmuFirmware74.h',ROOT/'kits/gts9uwifi/GtsGmuResources73.cpp',ROOT/'kits/gts9uwifi/GtsGmuContext72.cpp',ROOT/'scripts/build-gts-gmu-context72.py',ROOT/'kits/gts9uwifi/GtsGpuClocks71.h',ROOT/'kits/gts9uwifi/GtsGpuPower68.h',ROOT/'kits/gts9uwifi/GtsGopMap65.h',ROOT/'kits/gts9uwifi/GtsKeyCore64.h',ROOT/'kits/gts9uwifi/GtsSideKeys64.h',ROOT/'drivers/AppleKeyStoreState/NativeKeyStoreEvents.cpp',ROOT/'kits/gts9uwifi/GtsDevKeyStore60.cpp',ROOT/'scripts/build-gts-dev-keystore60.py',ROOT/'kits/gts9uwifi/GtsHidEdge59.cpp',ROOT/'kits/gts9uwifi/GtsEdgePolicy59.h',ROOT/'scripts/build-gts-edge59.py',ROOT/'kits/gts9uwifi/GtsHidMatching58.h',ROOT/'kits/gts9uwifi/GtsTouchPower55.h',ROOT/'kits/gts9uwifi/GtsGoodixHid.cpp',ROOT/'kits/gts9uwifi/GtsGoodixCore54.h',ROOT/'scripts/build-gts-goodix.py',ROOT/'drivers/GopFramebuffer/NativeLegacyDisplay.cpp',ROOT/'drivers/GopFramebuffer/NativeLegacyRequest.h',source,ROOT/'scripts/build-gts-legacy-display.py',ROOT/'scripts/audit-gts-display-abi.py']
sources.extend(peripheral_sources)
sources.extend([ROOT/'kits/gts9uwifi/GtsGmuFirmware177.h',ROOT/'kits/gts9uwifi/GtsWifiPreflight177.h'])
sources.extend([ROOT/'kits/gts9uwifi/GtsUserdataGpu169.h',battery,ROOT/'kits/gts9uwifi/GtsGopPresenter142.h',ROOT/'scripts/prepare-gts-presenter142.py',ROOT/'scripts/build-gts-display-object.py',ROOT/'drivers/GopFramebuffer/NativeGOPPresenter.cpp',ROOT/'drivers/GopFramebuffer/NativeGOPWire.h'])
(OUT/'build-report.json').write_text(json.dumps(dict(source_sha256={str(p.relative_to(ROOT)):sha(p) for p in sources},generated_abi_sha256=sha(OUT/'OriginalLegacyFramebufferABI.h'),compiled_object_sha256=sha(obj),late_object_sha256=sha(late),archive_sha256=sha(archive),bindings={n:hex(v) for n,v in bindings.items()},virtual_entries=358,owned_entries=owned,original_instructions_modified=False,hardware_tested=False,desktop=False),indent=2)+'\n')
print('GTS original Legacy ABI checked; GOP CPU presentation backend built')
