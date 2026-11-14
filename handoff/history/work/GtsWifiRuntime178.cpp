// SPDX-License-Identifier: BSD-2-Clause-Patent
// Board callbacks for pinned Ath12kWifi. The original Linux stack owns MHI,
// QRTR/QMI and radio initialization. This stage verifies a real radio scan.
#include <IOKit/IOLib.h>
#include <IOKit/IODeviceTreeSupport.h>
#include <libkern/c++/OSData.h>
#include <kern/thread.h>
#include <kern/cpu_data.h>
#include <console/serial_protos.h>
#include "NativeAdrenoSha256.h"
#include "nw_abi.h"
#include "GtsWifiDma178.h"
#include "GtsWifiFirmware178.h"
extern "C" int armcpu_spi_attach(uint32_t,bool,void (*)(void *),void *,uint32_t *,uint64_t *) __attribute__((weak_import));
namespace {
volatile uint32_t *cfg,*dbi;uint32_t pcieCap,msiCap;
volatile uint32_t msiPending,msiWake,msiCount,msiBits;bool msiAttached;
GtsWifiDma178 dma;
// Size-aligned, coalescing block allocator from UniXNU-sheng's board adapter.
constexpr unsigned kArenaBlocks=16384;
struct Arena {uint8_t *va;uint64_t iova;size_t bytes;struct Block {uint32_t off,size;bool used;} *blocks;unsigned count;size_t used,peak;unsigned failures;} gArena;
void pLog(int,const char *);
void *arenaAlloc(size_t n,uint64_t *bus) {
 if(!n || n>gArena.bytes || n>UINT32_MAX-4095)return nullptr;
 n=(n+63)&~size_t(63);if(n>=4096)n=(n+4095)&~size_t(4095);
 uint32_t align=64;if(n>=4096){align=4096;while(align<n)align<<=1;}
 for(unsigned i=0;i<gArena.count;++i){auto &b=gArena.blocks[i];if(b.used)continue;
  uint32_t start=(b.off+align-1)&~(align-1),pad=start-b.off;if(b.size<pad+n)continue;
  bool tail=b.size>pad+n;unsigned extra=(pad?1u:0u)+(tail?1u:0u);if(gArena.count+extra>kArenaBlocks)continue;
  auto whole=b;memmove(&gArena.blocks[i+extra],&gArena.blocks[i],(gArena.count-i)*sizeof(Arena::Block));gArena.count+=extra;
  unsigned at=i;if(pad)gArena.blocks[at++]={whole.off,pad,false};gArena.blocks[at]={start,uint32_t(n),true};
  if(tail)gArena.blocks[at+1]={start+uint32_t(n),whole.size-pad-uint32_t(n),false};
  uint8_t *p=gArena.va+start;gArena.used+=n;if(gArena.used>gArena.peak)gArena.peak=gArena.used;bzero(p,n);gts_wifi_dma_sync178(gArena.iova+start,n,0);if(bus)*bus=gArena.iova+start;return p;
 }
 ++gArena.failures;kprintf("GTSWIFI178 dma-full want=%llu used=%llu blocks=%u\n",(uint64_t)n,(uint64_t)gArena.used,gArena.count);return nullptr;
}
void arenaFree(void *p) {
 uintptr_t a=uintptr_t(p),base=uintptr_t(gArena.va);if(!p || a<base || a-base>=gArena.bytes)return;
 uint32_t off=uint32_t(a-base);
 for(unsigned i=0;i<gArena.count;++i){auto &b=gArena.blocks[i];if(b.off!=off || !b.used)continue;
  gArena.used-=b.size;b.used=false;
  if(i+1<gArena.count && !gArena.blocks[i+1].used){b.size+=gArena.blocks[i+1].size;memmove(&gArena.blocks[i+1],&gArena.blocks[i+2],(gArena.count-i-2)*sizeof(Arena::Block));--gArena.count;}
  if(i && !gArena.blocks[i-1].used){gArena.blocks[i-1].size+=b.size;memmove(&gArena.blocks[i],&gArena.blocks[i+1],(gArena.count-i-1)*sizeof(Arena::Block));--gArena.count;}return;
 }
}
void *hAlloc(size_t n){if(n>SIZE_MAX-16)return nullptr;uint8_t *p=static_cast<uint8_t *>(IOMallocData(n+16));if(!p)return nullptr;*reinterpret_cast<size_t *>(p)=n+16;return p+16;}
void hFree(void *p){if(p){uint8_t *base=static_cast<uint8_t *>(p)-16;IOFreeData(base,*reinterpret_cast<size_t *>(base));}}
void *pDmaAlloc(size_t n,uint64_t *bus){return arenaAlloc(n,bus);}
void pDmaFree(size_t,void *p,uint64_t){arenaFree(p);}
uint64_t pDmaMap(void *p,size_t n,int){uintptr_t a=uintptr_t(p),base=uintptr_t(gArena.va);if(!n || a<base || n>gArena.bytes || a-base>gArena.bytes-n)return 0;return gArena.iova+(a-base);}
uint64_t nowNs(){uint64_t n=0;absolutetime_to_nanoseconds(mach_absolute_time(),&n);return n;}
uint64_t bootNs(){uint64_t n=0;absolutetime_to_nanoseconds(mach_continuous_time(),&n);return n;}
uint64_t nowMs(){return nowNs()/1000000;}
void sleepMs(unsigned n){IOSleep(n);}
void busyDelay(unsigned n){IODelay(n);}
void pLog(int level,const char *line) {
 static char history[16][192];static unsigned at;
 for(auto &h:history)if(!strncmp(h,line,sizeof(h)))return;
 strlcpy(history[at++%16],line,sizeof(history[0]));kprintf("GTSWIFI178 driver level=%d %s\n",level,line);
}
__attribute__((noreturn)) void park(const char *why) {
 gts_wifi_quiesce178();kprintf("GTSWIFI178 stopped=%s stage=%u error=%d retained=1\n",why,nw_wifi_stats.stage,nw_wifi_stats.last_err);
 for(;;)IOSleep(1000);
}
void halt(){park("module-halt");}
void poll() {
 // Also reached from nested firmware completion waits, before the outer
 // worker regains control. Do not continue MMIO dispatch after a DMA fault.
 if(gts_wifi_dma_failed178())park("dma-fault");
 nw_wifi_irq_mode(msiAttached);uint32_t pending=__atomic_exchange_n(&msiPending,0u,__ATOMIC_ACQ_REL);if(pending)nw_wifi_irq_pending(pending);nw_wifi_poll();
}
bool findCaps() {
 uint32_t cap=cfg[0x34/4]&255;uint64_t visited=0;
 for(unsigned n=0;cap && n<48;++n){if(cap<0x40 || cap>0xfc || (cap&3) || (visited&(1ull<<(cap/4))))return false;visited|=1ull<<(cap/4);uint32_t v=cfg[cap/4];if((v&255)==0x10)pcieCap=cap;if((v&255)==5)msiCap=cap;cap=(v>>8)&255;}
 return !cap && pcieCap && msiCap;
}
bool cfgOffset(int off,int size,uint32_t &o) {
 o=uint32_t(off);if(o&0x80000000u){if(!pcieCap)return false;o=(o&0x7fffffffu)+pcieCap;}
 return (size==1 || size==2 || size==4) && !(o&(size-1)) && o<=0x1000-unsigned(size);
}
int cfgRead(int off,int size,uint32_t *v){uint32_t o;if(!v || !cfgOffset(off,size,o))return -1;uint32_t w=cfg[(o&~3u)/4];*v=size==4?w:(w>>((o&3)*8))&(size==2?0xffff:0xff);return 0;}
int cfgWrite(int off,int size,uint32_t v){uint32_t o;if(!cfgOffset(off,size,o))return -1;if(size==4)cfg[o/4]=v;else{unsigned shift=(o&3)*8,mask=(size==2?0xffffu:255u)<<shift;cfg[(o&~3u)/4]=(cfg[(o&~3u)/4]&~mask)|((v<<shift)&mask);}__asm__ volatile("dsb sy":::"memory");return 0;}
int msiTarget(uint32_t *lo,uint32_t *hi,uint32_t *data){if(!lo || !hi || !data)return -1;*lo=uint32_t(dma.iova);*hi=uint32_t(dma.iova>>32);*data=0;return 0;}
void msiIrq(void *) {
 uint32_t s=dbi[0x830/4];if(s)dbi[0x830/4]=s;
 static unsigned empty=0;empty=s?0:empty+1;if(empty>128){dbi[0x828/4]=0;dbi[0x82c/4]=0xffffffffu;msiAttached=false;}
 msiCount=msiCount+1;msiBits=msiBits|s;__atomic_fetch_or(&msiPending,s,__ATOMIC_RELEASE);
 __atomic_store_n(&msiWake,1u,__ATOMIC_RELEASE);thread_wakeup(event_t(&msiWake));
}
int msiAttach() {
 dbi[0x828/4]=0;dbi[0x82c/4]=0xffffffffu;dbi[0x830/4]=0xffffffffu;
 dbi[0x820/4]=uint32_t(dma.iova);dbi[0x824/4]=uint32_t(dma.iova>>32);
 int r=armcpu_spi_attach?armcpu_spi_attach(32+141,false,msiIrq,nullptr,nullptr,nullptr):-1;
 if(!r){dbi[0x82c/4]=0;dbi[0x828/4]=0xffffffffu;msiAttached=true;}return r;
}
void msiWait(unsigned ms) {
 if(__atomic_exchange_n(&msiWake,0u,__ATOMIC_ACQ_REL))return;
 assert_wait_timeout(event_t(&msiWake),THREAD_UNINT,ms,NSEC_PER_MSEC);
 if(__atomic_exchange_n(&msiWake,0u,__ATOMIC_ACQ_REL)){clear_wait(current_thread(),THREAD_AWAKENED);return;}
 thread_block(THREAD_CONTINUE_NULL);__atomic_store_n(&msiWake,0u,__ATOMIC_RELEASE);
}
char macText[32];size_t macBytes;
bool prepareMac() {
 IORegistryEntry *chosen=IORegistryEntry::fromPath("/chosen",gIODTPlane);OSData *id=chosen?OSDynamicCast(OSData,chosen->getProperty("unique-chip-id")):nullptr;
 if(!id && chosen)id=OSDynamicCast(OSData,chosen->getProperty("serial-number"));
 uint8_t digest[32]={};bool good=id && id->getLength()>=8 && id->getLength()<=256;
 if(good){unsigned any=0;auto p=static_cast<const uint8_t *>(id->getBytesNoCopy());for(unsigned i=0;i<id->getLength();++i)any|=p[i];good=any!=0;if(good)NativeAdrenoSha256::hash(p,id->getLength(),digest);}
 OSSafeReleaseNULL(chosen);if(!good)return false;digest[0]=(digest[0]&0xfe)|2;
 macBytes=size_t(snprintf(macText,sizeof(macText),"address=%02x%02x%02x%02x%02x%02x\n",digest[0],digest[1],digest[2],digest[3],digest[4],digest[5]));return true;
}
int fwGet(const char *path,const uint8_t **data,size_t *n) {
 if(!path || !data || !n)return -1;const char *base=path;for(const char *p=path;*p;++p)if(*p=='/')base=p+1;
 if(!strcmp(base,"wlan_mac.bin")){if(!macBytes)return -1;*data=reinterpret_cast<const uint8_t *>(macText);*n=macBytes;return 0;}
 int r=gts_wifi_firmware_get178(path,data,n);if(r)kprintf("GTSWIFI178 missing-firmware=%s\n",base);return r;
}
unsigned scansDone;
void scanDone() {++scansDone;int n=nw_wifi_bss_count();kprintf("GTSWIFI178 scan-done=%u bss=%d\n",scansDone,n);
 unsigned bands[3]={};for(int i=0;i<n;++i){nw_bss_info b={};if(!nw_wifi_bss_get(i,&b))++bands[b.freq_mhz<3000?0:b.freq_mhz<5925?1:2];}
 kprintf("GTSWIFI178 scan-bands 2g=%u 5g=%u 6g=%u\n",bands[0],bands[1],bands[2]);
}
}
extern "C" void gts_wifi_quiesce178(void) {
 if(dbi){dbi[0x828/4]=0;dbi[0x82c/4]=0xffffffffu;dbi[1]=(dbi[1]&0xffffu)&~4u;}
 if(cfg && cfg[0]==0x110717cbu)cfg[1]=(cfg[1]&0xffffu)&~4u;
 __asm__ volatile("dsb sy":::"memory");
}
extern "C" void gts_wifi_run178(volatile uint32_t *c,volatile uint32_t *d,volatile uint32_t *parf,volatile uint32_t *bar,size_t bytes) {
 cfg=c;dbi=d;
 if(!cfg || !dbi || !parf || !bar || bytes!=0x200000 || cfg[0]!=0x110717cbu || (cfg[1]&4) || (dbi[1]&4))park("entry-precondition");
 if(!findCaps())park("capabilities");if(!prepareMac())park("missing-stable-chip-id");
 if(gts_wifi_firmware_prepare178())park("firmware-validation");
 int r=gts_wifi_dma_prepare178(&dma);if(r){kprintf("GTSWIFI178 dma-prepare-result=%d\n",r);park("dma-prepare");}
 gArena.blocks=static_cast<Arena::Block *>(IOMallocData(kArenaBlocks*sizeof(Arena::Block)));if(!gArena.blocks)park("arena-metadata");
 gArena.va=dma.cpu;gArena.iova=dma.iova;gArena.bytes=dma.bytes;gArena.count=1;gArena.used=gArena.peak=4096;gArena.blocks[0]={4096,uint32_t(dma.bytes-4096),false};
 // qcom PCIe BDF-to-SID CRC8: endpoint 01:00.0 maps to 0x1401.
 // Root requester 0 maps to base SID 0x1400 and has no arena mapping.
 uint8_t hash=0;const uint8_t bdf[]={1,0};for(uint8_t b:bdf){hash^=b;for(unsigned i=0;i<8;++i)hash=(hash&0x80)?uint8_t((hash<<1)^7):uint8_t(hash<<1);}
 for(unsigned i=0;i<256;++i)parf[(0x2000+4*i)/4]=0;
 parf[(0x2000+4*hash)/4]=0x01000100;parf[0x2c00/4]&=~1u;__asm__ volatile("dsb sy":::"memory");
 if(parf[(0x2000+4*hash)/4]!=0x01000100 || (parf[0x2c00/4]&1) || gts_wifi_dma_observe178(true))park("sid-route-readback");
 cfgWrite(int(pcieCap+0x10),2,cfg[(pcieCap+0x10)/4]&~3u);
 int msi=msiAttach();kprintf("GTSWIFI178 msi-attach=%d polling=%u sid-hash=%u\n",msi,!msiAttached,hash);
 dbi[1]=(dbi[1]&0xffffu)|6u;cfg[1]=(cfg[1]&0xffffu)|6u;__asm__ volatile("dsb sy":::"memory");
 if((cfg[1]&6)!=6 || (dbi[1]&6)!=6)park("bus-master-readback");
 static const lx_platform platform={nowMs,sleepMs,poll,pLog,halt,hAlloc,hFree,pDmaAlloc,pDmaFree,pDmaMap,gts_wifi_dma_sync178,fwGet,nowNs,bootNs,busyDelay,_disable_preemption,_enable_preemption};
 static const nw_wifi_events events={scanDone,nullptr,nullptr,nullptr,nullptr,nullptr,nullptr};nw_wifi_set_events(&events);
 static nw_board board;board={const_cast<uint32_t *>(bar),bytes,0x1107,uint16_t(msiCap),1000,cfgRead,cfgWrite,msiTarget,nullptr,0};
 kprintf("GTSWIFI178 module-start firmware=official-HMT1.1 DMA=private-native4k scan=enabled\n");r=nw_wifi_start(&platform,&board);kprintf("GTSWIFI178 module-start-result=%d stage=%u error=%d\n",r,nw_wifi_stats.stage,nw_wifi_stats.last_err);if(r)park("module-start");
 nw_wifi_irq_mode(msiAttached);uint64_t next=0,check=0,full=0,slice=nowNs(),readyAt=0;bool powered=false,scanned=false;
 for(;;){if(gts_wifi_dma_failed178())park("dma-fault");uint64_t now=nowMs();
  if(now>=check){check=now+100;bool whole=now>=full;if(whole)full=now+1000;if(gts_wifi_dma_observe178(whole))park("dma-observation");}
  int busy=nw_wifi_step();
  if(!powered && nw_wifi_stats.stage>=4){nw_wifi_status s={};nw_wifi_status_get(&s);kprintf("GTSWIFI178 radio-ready channels=%u state=%u\n",s.channels,s.state);powered=true;readyAt=nowMs();nw_wifi_power(1);}
  if(powered && !scanned && nowMs()>=readyAt+1000){int scan=nw_wifi_scan(nullptr,0);kprintf("GTSWIFI178 scan-request=%d\n",scan);if(!scan)scanned=true;}
  if(now>=next){next=now+10000;kprintf("GTSWIFI178 worker stage=%u error=%d scans=%u bss=%u MSI=%u/%x DMA-used=%llu peak=%llu alloc-fail=%u\n",nw_wifi_stats.stage,nw_wifi_stats.last_err,nw_wifi_stats.scans,nw_wifi_stats.bss_seen,msiCount,msiBits,(uint64_t)gArena.used,(uint64_t)gArena.peak,gArena.failures);}
  if(!busy){if(msiAttached){unsigned ms=nw_wifi_wait_ms(100);if(ms)msiWait(ms);}else IOSleep(1);slice=nowNs();}
  else if(nowNs()-slice>=2000000){thread_yield_to_preemption();slice=nowNs();}
 }
}
