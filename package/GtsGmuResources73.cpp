// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <IOKit/IODeviceMemory.h>
#include <IOKit/IOLib.h>
#include <console/serial_protos.h>
#include "NativeAdrenoGmuContext.h"
#include "NativeAdrenoSha256.h"
#include "ShengGmuCommandDb.h"
#include "ShengGmuCommandDbSource.h"
#include "GtsRailAddress80.h"
// Read-only platform input discovery, not RPMh voting or firmware startup.
static IOMemoryMap *gtsDbMap73;
static uint32_t *gtsDbCopy73;
static ShengGmuVoteInputs gtsDbInputs73;
static bool gtsDbAttempted73,gtsDbReady73;
static uint32_t be73(const uint8_t *p){return uint32_t(p[0])<<24|uint32_t(p[1])<<16|uint32_t(p[2])<<8|p[3];}
static bool gtsRail73(const char *name,const ShengGmuAux &aux){
 if(!aux.data || !aux.bytes || aux.bytes%2 || aux.bytes>512){kprintf("GTSRES73 rail=%s invalid-bytes=%llu\n",name,(uint64_t)aux.bytes);return false;}
 const unsigned count=(unsigned)(aux.bytes/2);
 for(unsigned base=0;base<count;base+=8){unsigned v[8]={};unsigned n=count-base;if(n>8)n=8;
  for(unsigned i=0;i<n;++i){unsigned at=(base+i)*2;v[i]=aux.data[at]|unsigned(aux.data[at+1])<<8;}
  kprintf("GTSRES73 rail=%s bytes=%llu first=%u count=%u values=%u/%u/%u/%u/%u/%u/%u/%u\n",name,(uint64_t)aux.bytes,base,n,v[0],v[1],v[2],v[3],v[4],v[5],v[6],v[7]);
 }
 return true;
}
static bool gtsBcm73(const char *name,const ShengGmuBcmInput &input){
 AdrenoHfiBcm b={};b.address=input.address;
 AdrenoHfiStartupStatus status=AdrenoHfiBcmAux(&b,input.aux.data,input.aux.bytes);
 kprintf("GTSRES73 bcm=%s address=%x bytes=%llu status=%u unit=%u width=%u vcd=%u\n",name,input.address,(uint64_t)input.aux.bytes,status,b.unit,b.width,b.vcd);
 return status==AdrenoHfiStartupSuccess;
}
extern "C" const ShengGmuVoteInputs *gts_gmu_resources_inputs73(void){return gtsDbReady73?&gtsDbInputs73:nullptr;}
extern "C" void gts_gmu_resources73(void){
 if(gtsDbAttempted73)return;gtsDbAttempted73=true;
 NativeAdrenoGmuPayload payloads[5]={};if(NativeAdrenoGmuContextPayloads(payloads)){kprintf("GTSRES73 stopped=no-gmu-context\n");return;}
 kprintf("GTSRES73 begin physical=%llx bytes=%u read-only=1\n",(uint64_t)SHENG_GMU_COMMAND_DB_BASE,SHENG_GMU_COMMAND_DB_BYTES);
 IODeviceMemory *memory=IODeviceMemory::withRange(SHENG_GMU_COMMAND_DB_BASE,SHENG_GMU_COMMAND_DB_BYTES);
 gtsDbMap73=memory?memory->map(kIOMapAnywhere|kIOMapWriteCombineCache|kIOMapReadOnly):nullptr;OSSafeReleaseNULL(memory);
 if(!gtsDbMap73){kprintf("GTSRES73 error=mapping\n");return;}
 gtsDbCopy73=static_cast<uint32_t *>(IOMallocZero(SHENG_GMU_COMMAND_DB_BYTES));
 if(!gtsDbCopy73){kprintf("GTSRES73 error=allocation\n");return;}
 auto source=reinterpret_cast<volatile const uint32_t *>(gtsDbMap73->getVirtualAddress());
 const unsigned words=SHENG_GMU_COMMAND_DB_BYTES/4;
 __asm__ volatile("dsb sy" ::: "memory");for(unsigned i=0;i<words;++i)gtsDbCopy73[i]=source[i];
 __asm__ volatile("dsb sy" ::: "memory");
 for(unsigned i=0;i<words;++i)if(gtsDbCopy73[i]!=source[i]){kprintf("GTSRES73 error=unstable-snapshot word=%u\n",i);return;}
 const auto data=reinterpret_cast<const uint8_t *>(gtsDbCopy73);uint8_t digest[32];NativeAdrenoSha256::hash(data,SHENG_GMU_COMMAND_DB_BYTES,digest);
 kprintf("GTSRES73 header version=%x magic=%x stable=1 sha256=%08x%08x%08x%08x%08x%08x%08x%08x\n",gtsDbCopy73[0],gtsDbCopy73[1],be73(digest),be73(digest+4),be73(digest+8),be73(digest+12),be73(digest+16),be73(digest+20),be73(digest+24),be73(digest+28));
 // Version 1 is the supported profile. Unknown versions refuse; the observed word is never echoed as an expected value.
 ShengGmuDbStatus status=ShengGmuCommandDbInputs(data,SHENG_GMU_COMMAND_DB_BYTES,1,&gtsDbInputs73);
 kprintf("GTSRES73 parser-status=%u expected-version=1 resources-retained=1\n",status);if(status!=ShengGmuDbSuccess)return;
 bool valid=gtsRail73("gfx",gtsDbInputs73.gfx);valid=gtsRail73("mx",gtsDbInputs73.mx)&&valid;valid=gtsRail73("cx",gtsDbInputs73.cx)&&valid;
 kprintf("GTSRES73 gmxc-present=%u cn0-address=%x\n",gtsDbInputs73.gmxc_present,gtsDbInputs73.cn0_address);
 if(gtsDbInputs73.gmxc_present)valid=gtsRail73("gmxc",gtsDbInputs73.gmxc)&&valid;
 valid=gtsBcm73("SH0",gtsDbInputs73.sh0)&&valid;valid=gtsBcm73("MC0",gtsDbInputs73.mc0)&&valid;valid=gtsBcm73("ACV",gtsDbInputs73.acv)&&valid;
 gtsDbReady73=valid;
 kprintf("GTSRES73 inputs-valid=%u power-votes-issued=0 firmware-started=0 acceleration=0\n",valid);
 // Snapshot/map retained: parsed auxiliary spans alias this immutable owned copy.
}

extern "C" int gts_gmu_rail_addresses80(uint32_t *mx,uint32_t *cx){
 if(!gtsDbReady73 || !gtsDbCopy73)return -1;
 return (int)gtsRailAddresses80(reinterpret_cast<const uint8_t *>(gtsDbCopy73),SHENG_GMU_COMMAND_DB_BYTES,mx,cx);
}
