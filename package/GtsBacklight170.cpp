// SPDX-License-Identifier: GPL-2.0-only
// SM-X910 ANA38407 transport; CoreBrightness service contract follows
// UniXNU-sheng AppleARMBacklight.cpp (BSD-2-Clause-Patent).
#include <IOKit/IOService.h>
#include <IOKit/IOLib.h>
#include <IOKit/IODeviceMemory.h>
#include <IOKit/IOWorkLoop.h>
#include <IOKit/IOTimerEventSource.h>
#include <IOKit/IOPlatformExpert.h>
#include <libkern/c++/OSNumber.h>
#include <libkern/c++/OSDictionary.h>
#include <libkern/OSKextLib.h>
#include <mach/kmod.h>
#include <pexpert/pexpert.h>
#include <sys/proc.h>
#include "GtsDsi170.h"
extern kmod_info_t g_kernel_kmod_info;
extern "C" {volatile int32_t native_gts_backlight170[8];}
namespace {
static IOMemoryMap *mapping;
static volatile uint32_t *registers;
uint32_t readDsi(void *,uint32_t at) {return registers[at/4];}
void writeDsi(void *,uint32_t at,uint32_t value) {registers[at/4]=value;OSSynchronizeIO();}
void delayDsi(void *,unsigned us) {IODelay(us);}
const GtsDsi170 bus={nullptr,readDsi,writeDsi,delayDsi};
uint64_t nowMs() {uint64_t ns=0;absolutetime_to_nanoseconds(mach_absolute_time(),&ns);return ns/1000000;}
}
class GtsBacklight170 final : public IOService {
    OSDeclareDefaultStructors(GtsBacklight170)
    IOWorkLoop *loop=nullptr;
    IOTimerEventSource *timer=nullptr;
    IOLock *lock=nullptr;
    const OSMetaClass *appleClass=nullptr;
    uint32_t current=0,target=0,from=0,requested=0,requestedMs=0;
    uint64_t begun=0,period=0;
    bool pending=false;
    void publish() {
        OSDictionary *brightness=OSDictionary::withCapacity(3),*parameters=OSDictionary::withCapacity(1);
        OSNumber *minimum=OSNumber::withNumber(0ULL,32),*maximum=OSNumber::withNumber(2047ULL,32),*value=OSNumber::withNumber(current,32);
        if(brightness && parameters && minimum && maximum && value) {
            brightness->setObject("min",minimum);brightness->setObject("max",maximum);brightness->setObject("value",value);
            parameters->setObject("brightness",brightness);setProperty("IODisplayParameters",parameters);
        }
        OSSafeReleaseNULL(minimum);OSSafeReleaseNULL(maximum);OSSafeReleaseNULL(value);
        OSSafeReleaseNULL(brightness);OSSafeReleaseNULL(parameters);
    }
    static void tick(OSObject *object,IOTimerEventSource *source) {
        auto self=static_cast<GtsBacklight170 *>(object);
        IOLockLock(self->lock);
        if(self->pending) {
            self->from=self->current;self->target=self->requested;self->period=self->requestedMs;
            self->begun=nowMs();self->pending=false;
        }
        const uint32_t goal=self->target;const uint64_t elapsed=nowMs()-self->begun;
        uint32_t next=goal;
        if(self->period && elapsed<self->period)next=uint32_t(int64_t(self->from)+(int64_t(goal)-self->from)*int64_t(elapsed)/int64_t(self->period));
        IOLockUnlock(self->lock);
        if(next!=self->current) {
            uint32_t packet[2];gtsBrightnessPacket170(next,packet);
            int rc=gtsDsiTransfer170(bus,packet,2,false,nullptr);
            uint32_t observed=0;
            if(!rc)rc=gtsDsiReadBrightness170(bus,&observed);
            if(!rc && observed!=next)rc=-5;
            native_gts_backlight170[5]=rc;
            if(rc) {
                native_gts_backlight170[4]=native_gts_backlight170[4]+1;
                kprintf("GTSBL170 write=%u status=%d read=%u failures=%d\n",next,rc,observed,native_gts_backlight170[4]);
                return; // retain the actual last successful level, no timeout storm
            }
            self->current=observed;native_gts_backlight170[2]=observed;
            self->publish();
        }
        IOLockLock(self->lock);
        if(self->pending || self->current!=self->target)source->setTimeoutMS(16);
        IOLockUnlock(self->lock);
    }
public:
    bool startPanel(uint32_t level) {
        lock=IOLockAlloc();loop=IOWorkLoop::workLoop();timer=IOTimerEventSource::timerEventSource(this,tick);
        if(!lock || !loop || !timer || loop->addEventSource(timer)!=kIOReturnSuccess)return false;
        const OSSymbol *name=OSSymbol::withCString("AppleARMBacklight");
        appleClass=name?OSMetaClass::getMetaClassWithName(name):nullptr;OSSafeReleaseNULL(name);
        if(!appleClass){kprintf("GTSBL170 refused=AppleARMBacklight-metaclass-missing\n");return false;}
        current=target=requested=level;
        setProperty("NativeSandboxGrantProcess","backboardd");
        setProperty("backlight-control",true);setProperty("built-in",true);
        publish();registerService();
        native_gts_backlight170[0]=4;native_gts_backlight170[2]=level;
        kprintf("GTSBL170 published=1 dsi=0 level=%u max=2047 transport=FIFO metaclass=AppleARMBacklight\n",level);
        return true;
    }
    IOReturn setProperties(OSObject *object) override {
        char process[32]={};proc_name(proc_selfpid(),process,sizeof(process));
        if(strcmp(process,"backboardd"))return kIOReturnNotPrivileged;
        auto dictionary=OSDynamicCast(OSDictionary,object);if(!dictionary)return kIOReturnBadArgument;
        auto value=OSDynamicCast(OSNumber,dictionary->getObject("brightness"));if(!value)return kIOReturnSuccess;
        const int32_t signedValue=int32_t(value->unsigned32BitValue());
        auto fade=OSDynamicCast(OSNumber,dictionary->getObject("FadePeriod"));
        uint64_t ms=fade?(uint64_t(fade->unsigned32BitValue())*1000)>>16:0;if(ms>5000)ms=5000;
        IOLockLock(lock);requested=signedValue<0?0:gtsBrightness170(signedValue);requestedMs=uint32_t(ms);pending=true;
        native_gts_backlight170[1]=native_gts_backlight170[1]+1;native_gts_backlight170[3]=requested;timer->setTimeoutMS(0);IOLockUnlock(lock);
        return kIOReturnSuccess;
    }
};
// The actual original metaclass supplies CoreBrightness identification and the
// sandbox class chain, without copying or modifying any original vtable.
GtsBacklight170::MetaClass GtsBacklight170::gMetaClass;
const OSMetaClass *const GtsBacklight170::metaClass=&GtsBacklight170::gMetaClass;
const OSMetaClass *const GtsBacklight170::superClass=&IOService::gMetaClass;
GtsBacklight170::GtsBacklight170(const OSMetaClass *meta):IOService(meta) {}
GtsBacklight170::~GtsBacklight170() {}
const OSMetaClass *GtsBacklight170::getMetaClass() const {return appleClass?appleClass:&gMetaClass;}
OSMetaClassConstructorInit(GtsBacklight170,IOService, )
OSDefineDefaultStructors(GtsBacklight170,IOService)
extern "C" void gts_backlight_static170(void) __asm__("__GLOBAL__sub_I_GtsBacklight170.cpp");
extern "C" void gts_backlight_start170(void) {
    unsigned enabled=1;PE_parse_boot_argn("gts-backlight",&enabled,sizeof(enabled));
    if(!enabled || native_gts_backlight170[0])return;
    native_gts_backlight170[0]=1;
    IODeviceMemory *memory=IODeviceMemory::withRange(0x0ae94000,0x1000);
    mapping=memory?memory->map(kIOMapAnywhere|kIOMapInhibitCache):nullptr;OSSafeReleaseNULL(memory);
    if(!mapping || !mapping->getVirtualAddress()) {native_gts_backlight170[0]=-1;return;}
    registers=reinterpret_cast<volatile uint32_t *>(mapping->getVirtualAddress());
    uint32_t level=0;const int rc=gtsDsiReadBrightness170(bus,&level);
    kprintf("GTSBL170 initial status=%d level=%u ctrl=%x dma=%x trigger=%x\n",rc,level,readDsi(nullptr,4),readDsi(nullptr,0x3c),readDsi(nullptr,0x84));
    if(rc) {native_gts_backlight170[0]=-2;native_gts_backlight170[5]=rc;return;}
    void *handle=OSMetaClass::preModLoad(g_kernel_kmod_info.name);
    if(!handle) {native_gts_backlight170[0]=-3;return;}
    gts_backlight_static170();const OSReturn status=OSMetaClass::postModLoad(handle);
    if(status) {native_gts_backlight170[0]=-3;return;}
    auto service=OSTypeAlloc(GtsBacklight170);
    if(!service || !service->init() || !service->attach(IOService::getPlatform()) || !service->startPanel(level)) {
        native_gts_backlight170[0]=-4;return;
    }
    service->release();
}
