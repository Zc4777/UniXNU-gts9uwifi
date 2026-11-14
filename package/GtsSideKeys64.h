// SPDX-License-Identifier: BSD-2-Clause-Patent
#pragma once
#include "GtsKeyCore64.h"
// SM-X910 stock DT: PMK8550 SID0, PON_HLOS 0x1300, Power RT_STS bit7, RESIN bit6.
// Only the arbiter's observer read-command register is written; no PMIC reset/IRQ/power control writes.
struct GtsSideKeys64 {
 IOMemoryMap *coreMap=nullptr,*ownerMap=nullptr,*obsMap=nullptr;
 volatile uint32_t *core=nullptr,*owners=nullptr,*observer=nullptr;
 int volumeApid171=-1;unsigned volumeFaults171=0;
 int apid=-1;uint64_t next=0;unsigned failures=0;GtsKeyCore64 state;
 static bool map(uint64_t pa,uint64_t bytes,IOMemoryMap *&mapping,volatile uint32_t *&va) {
  IODeviceMemory *memory=IODeviceMemory::withRange(pa,bytes);
  mapping=memory?memory->map(kIOMapAnywhere|kIOMapInhibitCache):nullptr;OSSafeReleaseNULL(memory);
  va=mapping?reinterpret_cast<volatile uint32_t *>(mapping->getVirtualAddress()):nullptr;return va;
 }
 bool readAt171(int target,uint8_t address,uint8_t &value) {
  if(target<0 || !observer)return false;
  volatile uint32_t *ch=observer+(uint32_t)target*0x20/4;
  ch[0]=(1u<<27)|((uint32_t)address<<4);__asm__ volatile("dsb sy" ::: "memory");
  for(unsigned i=0;i<2000;++i){uint32_t status=ch[2];
   if(status&1){if(status&0xe)return false;value=ch[6];return true;}IODelay(1);}
  return false;
 }
 bool read(uint8_t address,uint8_t &value) {return readAt171(apid,address,value);}
 bool volumeUp171() {
  if(volumeApid171<0)return false;
  uint8_t status=1;
  if(readAt171(volumeApid171,0x10,status)){volumeFaults171=0;return !(status&1);}
  if(++volumeFaults171>=3){volumeApid171=-1;kprintf("GTSKEY171 volume-up stopped=read-fault released=1\n");}
  return false;
 }
 void close(){volumeApid171=-1;apid=-1;core=nullptr;owners=nullptr;observer=nullptr;OSSafeReleaseNULL(obsMap);OSSafeReleaseNULL(ownerMap);OSSafeReleaseNULL(coreMap);}
 bool open() {
  if(!map(0xc400000,0x3000,coreMap,core)||!map(0xc42d000,0x4000,ownerMap,owners)){close();return false;}
  uint32_t version=core[0],count=core[1]&0x7ff;
  if(version<0x70000000 || version>=0x80000000 || !count || count>1024){close();return false;}
  for(unsigned i=0;i<count;++i){uint32_t entry=core[(0x2000+4*i)/4];
   if(entry && ((entry>>8)&0xfff)==0x13 && (apid<0 || (owners[i]&7)==0))apid=(int)i;
   // PM8550 SID1 GPIO6: peripheral 0x8800 + (6-1)*0x100.
   if(entry && ((entry>>8)&0xfff)==0x18d && (volumeApid171<0 || (owners[i]&7)==0))volumeApid171=(int)i;}
  if(apid<0 || !map(0xc440000,((uint64_t)count*0x20+0xfff)&~0xfffull,obsMap,observer)){close();return false;}
  uint8_t subtype=0,status=0;
  if(!read(5,subtype)||subtype!=9||!read(0x10,status)){close();return false;}
  kprintf("GTSKEY64 ready=1 apid=%d version=%x subtype=%u status=%x read-only-pmic=1\n",apid,version,subtype,status);
  uint8_t type=0,sub=0,mode=0,enabled=0,statusUp=1;
  const bool up=readAt171(volumeApid171,4,type)&&readAt171(volumeApid171,5,sub)&&
   readAt171(volumeApid171,0x40,mode)&&readAt171(volumeApid171,0x46,enabled)&&readAt171(volumeApid171,0x10,statusUp)&&
   type==0x10&&sub>=0x10&&sub<=0x15&&(mode&3)==0&&(enabled&0x80);
  kprintf("GTSKEY171 volume-up ready=%u apid=%d type=%x subtype=%x mode=%x enabled=%x status=%x read-only-pmic=1\n",
   up,volumeApid171,type,sub,mode,enabled,statusUp);
  if(!up)volumeApid171=-1;
  return true;
 }
};
