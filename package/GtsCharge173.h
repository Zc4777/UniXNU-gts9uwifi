// SPDX-License-Identifier: GPL-2.0-only
// SM5714 switching-charge restore, adapted from agcarbajo's sm5714_battery.c.
// No PD/PPS, charge-pump, float-voltage, or protection-threshold programming.
#ifndef GTS_CHARGE173_H
#define GTS_CHARGE173_H
#include <stdint.h>

struct GtsCharge173 {
    unsigned polls=0, failures=0;
    bool owned=false, thermalStop=false;
    unsigned usbRestores=0;
    unsigned vbus=0,pump=0;
    int lastResult=-99;
    static int dieTemperature(uint16_t raw) {
        int t=int((((uint64_t)(raw&0x7fff)*10)*2989)>>19);
        return raw&0x8000?-t:t;
    }
    static uint8_t input(unsigned ma) {return uint8_t((ma-100)/25);}
    static uint8_t fast(unsigned ma) {return uint8_t(7+(ma*1000-109375)/15625);}
    template<class Bus> bool update(Bus &bus,uint8_t reg,uint8_t mask,uint8_t value,unsigned slave=0x49) {
        uint8_t old=0,check=0;
        if(!bus.read(slave,reg,&old,1))return false;
        uint8_t next=(old&uint8_t(~mask))|(value&mask);
        return (next==old || bus.write(slave,reg,next)) &&
            bus.read(slave,reg,&check,1) && (check&mask)==(next&mask);
    }
    // Positive results describe observed/controlled states; negative values
    // are read/configuration failures. FG temperature is a die reading, not
    // the pack thermistor, so use reduced limits and conservative cutoffs.
    template<class Bus> int poll(Bus &bus,uint32_t soc,uint8_t st1,uint8_t st2,uint8_t mode,
                                 unsigned &source,unsigned &limit,int &temp,uint8_t &q4) {
        ++polls;source=0;limit=0;temp=-999;q4=0;
        if(!bus.read(0x49,0x13,&q4,1))return -1;
        const bool external=(st1&1) && (mode&15)!=7;
        if(!external) {
            if(owned && !update(bus,0x13,8,0))return -2;
            owned=false;return 0;
        }
        // Never turn an OTG/direct/unknown operating mode into a sink.
        if((mode&15)!=5)return 2;
        // Upstream sm5714_muic_set_otg_path(false): return D+/D- to the
        // automatic detector only while external VBUS and sink mode agree.
        uint8_t control=0,sw=0;
        if(!bus.read(0x25,5,&control,1) || !bus.read(0x25,6,&sw,1))return -12;
        if((control&2) || (sw&0xbf)) {
            if(!update(bus,6,0xbf,0,0x25) || !update(bus,5,2,0,0x25))return -13;
            ++usbRestores;
        }
        vbus=0;pump=0;
        if(!bus.sourceVoltage(vbus,pump) || vbus<4500 || vbus>5500 || (pump&12)) {
            if(owned)update(bus,0x13,8,0);
            owned=false;return 8;
        }
        uint16_t raw=0;
        if(!bus.measurement(7,raw) || raw==0xffff) {
            if(owned)update(bus,0x13,8,0);
            return -3;
        }
        temp=dieTemperature(raw);
        if(temp<-200 || temp>900) {
            if(owned)update(bus,0x13,8,0);
            return -4;
        }
        if(temp<50 || temp>=450)thermalStop=true;
        else if(temp>=80 && temp<380)thermalStop=false;
        if(thermalStop) {
            if(!update(bus,0x13,8,0))return -5;
            owned=false;return 3;
        }
        // Preserve termination; battery-full is never forced back to charge.
        if((st2&0x20) && soc>=90u*256)return 4;
        uint8_t type=0;
        if(!bus.read(0x25,7,&type,1)) {
            if(owned)update(bus,0x13,8,0);
            return -6;
        }
        source=type;
        // Upstream: CDP 1500, DCP 1800; cap all identified chargers at1500.
        // SDP/unknown is always500. No retained Type-C/PD contract is assumed.
        limit=(type&8)?1500:(type&3)?500:(type&0xf4)?1500:500;
        if(temp>=400)limit=500;
        if((q4&8) && !owned)return 5; // leave an existing charging owner alone
        if((q4&8) && owned) {
            uint8_t in=0,fc=0;
            if(!bus.read(0x49,0x15,&in,1) || !bus.read(0x49,0x18,&fc,1))return -7;
            if((in&0x7f)==input(limit) && fc==fast(limit))return 6;
        }
        // Lower the input limit before closing Q4, as in the Samsung path.
        if(!update(bus,0x15,0x7f,input(500)))return -8;
        if(!update(bus,0x18,0xff,fast(limit)))return -9;
        if(limit>500)bus.wait((limit-500+249)/250*1000);
        if(!update(bus,0x13,8,8))return -10;
        owned=true;
        if(!update(bus,0x15,0x7f,input(limit))) {
            update(bus,0x13,8,0);owned=false;return -11;
        }
        return 7;
    }
};
#endif
