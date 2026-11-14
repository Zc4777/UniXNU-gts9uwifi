// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <IOKit/IOLib.h>
#include <console/serial_protos.h>
#include "NativeAdrenoSha256.h"
#include "GtsWifiFirmware178.h"
#include "GtsWifiManifest178.h"
namespace {uint8_t *owned[4];bool attempted,ready;}
extern "C" int gts_wifi_firmware_prepare178(void) {
 if(attempted)return ready?0:-1;attempted=true;
 for(unsigned i=0;i<4;++i){const auto &f=gtsWifiFirmware178[i];
  if(size_t(f.end-f.begin)!=f.bytes)return -2;
  owned[i]=static_cast<uint8_t *>(IOMallocData(f.bytes));if(!owned[i])return -3;
  memcpy(owned[i],f.begin,f.bytes);uint8_t digest[32];NativeAdrenoSha256::hash(owned[i],f.bytes,digest);
  unsigned diff=0;for(unsigned j=0;j<32;++j)diff|=digest[j]^f.sha[j];
  kprintf("GTSWIFI178 firmware=%s bytes=%llu sha=%02x%02x%02x%02x verified=%u\n",f.name,(uint64_t)f.bytes,digest[0],digest[1],digest[2],digest[3],!diff);
  if(diff)return -4; // Retain all allocations; never pass unverified bytes.
 }
 ready=true;return 0;
}
extern "C" int gts_wifi_firmware_get178(const char *path,const uint8_t **data,size_t *n) {
 if(!ready || !path || !data || !n)return -1;
 const char *base=path;for(const char *p=path;*p;++p)if(*p=='/')base=p+1;
 for(unsigned i=0;i<4;++i)if(!strcmp(base,gtsWifiFirmware178[i].name)){*data=owned[i];*n=gtsWifiFirmware178[i].bytes;return 0;}
 return -1;
}
