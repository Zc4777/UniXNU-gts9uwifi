from pathlib import Path
import shutil
C=Path(__file__).resolve().parents[1];R=C/'work/fix175';D=Path.home()/'unixnu-work/UniXNU-gts9uwifi'
shutil.copyfile(C/'work/GtsCharge175.h',D/'package/GtsCharge175.h')
p=D/'package/GtsBattery167.cpp';s=(R/'backups/GtsBattery167.cpp').read_text()
s=s.replace('GtsCharge174','GtsCharge175').replace('GTSCHG174','GTSCHG175').replace('PollMs=5000','PollMs=1000')
s=s.replace('external && !full && (ma>50 || ((flags&(1<<11)) && ma>=-50))','external && !full && (flags&(1<<11))')
s=s.replace('pump=%x\\n",','pump=%x cc=%x fast-ma=%u\\n",').replace('charger.vbus,charger.pump);','charger.vbus,charger.pump,charger.cc,charger.fastMa);')
s=s.replace('if(result==7)bus.read(Charger,0x0d,status,2);','bus.read(Charger,0x0d,status,2);')
s=s.replace('charger.polls%12==1','charger.polls%10==1')
# Record net current separately from the hardware charging-state bit even when
# percentage and charging properties have not changed.
s=s.replace('    unsigned failures=0;','    unsigned failures=0, samples=0;')
s=s.replace('if(!published || stale || value.percent!=last.percent ||','if(++samples%10==1 || !published || stale || value.percent!=last.percent ||')
p.write_text(s)
for n in ['GtsBattery167.cpp','GtsCharge175.h']:shutil.copyfile(D/'package'/n,R/'sources'/n)
print('Staged175 Type-C Rp current, BC1.2 restore, 1s ramp and hardware charge status',flush=True)
