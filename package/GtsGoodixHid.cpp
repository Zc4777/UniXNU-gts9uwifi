// SPDX-License-Identifier: GPL-2.0-or-later
// Descriptor derived from BSD-2-Clause-Patent UniXNU ShengHidInput 71a40e76.
// Gts9uwifi GPIO I2C bring-up. Hardware coordinates/protocol helpers are GPL-2.0-or-later.
#include "OriginalHidDeviceABI.h"
#include "GtsGoodixCore54.h"
#include "GtsTouchPower55.h"
#include "GtsHidMatching58.h"
#include <IOKit/IOCatalogue.h>
#include <libkern/c++/OSUnserialize.h>
#include <IOKit/IOBufferMemoryDescriptor.h>
#include <IOKit/IOWorkLoop.h>
#include <IOKit/IOLib.h>
#include <IOKit/IOMessage.h>
#include <IOKit/IODeviceMemory.h>
#include <IOKit/IODeviceTreeSupport.h>
#include <libkern/c++/OSString.h>
#include <libkern/c++/OSSymbol.h>
#include <libkern/c++/OSNumber.h>
#include <libkern/c++/OSIterator.h>
#include <libkern/c++/OSKext.h>
#include <kern/thread.h>
#include <kern/clock.h>
#include <mach/kmod.h>
#include <pexpert/pexpert.h>
#include "GtsSideKeys64.h"
extern "C" kmod_info_t g_kernel_kmod_info;
extern "C" kern_return_t OSKextLoadKextWithIdentifier(const char *);
extern "C" void gts_gpu_dcvs_touch164(void);

// Ten-finger descriptor from the reviewed ShengHidInput 71a40e76, with the same report format.
#define FINGER54 \
 0x09,0x22,0xa1,0x02,0x09,0x42,0x15,0,0x25,1,0x75,1,0x95,1,0x81,2,0x09,0x47,0x81,2,0x75,6,0x95,1,0x81,3, \
 0x09,0x51,0x75,8,0x95,1,0x15,0,0x26,0xff,0,0x81,2,0x05,1,0x09,0x30,0x15,0,0x26,0xff,0x7f,0x75,0x10,0x95,1,0x81,2,0x09,0x31,0x81,2,0x05,0x0d,0xc0,
static const uint8_t descriptor54[]={0x05,0x0d,0x09,4,0xa1,1,0x85,3,
 FINGER54 FINGER54 FINGER54 FINGER54 FINGER54 FINGER54 FINGER54 FINGER54 FINGER54 FINGER54
 0x09,0x54,0x75,8,0x95,1,0x15,0,0x26,0xff,0,0x81,2,0xc0};
