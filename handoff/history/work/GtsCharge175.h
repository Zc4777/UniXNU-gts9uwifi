// SPDX-License-Identifier: GPL-2.0-only
// SM-X910 switching charger; register semantics from agcarbajo's
// sm5714_battery.c and sm5714_usbpd.c, revision in refs/revisions.json.
#ifndef GTS_CHARGE175_H
#define GTS_CHARGE175_H
#include <stdint.h>

struct GtsCharge175 {
    unsigned polls=0,failures=0,vbus=0,pump=0,cc=0,fastMa=0;
    unsigned ccCandidate=0,ccStable=0,ceiling=3000,cooldown=0;
    bool owned=false,thermalStop=false,pathReady=false;
    int lastResult=-99;
    static int dieTemperature(uint16_t raw) {
        int t=int((((uint64_t)(raw&0x7fff)*10)*2989)>>19);
        return raw&0x8000?-t:t;
    }
    static uint8_t input(unsigned ma){return uint8_t((ma-100)/25);}
    static uint8_t fast(unsigned ma){return uint8_t(7+(ma*1000-109375)/15625);}
    static unsigned advertised(uint8_t value) {
        // ATTACH_SOURCE describes the partner: this tablet is the sink.
        if((value&7)!=1)return 0;
        switch(value&0x18){case 8:return 1500;case 16:case 24:return 3000;default:return 500;}
    }
    template<class Bus> bool update(Bus &bus,uint8_t reg,uint8_t mask,uint8_t value,unsigned slave=0x49) {
        uint8_t old=0,check=0;
        if(!bus.read(slave,reg,&old,1))return false;
        uint8_t next=(old&uint8_t(~mask))|(value&mask);
        return (next==old || bus.write(slave,reg,next)) && bus.read(slave,reg,&check,1) && (check&mask)==(next&mask);
    }
    template<class Bus> int stop(Bus &bus,int result) {
        if(owned && !update(bus,0x13,8,0))return -2;
        owned=false;return result;
    }
    template<class Bus> int poll(Bus &bus,uint32_t soc,uint8_t st1,uint8_t st2,uint8_t mode,
                                unsigned &source,unsigned &limit,int &temp,uint8_t &q4) {
        ++polls;source=limit=fastMa=cc=0;temp=-999;q4=0;
        if(!bus.read(0x49,0x13,&q4,1))return -1;
        if(!(st1&1) || (mode&15)==7) {
            pathReady=false;ccStable=ccCandidate=0;ceiling=3000;cooldown=0;
            return stop(bus,0);
        }
        if((mode&15)!=5)return stop(bus,2);
        vbus=pump=0;
        // This policy has no PD contract. Never apply 5V limits to a retained
        // high-voltage contract, nor close Q4 behind an active charge pump.
        if(!bus.sourceVoltage(vbus,pump) || vbus<4500 || vbus>5500 || (pump&12))return stop(bus,8);
        uint16_t raw=0;
        if(!bus.measurement(7,raw) || raw==0xffff)return stop(bus,-3);
        temp=dieTemperature(raw);
        if(temp<-200 || temp>900)return stop(bus,-4);
        // Die temperature is only a conservative fallback, not pack temperature.
        if(temp<50 || temp>=450)thermalStop=true;
        else if(temp>=80 && temp<380)thermalStop=false;
        if(thermalStop)return stop(bus,3);
        if((st2&0x20) && soc>=90u*256)return 4;
        uint8_t ccValue=0,type=0;
        bool ccRead=bus.read(0x33,0x28,&ccValue,1);
        cc=ccRead?ccValue:0xff;
        if(ccRead && (ccValue&7)==2)return stop(bus,2); // partner sink; never source here
        unsigned candidate=ccRead?advertised(ccValue):0;
        if(candidate==ccCandidate){if(ccStable<2)++ccStable;}
        else{ccCandidate=candidate;ccStable=1;}
        if(!pathReady) {
            uint8_t ctrl=0,sw=0;
            if(!bus.read(0x25,5,&ctrl,1) || !bus.read(0x25,6,&sw,1))return stop(bus,-12);
            // Only restore the documented retained USB/OTG override. Preserve
            // unrelated accessory routing. Automatic BC1.2 detects a new cable.
            if((sw&0xbf)!=0 && (sw&0xbf)!=0x89)return stop(bus,2);
            if((ctrl&2) || (sw&0xbf)) {
                if(!update(bus,6,0xbf,0,0x25) || !update(bus,5,2,0,0x25))return stop(bus,-13);
                pathReady=true;return 9; // allow BC1.2 to settle before classifying
            }
            pathReady=true;
        }
        if(!bus.read(0x25,7,&type,1))return stop(bus,-6);
        source=type;
        unsigned inputMa=(type&8)?1500:(type&3)?500:(type&0xf4)?1800:500;
        unsigned chargeMa=(inputMa==1800)?2100:inputMa;
        if(ccStable>=2 && candidate>=1500){inputMa=candidate;chargeMa=2100;}
        // A changing or unreadable CC advertisement cannot retain a high
        // Type-C current based on a previous attachment.
        // Default Rp does not override a positively identified BC1.2 DCP/CDP.
        // An A-to-C charger may advertise default Rp yet support its BC1.2 limit.
        uint8_t in=0,fc=0;
        if(!bus.read(0x49,0x15,&in,1) || !bus.read(0x49,0x18,&fc,1))return stop(bus,-7);
        unsigned current=100+25*(in&0x7f);
        if(cooldown)--cooldown;
        if(owned && vbus<4700 && current>500){ceiling=current-250;cooldown=30;}
        else if(!cooldown && ceiling<3000)ceiling+=250;
        if(inputMa>ceiling)inputMa=ceiling;
        // Raise input in 250mA steps with a fresh voltage sample per second;
        // decreases in advertised capability take effect immediately.
        if(inputMa>current+250)inputMa=current+250;
        if(inputMa<500)inputMa=500;
        if(chargeMa>2100)chargeMa=2100;
        if(temp>=400 && chargeMa>500)chargeMa=500;
        limit=inputMa;fastMa=chargeMa;
        if((q4&8) && (in&0x7f)==input(inputMa) && fc==fast(chargeMa)){owned=true;return 6;}
        if(!(q4&8) && !update(bus,0x15,0x7f,input(500)))return -8;
        if(!update(bus,0x18,0xff,fast(chargeMa)))return stop(bus,-9);
        if(!update(bus,0x13,8,8))return -10;
        owned=true;
        if(!update(bus,0x15,0x7f,input(inputMa)))return stop(bus,-11);
        return 7;
    }
};
#endif
