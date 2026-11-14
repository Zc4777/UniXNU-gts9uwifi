from pathlib import Path
import shutil
C=Path(__file__).resolve().parents[1];R=C/'work/audio-path-v173';D=Path.home()/'unixnu-work/UniXNU-gts9uwifi'
p=D/'package/GtsBattery167.cpp';shutil.copyfile(p,R/'backups/GtsBattery167.cpp')
s=p.read_text()
s=s.replace('#include "GtsGoodixCore54.h"','#include "GtsGoodixCore54.h"\n#include "GtsCharge173.h"')
needle='    bool measurement(uint8_t address,uint16_t &out) {'
s=s.replace(needle,'''    void wait(unsigned us) {IODelay(us);}
    bool write(unsigned slave,uint8_t reg,uint8_t value) {
        return wire.transfer(slave,&reg,1,&value,1,false,5000);
    }
'''+needle)
s=s.replace('    Reading last{};', '    Reading last{};\n    GtsCharge173 charger;')
needle='        bus.restore();\n        if(!got)return false;'
assert needle in s
s=s.replace(needle,'''        if(got) {
            unsigned source=0,limit=0;int temp=-999;uint8_t q4=0;
            int result=charger.poll(bus,soc,status[0],status[1],mode,source,limit,temp,q4);
            uint8_t actualQ4=0,actualIn=0,actualFast=0;
            const bool readback=bus.read(Charger,0x13,&actualQ4,1) && bus.read(Charger,0x15,&actualIn,1) && bus.read(Charger,0x18,&actualFast,1);
            if(result!=charger.lastResult || charger.polls%12==1)
                kprintf("GTSCHG173 result=%d st=%x/%x mode=%x q4-before=%x q4=%x input=%x fast=%x io=%u source=%x target-ma=%u die-temp-x10=%d owned=%u\\n",
                    result,status[0],status[1],mode,q4,actualQ4,actualIn,actualFast,readback,source,limit,temp,charger.owned);
            charger.lastResult=result;
            // Re-read hardware charging state after a successful restore.
            if(result==7)bus.read(Charger,0x0d,status,2);
        }
        bus.restore();
        if(!got)return false;''')
p.write_text(s);shutil.copyfile(C/'work/GtsCharge173.h',D/'package/GtsCharge173.h')
print('PASS173 cable-classified switching-charge restore staged; SDP500/CDP-DCP1500, die-temperature fallback limits, no PD/PPS')
