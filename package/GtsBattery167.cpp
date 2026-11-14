// SPDX-License-Identifier: GPL-2.0-or-later
#include <IOKit/IODeviceMemory.h>
#include <IOKit/IOLib.h>
#include <IOKit/IOWorkLoop.h>
#include <IOKit/IOTimerEventSource.h>
#include <IOKit/pwr_mgt/IOPMPowerSource.h>
#include <libkern/c++/OSNumber.h>
#include <pexpert/pexpert.h>
#include "GtsGoodixCore54.h"
#include "GtsCharge175.h"

namespace {
// SM-X910 DTS: the SM5714 is on I2C hub SE8, SDA=206 and SCL=207.
constexpr uint64_t PinBase=0x0f100000+206*0x1000;
constexpr unsigned GpioOutput=1u<<9;
constexpr unsigned Charger=0x49, Gauge=0x71;
constexpr uint32_t PollMs=1000;

struct Bus {
    volatile uint32_t *pins=nullptr;
    volatile uint32_t *directPins=nullptr;
    uint32_t config[2]{}, output[2]{}, active[2]{};
    static uint64_t now(void *) {
        uint64_t ns=0;
        absolutetime_to_nanoseconds(mach_absolute_time(),&ns);
        return ns/1000;
    }
    static void delay(void *,unsigned us) { IODelay(us); }
    volatile uint32_t *pin(unsigned n) const { return pins+n*1024; }
    static bool input(void *context,unsigned n) {
        return (static_cast<Bus *>(context)->pin(n)[1]&1)!=0;
    }
    static void drive(void *context,unsigned n,bool release) {
        auto &bus=*static_cast<Bus *>(context);
        bus.pin(n)[0]=bus.active[n]|(release?0:GpioOutput);
        OSSynchronizeIO();
    }
    GtsBitBus54 wire{this,drive,input,delay,now,0,0};

    bool acquire(volatile uint32_t *base) {
        pins=base;
        for(unsigned n=0;n<2;++n) {
            config[n]=pin(n)[0];
            output[n]=pin(n)[1]&2;
            // Only the GPIO and native SE8 functions are valid for these two pins.
            if(((config[n]>>2)&15)>1 || !(pin(n)[1]&1))return false;
            active[n]=(config[n]&~(15u<<2|GpioOutput|3u|7u<<6))|3u;
        }
        for(unsigned n=0;n<2;++n) {
            drive(this,n,true);
            pin(n)[1]=0;
        }
        OSSynchronizeIO();
        return true;
    }
    void restore() {
        for(unsigned n=0;n<2;++n) {
            drive(this,n,true);
            pin(n)[1]=output[n];
            pin(n)[0]=config[n];
        }
        OSSynchronizeIO();
    }
    bool read(unsigned slave,uint8_t reg,uint8_t *out,size_t count) {
        return wire.transfer(slave,&reg,1,out,count,true,5000);
    }
    void wait(unsigned us) {IODelay(us);}
    bool write(unsigned slave,uint8_t reg,uint8_t value) {
        return wire.transfer(slave,&reg,1,&value,1,false,5000);
    }
    bool sourceVoltage(unsigned &mv,unsigned &pump) {
        if(!directPins)return false;
        Bus adc;if(!adc.acquire(directPins))return false;
        uint8_t id=0,mode=0,status=0,ctl=0,pair[2]={};
        bool changed=false;
        bool ok=adc.read(0x63,0x2b,&id,1) && (id&15)==1 &&
            adc.read(0x63,0x10,&mode,1) && adc.read(0x63,0x0a,&status,1);
        pump=mode;
        if(ok && !(mode&12) && (status&0x20)) {
            ok=adc.read(0x63,0x1c,&ctl,1);
            if(ok && (ctl&3)!=3) {
                changed=true;ok=adc.write(0x63,0x1c,ctl|3);
                if(ok)IODelay(20000);
            }
            if(ok)ok=adc.read(0x63,0x1e,pair,2);
            if(ok)mv=4096+((unsigned(pair[0])<<5)|(pair[1]>>3));
            if(changed && !adc.write(0x63,0x1c,ctl))ok=false;
        } else ok=false;
        adc.restore();return ok;
    }
    bool measurement(uint8_t address,uint16_t &out) {
        // SRAM read-window selector. Charger configuration and SRAM data are never written.
        const uint8_t selector=0x8c;
        uint8_t index[]={address,0}, data[2];
        if(!wire.transfer(Gauge,&selector,1,index,sizeof(index),false,5000) ||
           !read(Gauge,0x8d,data,sizeof(data)))return false;
        out=gts_le16(data);
        return true;
    }
};

struct Reading {
    uint32_t percent, millivolts;
    int32_t milliamps;
    bool external, charging, full;
};

__attribute__((noinline)) bool decodeBattery167(uint32_t soc,uint32_t voltage,uint32_t current,
                                                uint32_t flags,Reading &out) {
    const int mv=2700+(voltage&0x8000?-1:1)*int((voltage&0x7fff)*10/109);
    if(soc>105*256 || mv<2400 || mv>4700 || current==0xffff)return false;
    const bool external=(flags&1) && !(flags&(1<<16));
    const bool full=external && (flags&(1<<13)) && soc>=90*256;
    const int ma=(current&0x8000?-1:1)*int((current&0x7fff)*1000/2044);
    const unsigned percent=(soc+128)/256;
    out={percent>100?100:percent,unsigned(mv),ma,external,
         external && !full && (flags&(1<<11)),full};
    return true;
}
}

