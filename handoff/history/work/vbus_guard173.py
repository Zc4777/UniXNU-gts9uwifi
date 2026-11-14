from pathlib import Path
import shutil
C=Path(__file__).resolve().parents[1];D=Path.home()/'unixnu-work/UniXNU-gts9uwifi'
shutil.copyfile(C/'work/GtsCharge173.h',D/'package/GtsCharge173.h')
p=D/'package/GtsBattery167.cpp';s=p.read_text()
s=s.replace('volatile uint32_t *pins=nullptr;', 'volatile uint32_t *pins=nullptr;\n    volatile uint32_t *directPins=nullptr;')
idx=s.index('    bool measurement(uint8_t address,')
s=s[:idx]+'''    bool sourceVoltage(unsigned &mv,unsigned &pump) {
        if(!directPins)return false;
        Bus adc;if(!adc.acquire(directPins))return false;
        uint8_t id=0,mode=0,status=0,ctl=0,pair[2]={};
        bool changed=false;
        bool ok=adc.read(0x63,0x2b,&id,1) && id!=0xff && id!=0 &&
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
'''+s[idx:]
s=s.replace('    IOMemoryMap *mapping=nullptr;', '    IOMemoryMap *mapping=nullptr;\n    IOMemoryMap *pumpMapping=nullptr;')
s=s.replace('        uint8_t id=0,status[2]{}, mode=0;', '''        bus.directPins=pumpMapping?reinterpret_cast<volatile uint32_t *>(pumpMapping->getVirtualAddress()):nullptr;
        uint8_t id=0,status[2]{}, mode=0;''')
s=s.replace('die-temp-x10=%d owned=%u\\n','die-temp-x10=%d owned=%u vbus-mv=%u pump=%x\\n').replace('limit,temp,charger.owned);','limit,temp,charger.owned,charger.vbus,charger.pump);')
needle='        workLoop=IOWorkLoop::workLoop();'
s=s.replace(needle,'''        // Upstream SM8550 hub SE3: SDA22/SCL23, native mux1.
        IODeviceMemory *pumpMem=IODeviceMemory::withRange(0x0f100000+22*0x1000,0x2000);
        if(pumpMem){pumpMapping=pumpMem->map(kIOMapAnywhere|kIOMapInhibitCache);pumpMem->release();}
'''+needle)
s=s.replace('        OSSafeReleaseNULL(mapping);','        OSSafeReleaseNULL(mapping);\n        OSSafeReleaseNULL(pumpMapping);')
p.write_text(s)
print('PASS173 switching charge requires measured4.5..5.5V and inactiveSM5440; ADC settings restored')
