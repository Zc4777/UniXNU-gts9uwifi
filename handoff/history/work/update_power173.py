from pathlib import Path
import shutil
C=Path(__file__).resolve().parents[1];D=Path.home()/'unixnu-work/UniXNU-gts9uwifi'
shutil.copyfile(C/'work/GtsCharge173.h',D/'package/GtsCharge173.h')
p=D/'package/GtsBattery167.cpp';s=p.read_text();needle='            charger.lastResult=result;'
assert needle in s
s=s.replace(needle,'''            if(charger.polls%12==1 || result!=charger.lastResult) {
                uint8_t ctrl=0,sw=0;
                bool routeOk=bus.read(0x25,5,&ctrl,1) && bus.read(0x25,6,&sw,1);
                kprintf("GTSUSB173 muic-io=%u ctrl=%x switch=%x restores=%u\\n",routeOk,ctrl,sw,charger.usbRestores);
            }
'''+needle)
p.write_text(s)
print('PASS173 MUIC automatic sink data-path restore added with mode/VBUS guard')