class NativeHidInput:public IOHIDDevice {
 OSDeclareDefaultStructors(NativeHidInput)
 IOWorkLoop *loop=nullptr;
 unsigned reports=0;unsigned prev=0;GtsContact54 last[10]={};
public:
 bool sidekeys64=false;
 IOWorkLoop *getWorkLoop() const override {return loop;}
 OSString *newTransportString() const override {return OSString::withCString(sidekeys64?"SPMI":"I2C");}
 OSString *newProductString() const override {return OSString::withCString(sidekeys64?"Gts9uwifi physical side keys":"Gts9uwifi Goodix touchscreen");}
 IOReturn newReportDescriptor(IOMemoryDescriptor **out) const override {
  if(!out)return kIOReturnBadArgument;*out=sidekeys64?IOBufferMemoryDescriptor::withBytes(gts_key_descriptor64,sizeof(gts_key_descriptor64),kIODirectionNone):IOBufferMemoryDescriptor::withBytes(descriptor54,sizeof(descriptor54),kIODirectionNone);return *out?kIOReturnSuccess:kIOReturnNoMemory;
 }
 bool start(IOService *parent) override {
  loop=IOWorkLoop::workLoop();if(!loop)return false;
  setProperty("HIDDefaultBehavior",true);setProperty("Built-In",true);if(!sidekeys64){setProperty("DisplayIntegrated",true);setProperty("DigitizerCollectionDispatch",true);}
  return IOHIDDevice::start(parent);
 }
 void stop(IOService *p) override {IOHIDDevice::stop(p);}
 void free() override {OSSafeReleaseNULL(loop);IOHIDDevice::free();}
 static IORegistryEntry *eventDriver(IORegistryEntry *parent,unsigned depth) {
  if(!depth)return nullptr;OSIterator *it=parent->getChildIterator(gIOServicePlane);if(!it)return nullptr;IORegistryEntry *found=nullptr;
  while(OSObject *o=it->getNextObject()){IORegistryEntry *e=OSDynamicCast(IORegistryEntry,o);if(!e)continue;found=!strcmp(e->getMetaClass()->getClassName(),"GtsHidEdge59")?e:eventDriver(e,depth-1);if(found)break;}
  it->release();return found;
 }
 static void classify(IORegistryEntry *entry) {
  if(entry->getProperty("GtsTouchClassified56"))return;
  bool ok=entry->setProperty("Built-In",true);ok=entry->setProperty("DisplayIntegrated",true)&&ok;
  ok=entry->setProperty("PrimaryUsagePage",0x0d,32)&&ok;ok=entry->setProperty("PrimaryUsage",4,32)&&ok;
  if(ok){entry->setProperty("GtsTouchClassified56",true);
   // Re-announce this owned service after classification, without replacing or terminating it.
   if(IOService *service=OSDynamicCast(IOService,entry))if(entry->metaCast("IOHIDEventService")){
    service->messageClients(kIOMessageServicePropertyChange);
    service->registerService(kIOServiceAsynchronous);
    kprintf("GTSTOUCH59 republish=1 class=%s id=%llu\n",entry->getMetaClass()->getClassName(),entry->getRegistryEntryID());
   }
  }
  kprintf("GTSTOUCH59 classify class=%s ok=%u\n",entry->getMetaClass()->getClassName(),ok);
 }
 static void classifyTree(IORegistryEntry *entry,unsigned depth) {
  if(!depth)return;
  if(entry->metaCast("IOHIDEventService") || entry->metaCast("IOHIDInterface"))classify(entry);
  OSIterator *it=entry->getChildIterator(gIOServicePlane);if(!it)return;
  while(OSObject *o=it->getNextObject())if(IORegistryEntry *e=OSDynamicCast(IORegistryEntry,o))classifyTree(e,depth-1);
  it->release();
 }
 static void tree(IORegistryEntry *entry,unsigned depth,unsigned &left) {
  if(depth>5 || !left)return;--left;
  OSNumber *page=OSDynamicCast(OSNumber,entry->getProperty("PrimaryUsagePage"));OSNumber *usage=OSDynamicCast(OSNumber,entry->getProperty("PrimaryUsage"));
  IOService *service=OSDynamicCast(IOService,entry);
  kprintf("GTSTOUCH59 tree depth=%u class=%s built-in=%u display=%u usage=%u/%u open=%u id=%llu\n",depth,entry->getMetaClass()->getClassName(),entry->getProperty("Built-In")==kOSBooleanTrue,entry->getProperty("DisplayIntegrated")==kOSBooleanTrue,page?page->unsigned32BitValue():0,usage?usage->unsigned32BitValue():0,service?service->isOpen():0,entry->getRegistryEntryID());
  if(depth<=1){OSString *product=OSDynamicCast(OSString,entry->getProperty("Product"));OSString *transport=OSDynamicCast(OSString,entry->getProperty("Transport"));kprintf("GTSTOUCH59 match product=%s transport=%s\n",product?product->getCStringNoCopy():"none",transport?transport->getCStringNoCopy():"none");}
  OSIterator *it=entry->getChildIterator(gIOServicePlane);if(!it)return;while(OSObject *o=it->getNextObject())if(IORegistryEntry *e=OSDynamicCast(IORegistryEntry,o))tree(e,depth+1,left);it->release();
 }
 bool ready() {
  IORegistryEntry *e=eventDriver(this,4);if(!e || !isOpen())return false;
  if(sidekeys64){if(!getProperty("GtsKeysReady64")){setProperty("GtsKeysReady64",true);kprintf("GTSKEY64 parser-ready=1 product=physical-side-keys\n");}return true;}
  classifyTree(this,5);
  if(!getProperty("GtsTouchTree56")){unsigned left=32;tree(this,0,left);setProperty("GtsTouchTree56",true);kprintf("GTSTOUCH59 report-chain-open=1 parser=%s\n",e->getMetaClass()->getClassName());}
  return true;
 }
 static IOReturn sendAction(OSObject *owner,void *points,void *count,void *,void *) {
  NativeHidInput *self=OSDynamicCast(NativeHidInput,owner);if(!self)return kIOReturnBadArgument;
  return self->sendNow(static_cast<const GtsContact54 *>(points),static_cast<unsigned>(reinterpret_cast<uintptr_t>(count)));
 }
 IOReturn send(const GtsContact54 *points,unsigned count) {
  return loop?loop->runAction(sendAction,this,const_cast<GtsContact54 *>(points),reinterpret_cast<void *>(uintptr_t(count))):kIOReturnNotReady;
 }
 static IOReturn keysAction64(OSObject *owner,void *mask,void *,void *,void *) {
  NativeHidInput *self=OSDynamicCast(NativeHidInput,owner);if(!self || !self->sidekeys64)return kIOReturnBadArgument;
  uint8_t report[2]={2,(uint8_t)(reinterpret_cast<uintptr_t>(mask)&0xe)};
  IOBufferMemoryDescriptor *b=IOBufferMemoryDescriptor::withBytes(report,sizeof(report),kIODirectionNone);
  IOReturn rc=b?self->handleReport(b,0,0):kIOReturnNoMemory;OSSafeReleaseNULL(b);return rc;
 }
 IOReturn sendKeys64(uint8_t mask){return loop?loop->runAction(keysAction64,this,reinterpret_cast<void *>(uintptr_t(mask))):kIOReturnNotReady;}
 IOReturn sendNow(const GtsContact54 *points,unsigned count) {
  if(count>10)return kIOReturnBadArgument;
  uint8_t report[62]={3};unsigned n=0,mask=0;
  for(unsigned i=0;i<count;++i)mask|=1u<<points[i].id;
  // One record for each real active or lifting identifier (maximum ten identifiers).
  for(unsigned id=0;id<10;++id){const GtsContact54 *p=nullptr;bool down=false;
   for(unsigned i=0;i<count;++i)if(points[i].id==id){p=&points[i];down=true;break;}
   if(!p && (prev&(1u<<id)))p=&last[id];if(!p)continue;
   uint8_t *f=report+1+6*n++;unsigned x=p->x*32767/2959,y=p->y*32767/1847;
   f[0]=down?3:2;f[1]=id;f[2]=x;f[3]=x>>8;f[4]=y;f[5]=y>>8;if(down)last[id]=*p;
  }
  if(!n)return kIOReturnSuccess;report[61]=n;
  IOBufferMemoryDescriptor *b=IOBufferMemoryDescriptor::withBytes(report,sizeof(report),kIODirectionNone);
  IOReturn rc=b?handleReport(b,0,0):kIOReturnNoMemory;OSSafeReleaseNULL(b);
  if (!rc) {
   prev = mask;
   if (count) {
    gts_gpu_dcvs_touch164();
   }
  }
  if(reports++<24 || (rc && reports%100==0))kprintf("GTSTOUCH59 hid=%x count=%u records=%u seq=%u xy=%u/%u\n",rc,count,n,reports,count?points[0].x:0,count?points[0].y:0);return rc;
 }
};
OSDefineMetaClassAndStructors(NativeHidInput,IOHIDDevice)
__asm__(".globl _gts_touch_static_init54\n.set _gts_touch_static_init54, __GLOBAL__sub_I_GtsGoodixHid.cpp");
extern "C" void gts_touch_static_init54(void);
namespace {
struct Pin54 {
 IOMemoryMap *map=nullptr;volatile uint32_t *r=nullptr;uint32_t ctl=0,io=0,activeCtl=0;bool changed=false;
 bool open(unsigned gpio){IODeviceMemory *m=IODeviceMemory::withRange(0x0f100000ULL+gpio*0x1000,0x1000);if(!m)return false;map=m->map(kIOMapAnywhere|kIOMapInhibitCache);m->release();if(!map)return false;r=(volatile uint32_t *)map->getVirtualAddress();ctl=r[0];io=r[1];return true;}
 void put(unsigned word,uint32_t value){r[word]=value;__asm__ volatile("dsb sy":::"memory");}
 bool gpio(bool strong=true){unsigned func=(ctl>>2)&15;if(func>1)return false;changed=true;
  // Linux pinctrl-sm8550/msm: pull[1:0]=3, I2C strong pull-up bit13; drive[8:6]=0 (2mA).
  activeCtl=(ctl&~(15u<<2|1u<<9|7u<<6|3u|1u<<13))|3u|(strong?1u<<13:0);
  put(0,activeCtl);put(1,io&~2u);return (r[0]&(15u<<2|1u<<9|7u<<6|3u|1u<<13))==(activeCtl&(15u<<2|1u<<9|7u<<6|3u|1u<<13));}
 bool resetLow(){if(((ctl>>2)&15)!=0)return false;changed=true;activeCtl=ctl&~(15u<<2|1u<<9);put(0,activeCtl);put(1,io&~2u);put(0,activeCtl|1u<<9);return (r[0]&(15u<<2|1u<<9))==(1u<<9);}
 bool resetHigh(){put(1,2);put(0,activeCtl|1u<<9);return (r[1]&2)&&(r[0]&(1u<<9));}
 void line(bool release){put(0,activeCtl|(release?0:1u<<9));}
 bool get()const{return (r[1]&1)!=0;}
 void restore(){if(r && changed){put(0,r[0]&~(1u<<9));put(1,io&2u);put(0,ctl);}OSSafeReleaseNULL(map);r=nullptr;}
};
static uint64_t now54(void *) {uint64_t ns;absolutetime_to_nanoseconds(mach_absolute_time(),&ns);return ns/1000;}
static void delay54(void *,unsigned us){uint64_t f,t,n;__asm__ volatile("mrs %0,cntfrq_el0":"=r"(f));__asm__ volatile("isb\n mrs %0,cntpct_el0":"=r"(t));uint64_t ticks=(f*us+999999)/1000000;do{__asm__ volatile("isb\n mrs %0,cntpct_el0":"=r"(n));}while(n-t<ticks);}
struct Session54 {Pin54 pins[2],irq,reset;GtsBitBus54 bus;GtsLayout54 layout;NativeHidInput *hid=nullptr,*keyHid64=nullptr;GtsSideKeys64 keys64;};
static void set54(void *ctx,unsigned pin,bool release){((Session54 *)ctx)->pins[pin].line(release);}
static bool get54(void *ctx,unsigned pin){return ((Session54 *)ctx)->pins[pin].get();}
// Match the primary I2C driver's <=256-byte register transfer limit; use 128-byte chunks.
static bool read54(Session54 *s,uint32_t address,uint8_t *data,size_t length) {
 while(length){size_t n=length>128?128:length;if(!s->bus.access(address,data,n,true))return false;address+=n;data+=n;length-=n;}return true;
}
struct PowerMap55 {
 IOMemoryMap *map=nullptr;volatile uint32_t *base=nullptr;
 bool open(uint64_t phys,uint64_t bytes){IODeviceMemory *m=IODeviceMemory::withRange(phys,bytes);if(!m)return false;map=m->map(kIOMapAnywhere|kIOMapInhibitCache);m->release();base=map?(volatile uint32_t *)map->getVirtualAddress():nullptr;return base;}
 ~PowerMap55(){OSSafeReleaseNULL(map);}
 uint32_t read(unsigned off){return base[off/4];}
 void write(unsigned off,uint32_t value){base[off/4]=value;__asm__ volatile("dsb sy":::"memory");}
};
static bool power55(Session54 *s){
 PowerMap55 db,rsc;if(!db.open(0x81c60000ULL,0x20000)||!rsc.open(0x17a20000ULL,0x10000))return false;
 // This runs only after a real display frame: root UFS initialization and its single RPMh restore have completed.
 GtsPowerTrace55 rails[2];for(unsigned i=0;i<2;++i)if(!findGtsPowerResource55([&](unsigned o){return db.read(o);},i?14:12,rails[i])){kprintf("GTSTOUCH59 power-resource rail=%u missing=1\n",i?14:12);return false;}
 if(!s->reset.resetLow())return false;IOSleep(2);
 for(unsigned i=0;i<2;++i){bool ok=restoreGtsTouchPower55([&](unsigned o){return rsc.read(o);},[&](unsigned o,uint32_t v){rsc.write(o,v);},[](){IODelay(10);},rails[i]);
  kprintf("GTSTOUCH59 power rail=%u addr=%x phase=%u vote=%u slot=%u index=%u guard=%u command=%x ok=%u\n",rails[i].rail,rails[i].address,rails[i].phase,rails[i].vote,rails[i].slot,rails[i].index,rails[i].guard,rails[i].command,ok);
  if(!ok)return false;
 }
 IOSleep(15);if(!s->reset.resetHigh())return false;IOSleep(100);kprintf("GTSTOUCH59 reset released=1\n");return true;
}
extern "C" void gts_edge_static_init59(void);
static bool registerParser58(){
 const OSSymbol *baseName=OSSymbol::withCString("IOHIDEventDriver");const OSMetaClass *base=baseName?OSMetaClass::getMetaClassWithName(baseName):nullptr;OSSafeReleaseNULL(baseName);
 if(!base || base->getClassSize()!=264){kprintf("GTSEDGE59 base-size=%u refused=1\n",base?base->getClassSize():0);return false;}
 void *handle=OSMetaClass::preModLoad(g_kernel_kmod_info.name);if(!handle)return false;
 gts_edge_static_init59();int meta=OSMetaClass::postModLoad(handle);kprintf("GTSEDGE59 meta=%d base-size=%u\n",meta,base->getClassSize());if(meta)return false;
 OSString *error=nullptr;OSObject *object=OSUnserializeXML(gts_hid_matching58,&error);OSArray *drivers=OSDynamicCast(OSArray,object);
 bool ownerOK=false;
 if(drivers && drivers->getCount()==2){ownerOK=true;for(unsigned i=0;i<2;++i){OSDictionary *rule=OSDynamicCast(OSDictionary,drivers->getObject(i));OSString *owner=OSString::withCString(g_kernel_kmod_info.name);ownerOK=rule&&owner&&rule->setObject("CFBundleIdentifier",owner)&&ownerOK;OSSafeReleaseNULL(owner);}}
 bool ok=ownerOK && gIOCatalogue && gIOCatalogue->addDrivers(drivers,false);
 kprintf("GTSTOUCH59 parser-personality=%u owner=%s error=%s\n",ok,g_kernel_kmod_info.name,error?error->getCStringNoCopy():"none");OSSafeReleaseNULL(error);OSSafeReleaseNULL(object);return ok;
}
extern "C" volatile uint32_t native_legacy_transfer_calls;
static void run54(void *,wait_result_t) {
 Session54 *s=new Session54;uint8_t fw[28]={},info[1024]={},ev[170]={};unsigned stage=0;int error=0;
 if(!s){kprintf("GTSTOUCH59 error=allocation\n");thread_terminate(current_thread());return;}
 s->bus={s,set54,get54,delay54,now54,0,0};
 unsigned waits=0;while(!native_legacy_transfer_calls && waits++<2400)IOSleep(100);
 if(!native_legacy_transfer_calls){kprintf("GTSTOUCH59 no-real-display-frame timeout=1\n");delete s;thread_terminate(current_thread());return;}
 IOSleep(1000);
 do {
  stage=1;if(!s->pins[0].open(44)||!s->pins[1].open(45)||!s->irq.open(25)||!s->reset.open(24)){error=-10;break;}
  kprintf("GTSTOUCH59 pins SDA=%08x/%x SCL=%08x/%x IRQ=%08x/%x\n",s->pins[0].ctl,s->pins[0].io,s->pins[1].ctl,s->pins[1].io,s->irq.ctl,s->irq.io);
  kprintf("GTSTOUCH59 reset-before ctl=%08x io=%x\n",s->reset.ctl,s->reset.io);
  // I2C lines are open-drain; IRQ is an input. Only the separate active-low reset may be driven high after confirmed power votes.
  stage=2;if(!s->pins[0].gpio()||!s->pins[1].gpio()||!s->irq.gpio(false)){error=-11;break;}
  stage=7;if(!power55(s)){error=-22;break;}
  delay54(nullptr,100);kprintf("GTSTOUCH59 idle SDA=%u SCL=%u IRQ=%u reset=%u cfg=%x/%x\n",s->pins[0].get(),s->pins[1].get(),s->irq.get(),s->reset.get(),s->pins[0].r[0],s->pins[1].r[0]);
  stage=2;if(!s->pins[0].get()||!s->pins[1].get()){error=-12;break;}
  stage=3;if(!s->bus.access(0x10014,fw,sizeof(fw),true)){error=s->bus.error;break;}
  if(!gts_checksum54(fw,sizeof(fw))){error=-13;break;}
  kprintf("GTSTOUCH59 firmware pid=%.8s sensor=%u checksum=1\n",fw+10,fw[23]);
  if(memcmp(fw+10,"6936",4)&&memcmp(fw+10,"9916",4)){error=-14;break;}
  stage=4;if(!s->bus.access(0x10070,info,2,true)){error=s->bus.error;break;}unsigned len=gts_le16(info);
  if(len<34 || len>=1024){error=-15;break;}
  if(!read54(s,0x10070,info,len)){error=s->bus.error;break;}
  if(!gts_layout54(info,len,fw+10,s->layout)){error=-16;break;}
  kprintf("GTSTOUCH59 layout addr=%x point=%u length=%u\n",s->layout.address,s->layout.point,len);
  stage=5;kern_return_t family=OSKextLoadKextWithIdentifier("com.apple.iokit.IOHIDFamily");
  kern_return_t matching=family?family:OSKext::loadKextWithIdentifier("com.apple.iokit.IOHIDEventDriver",true,false,kOSKextExcludeNone,kOSKextExcludeNone,nullptr);
  const OSSymbol *name=OSSymbol::withCString("IOHIDDevice");
  const OSMetaClass *base=name?OSMetaClass::getMetaClassWithName(name):nullptr;OSSafeReleaseNULL(name);
  kprintf("GTSTOUCH59 family=%x matching=%x base-size=%u\n",family,matching,base?base->getClassSize():0);
  if(family||matching||!base||base->getClassSize()!=208){error=-17;break;}
  if(!registerParser58()){error=-23;break;}
  void *handle=OSMetaClass::preModLoad(g_kernel_kmod_info.name);if(!handle){error=-18;break;}
  gts_touch_static_init54();if(OSMetaClass::postModLoad(handle)){error=-19;break;}
  IOService *parent=IOService::getResourceService();s->hid=new NativeHidInput;bool attached=false,started=false;
  if(s->hid && s->hid->init() && (attached=s->hid->attach(parent)))started=s->hid->start(parent);
  if(!started){if(attached)s->hid->detach(parent);OSSafeReleaseNULL(s->hid);error=-20;break;}
  s->hid->registerService();stage=6;kprintf("GTSTOUCH59 running gpio-i2c=1 firmware-verified=1 real-events-only=1\n");
  unsigned keysEnabled64=1;PE_parse_boot_argn("gts-sidekeys",&keysEnabled64,sizeof(keysEnabled64));
  if(keysEnabled64==1 && s->keys64.open()){
   NativeHidInput *keys=new NativeHidInput;bool keysAttached=false,keysStarted=false;
   if(keys){keys->sidekeys64=true;if(keys->init()&&(keysAttached=keys->attach(parent)))keysStarted=keys->start(parent);}
   if(keysStarted){s->keyHid64=keys;keys->registerService();kprintf("GTSKEY64 registered=1 power=consumer-30 volume-down=consumer-ea volume-up=consumer-e9\n");}
   else{if(keysAttached)keys->detach(parent);OSSafeReleaseNULL(keys);s->keys64.close();kprintf("GTSKEY64 registered=0\n");}
  }else kprintf("GTSKEY64 unavailable=1 enabled=%u\n",keysEnabled64);
  unsigned reads=0,bad=0,events=0,iofail=0,errors[12]={},badLogs=0,retried=0,samples=0;uint64_t report=now54(nullptr)+10000000;
  while(true){IOSleep(10);
   uint64_t keyNow64=now54(nullptr);
   if(s->keyHid64 && s->keys64.apid>=0 && keyNow64>=s->keys64.next && s->keyHid64->ready()){
    s->keys64.next=keyNow64+20000;uint8_t physical=0,mask=0;bool valid=s->keys64.read(0x10,physical);
    if(valid)s->keys64.failures=0;else ++s->keys64.failures;
    if(s->keys64.state.sample(valid,physical,mask,s->keys64.volumeUp171())){
     IOReturn rc=s->keyHid64->sendKeys64(mask);if(rc==kIOReturnSuccess)s->keys64.state.commit(mask);
     kprintf("GTSKEY64 physical=%x mask=%x hid=%x\n",physical,mask,rc);
    }
    if(s->keys64.failures>=3){if(s->keys64.state.sent)s->keyHid64->sendKeys64(0);s->keys64.close();kprintf("GTSKEY64 stopped=read-fault cancelled-held-report=1\n");}
   }
if(!s->hid->ready()){if(now54(nullptr)>=report){kprintf("GTSTOUCH59 waiting-event-driver=1\n");report=now54(nullptr)+10000000;if(samples++<4){unsigned left=32;NativeHidInput::tree(s->hid,0,left);}}continue;}
   if(s->irq.get()){if(now54(nullptr)<report)continue;} // periodic evidence while idle; do not poll the bus unnecessarily.
   else {
    ++reads;GtsContact54 points[10];unsigned n=0,why=0,retries=0;
    int rc=gts_snapshot57([&](uint32_t addr,uint8_t *data,size_t length){return read54(s,addr,data,length);},s->layout,ev,points,n,why,retries);retried+=retries;if(why!=11)iofail=0;
    if(rc==1){iofail=0;++events;s->hid->send(points,n);}
    else if(rc<0){++bad;if(why<12)++errors[why];if(badLogs++<8)kprintf("GTSTOUCH59 bad code=%u retries=%u head=%02x/%02x/%02x/%02x p=%02x/%02x/%02x/%02x\n",why,retries,ev[0],ev[1],ev[2],ev[3],ev[8],ev[9],ev[10],ev[11]);if(why==11 && ++iofail>=3){error=s->bus.error;break;}}
    if(ev[0]){uint8_t zero=0;if(!s->bus.access(s->layout.address,&zero,1,false)){error=s->bus.error;break;}}

   }
   if(now54(nullptr)>=report){kprintf("GTSTOUCH59 sample reads=%u events=%u bad=%u retry=%u irq=%u head=%u point=%u count=%u id=%u dup=%u range=%u changed=%u bus=%u\n",reads,events,bad,retried,s->irq.get(),errors[2],errors[6],errors[5],errors[7],errors[8],errors[9],errors[10],errors[11]);report=now54(nullptr)+10000000;if(samples++<4){unsigned left=32;NativeHidInput::tree(s->hid,0,left);}}
  }
 }while(false);
 kprintf("GTSTOUCH59 stopped stage=%u error=%d\n",stage,error);
 if(s->keyHid64){s->keyHid64->sendKeys64(0);IOService *p=s->keyHid64->getProvider();s->keyHid64->stop(p);s->keyHid64->detach(p);s->keyHid64->release();}s->keys64.close();
 if(s->hid){GtsContact54 none[10];s->hid->send(none,0);IOService *p=s->hid->getProvider();s->hid->stop(p);s->hid->detach(p);s->hid->release();}
 s->pins[0].restore();s->pins[1].restore();s->irq.restore();s->reset.restore();delete s;thread_terminate(current_thread());
}
}
extern "C" void gts_goodix_start54(void) {
 unsigned enabled=1;PE_parse_boot_argn("gts-goodix",&enabled,sizeof(enabled));if(enabled!=1)return;
 static bool started;if(started)return;started=true;thread_t thread=THREAD_NULL;
 kern_return_t rc=kernel_thread_start(run54,nullptr,&thread);if(!rc)thread_deallocate(thread);kprintf("GTSTOUCH59 thread=%x\n",rc);
}
