"""Explicit board compatibility overlays; upstream sources remain unchanged."""
from pathlib import Path
def memory75(text):
 needle='        *selection.iova=selection.at;'
 assert text.count(needle)==1
 return text.replace(needle,'''        // The GMU maps Normal NC: match all CPU aliases BEFORE any SMMU mapping/device reference.
        IOReturn cacheStatus=selection.memory->makeWriteCombined();
        if(!cacheStatus && !NativeAdrenoPagesUncached(selection.memory->spans(),selection.memory->spanCount()))
            cacheStatus=kIOReturnUnsupported;
        if(cacheStatus) {(void)releaseAll();return cacheStatus;}
'''+needle)
def context75(text):
 assert 'static NativeAdrenoGmuContext *board_context;' in text and 'gts_gmu_cpu_payloads75' not in text
 return text+'''
// Board-only export of the original, owned CPU view. No extra physical aliases are created.
#include "GtsGmuShared75.h"
extern "C" IOReturn gts_gmu_cpu_payloads75(GtsGmuCpuPayload75 out[5]){
 if(!out)return kIOReturnBadArgument;
 for(unsigned i=0;i<5;++i)out[i]={};
 if(!board_context || !board_context->ready())return kIOReturnNotReady;
 auto &g=board_context->allocator();const auto &layout=g.layout();
 NativeAdrenoMemory *m[5]={&g.icache(),&g.dummy(),&g.debug(),&g.log(),&g.hfi()};
 const uint64_t iova[5]={layout.icache_iova,layout.dummy_iova,layout.debug_iova,layout.log_iova,layout.hfi_iova};
 GtsGmuCpuPayload75 result[5]={};
 for(unsigned i=0;i<5;++i){
  if(m[i]->quarantined() || !m[i]->writeCombined() || !m[i]->mapping() || m[i]->spanCount()!=1 ||
     m[i]->spans()[0].bytes!=m[i]->bytes() || !NativeAdrenoPagesUncached(m[i]->spans(),m[i]->spanCount()))return kIOReturnUnsupported;
  result[i]={m[i]->mapping(),m[i]->spans()[0].physical,m[i]->bytes(),iova[i]};
 }
 for(unsigned i=0;i<5;++i)out[i]=result[i];return kIOReturnSuccess;
}
'''