class GtsBattery167 final : public IOPMPowerSource {
    OSDeclareDefaultStructors(GtsBattery167)
    IOWorkLoop *workLoop=nullptr;
    IOTimerEventSource *timer=nullptr;
    IOMemoryMap *mapping=nullptr;
    IOMemoryMap *pumpMapping=nullptr;
    bool published=false,stale=false;
    unsigned failures=0, samples=0;
    Reading last{};
    GtsCharge175 charger;
    uint64_t chargeAfter=0;

    bool read(Reading &out) {
        Bus bus;
        if(!bus.acquire(reinterpret_cast<volatile uint32_t *>(mapping->getVirtualAddress())))return false;
        bus.directPins=pumpMapping?reinterpret_cast<volatile uint32_t *>(pumpMapping->getVirtualAddress()):nullptr;
        uint8_t id=0,status[2]{}, mode=0;
        uint16_t soc=0,voltage=0,current=0;
        const bool got=bus.read(Charger,0x50,&id,1) && id!=0xff &&
            bus.read(Charger,0x0d,status,2) && bus.read(Charger,0x14,&mode,1) &&
            bus.measurement(0,soc) && bus.measurement(3,voltage) && bus.measurement(5,current);
        if(got && mach_absolute_time()>=chargeAfter) {
            unsigned source=0,limit=0;int temp=-999;uint8_t q4=0;
            int result=charger.poll(bus,soc,status[0],status[1],mode,source,limit,temp,q4);
            uint8_t actualQ4=0,actualIn=0,actualFast=0;
            const bool readback=bus.read(Charger,0x13,&actualQ4,1) && bus.read(Charger,0x15,&actualIn,1) && bus.read(Charger,0x18,&actualFast,1);
            if(result!=charger.lastResult || charger.polls%10==1)
                kprintf("GTSCHG175 result=%d st=%x/%x mode=%x q4-before=%x q4=%x input=%x fast=%x io=%u source=%x target-ma=%u die-temp-x10=%d owned=%u vbus-mv=%u pump=%x cc=%x fast-ma=%u\n",
                    result,status[0],status[1],mode,q4,actualQ4,actualIn,actualFast,readback,source,limit,temp,charger.owned,charger.vbus,charger.pump,charger.cc,charger.fastMa);
            charger.lastResult=result;
            // Re-read hardware charging state after a successful restore.
            bus.read(Charger,0x0d,status,2);
        }
        bus.restore();
        if(!got)return false;
        const uint32_t flags=status[0]|uint32_t(status[1])<<8|uint32_t((mode&15)==7)<<16;
        return decodeBattery167(soc,voltage,current,flags,out);
    }
    void publish(const Reading &value) {
        setBatteryInstalled(true);
        setExternalConnected(value.external);
        setExternalChargeCapable(value.external);
        setIsCharging(value.charging);
        setCurrentCapacity(value.percent);
        setMaxCapacity(100);
        setVoltage(value.millivolts);
        setAmperage(value.milliamps);
        setTimeRemaining(0xffff);
        setAtWarnLevel(value.percent<=10);
        setAtCriticalLevel(value.percent<=2);
        const OSSymbol *key=OSSymbol::withCString("FullyCharged");
        if(key) {
            setPSProperty(key,value.full?kOSBooleanTrue:kOSBooleanFalse);
            key->release();
        }
        setProperty("GtsBatteryStale",false);
        if(!published) {
            published=true;
            registerService();
        }
        updateStatus();
    }
    void poll() {
        Reading value{};
        if(read(value)) {
            if(++samples%10==1 || !published || stale || value.percent!=last.percent ||
               value.external!=last.external || value.charging!=last.charging || value.full!=last.full)
                kprintf("GTSBAT167 valid=1 percent=%u mv=%u ma=%d external=%u charging=%u full=%u\n",
                    value.percent,value.millivolts,value.milliamps,
                    unsigned(value.external),unsigned(value.charging),unsigned(value.full));
            last=value;
            stale=false;
            failures=0;
            publish(value);
        } else {
            if(failures<4)++failures;
            if(failures<=3)kprintf("GTSBAT167 read-failed=%u published=%u\n",failures,unsigned(published));
            if(published && failures>=3 && !stale) {
                stale=true;
                setProperty("GtsBatteryStale",true);
                updateStatus();
            }
        }
        timer->setTimeoutMS(failures>=3?30000:PollMs);
    }
    static void fired(OSObject *owner,IOTimerEventSource *) {
        static_cast<GtsBattery167 *>(owner)->poll();
    }
public:
    bool start(IOService *provider) override {
        if(!IOPMPowerSource::start(provider))return false;
        IODeviceMemory *mem=IODeviceMemory::withRange(PinBase,0x2000);
        if(mem) {
            mapping=mem->map(kIOMapAnywhere|kIOMapInhibitCache);
            mem->release();
        }
        // Upstream SM8550 hub SE3: SDA22/SCL23, native mux1.
        IODeviceMemory *pumpMem=IODeviceMemory::withRange(0x0f100000+22*0x1000,0x2000);
        if(pumpMem){pumpMapping=pumpMem->map(kIOMapAnywhere|kIOMapInhibitCache);pumpMem->release();}
        workLoop=IOWorkLoop::workLoop();
        if(workLoop)timer=IOTimerEventSource::timerEventSource(this,fired);
        if(!mapping || !mapping->getVirtualAddress() || !timer ||
           workLoop->addEventSource(timer)!=kIOReturnSuccess) {
            OSSafeReleaseNULL(timer);
            OSSafeReleaseNULL(workLoop);
            OSSafeReleaseNULL(mapping);
        OSSafeReleaseNULL(pumpMapping);
            IOPMPowerSource::stop(provider);
            return false;
        }
        uint64_t delay=0;nanoseconds_to_absolutetime(60000000000ULL,&delay);
        chargeAfter=mach_absolute_time()+delay;
        kprintf("GTSCHG175 deferred-seconds=60 switching-only=1\n");
        timer->setTimeoutMS(1000);
        return true;
    }
    void stop(IOService *provider) override {
        if(timer) {
            timer->cancelTimeout();
            workLoop->removeEventSource(timer);
        }
        OSSafeReleaseNULL(timer);
        OSSafeReleaseNULL(workLoop);
        OSSafeReleaseNULL(mapping);
        OSSafeReleaseNULL(pumpMapping);
        IOPMPowerSource::stop(provider);
    }
    IOWorkLoop *getWorkLoop() const override { return workLoop; }
};

OSDefineMetaClassAndStructors(GtsBattery167,IOPMPowerSource)
__asm__(".globl _gts_battery_init167\n.set _gts_battery_init167, __GLOBAL__sub_I_GtsBattery167.cpp");

extern "C" void gts_battery_start167() {
    unsigned enabled=1;
    PE_parse_boot_argn("gts-battery",&enabled,sizeof(enabled));
    if(!enabled)return;
    IOService *provider=IOService::getResourceService();
    auto *service=new GtsBattery167;
    const bool attached=provider && service && service->init() && service->attach(provider);
    if(attached && service->start(provider)) {
        kprintf("GTSBAT167 polling=1 sda=206 scl=207\n");
        return;
    }
    if(attached)service->detach(provider);
    OSSafeReleaseNULL(service);
    kprintf("GTSBAT167 start-failed=1\n");
}

#include "GtsUserdataGpu169.h"
