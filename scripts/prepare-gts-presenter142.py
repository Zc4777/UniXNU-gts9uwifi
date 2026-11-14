#!/usr/bin/env python3
"""Stage official GOP presenter with board mode-only bring-up boundaries."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'build/native-gop-presenter';OUT.mkdir(parents=True,exist_ok=True)
source=ROOT/'drivers/GopFramebuffer/NativeGOPPresenter.cpp';s=source.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
replace('#include "NativeGOPWire.h"','#include "NativeGOPWire.h"\n#include "../../kits/gts9uwifi/GtsGopMap65.h"\n#include <IOKit/IOSubMemoryDescriptor.h>\n#include "../../kits/gts9uwifi/GtsScanoutLimits143.h"\nextern "C" bool gts_scanout_task143(void);')
replace('(memorySource?memorySource:provider)->mapDeviceMemoryWithIndex(0,kIOMapInhibitCache)','gts_gop_map65(memorySource?memorySource:provider)')
replace('    IOMemoryMap *mapping=nullptr;','    IOMemoryMap *mapping=nullptr;\n    IOMemoryDescriptor *gtsScanoutSlice143=nullptr;')
replace('    static IOMemoryDescriptor *handoffMemory();','    static IOMemoryDescriptor *handoffMemory();\n    static IOOptionBits handoffOptions143();\n    static void desktopClose144();')
replace('    OSSafeReleaseNULL(mapping);if(gate)','    OSSafeReleaseNULL(gtsScanoutSlice143);OSSafeReleaseNULL(mapping);if(gate)')
replace('gpuMode=(v==1);','gpuMode=true; /* Board142 exposes only immutable mode, no swap consumer. */')
# Desktop uses the original bounded MODE/WAIT_SWAP/COMPLETE_SWAP protocol.
a=s.index('IOMemoryDescriptor *NativeGOPPresenter::handoffMemory() {');z=s.index('\nextern "C" IOReturn native_gop_handoff_call',a)
s=s[:a]+'IOMemoryDescriptor *NativeGOPPresenter::handoffMemory() {\n NativeGOPPresenter *p=gHandoff;if(!p||!p->online||!p->mapping||!gts_scanout_task143())return nullptr;\n IOMemoryDescriptor *memory=p->mapping->getMemoryDescriptor();if(memory)memory->retain();return memory;\n}\nIOOptionBits NativeGOPPresenter::handoffOptions143() {NativeGOPPresenter *p=gHandoff;return kIOMapAnywhere|(p&&p->mapping?(p->mapping->getMapOptions()&kIOMapCacheMask):kIOMapInhibitCache);}\nvoid NativeGOPPresenter::desktopClose144(){if(gHandoff)gHandoff->abandonSwap();}\nextern "C" void native_gop_desktop_close144(void){NativeGOPPresenter::desktopClose144();}\nextern "C" IOOptionBits native_gop_scanout_options143(void){return NativeGOPPresenter::handoffOptions143();}\n'+s[z:]
a=s.index('IOReturn NativeGOPPresenter::newUserClient(');z=s.index('\nbool NativeGOPClient::initWithTask',a);body=s.index(' {',a)
s=s[:body]+' {return kIOReturnUnsupported;} // board142 use admitted AGX mode RPC only\n'+s[z:]
s+='\n__asm__(".globl _gts_gop_presenter_static_init142\\n.set _gts_gop_presenter_static_init142, __GLOBAL__sub_I_NativeGOPPresenter.cpp");\n'
out=OUT/'NativeGOPPresenter.cpp';out.write_text(s)
(OUT/'board-adapter144.json').write_text(json.dumps(dict(official_source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),generated_source_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),mode_only=False,mapping_only_client=True,full_scanout=True,new_presenter_clients=False,swap_wait=True),indent=2)+'\n')
