// SPDX-License-Identifier: BSD-2-Clause-Patent
#pragma once
extern "C" void native_legacy_gop_cache65(unsigned,unsigned,void *);
// Board-local policy: use native IOKit write-combining for framebuffer stores.
// Explicit gts-fb-wc=0 or an unsupported value selects the previous mapping.
template<class Provider> static auto gts_gop_map65(Provider *provider)
 -> decltype(provider->mapDeviceMemoryWithIndex(0,kIOMapInhibitCache)) {
 unsigned requested=1;PE_parse_boot_argn("gts-fb-wc",&requested,sizeof(requested));
 unsigned selected=requested==1?kIOMapWriteCombineCache:kIOMapInhibitCache;
 auto *mapping=provider->mapDeviceMemoryWithIndex(0,selected);
 if(!mapping && requested==1){selected=kIOMapInhibitCache;mapping=provider->mapDeviceMemoryWithIndex(0,selected);}
 native_legacy_gop_cache65(requested,selected,mapping);return mapping;
}
