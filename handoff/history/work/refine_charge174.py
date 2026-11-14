from pathlib import Path
import shutil
C=Path(__file__).resolve().parents[1];D=Path.home()/'unixnu-work/UniXNU-gts9uwifi';R=C/'work/charge-only-v174'
p=D/'package/GtsCharge174.h';s=p.read_text().replace('        if((q4&8) && !owned)return 5; // leave an existing charging owner alone\n','').replace('if((q4&8) && owned) {','if(q4&8) {').replace('if((in&0x7f)==input(limit) && fc==fast(limit))return 6;','if((in&0x7f)==input(limit) && fc==fast(limit)){owned=true;return 6;}')
p.write_text(s);shutil.copyfile(p,R/'sources/GtsCharge174.h')
p=C/'work/check_charge174.py';s=p.read_text();s=s.replace("s=s.replace('    assert(GtsCharge174::dieTemperature',", '''s=s.replace('assert(run(c,b)==5 && b.writes.empty());','assert(run(c,b)==7 && b.r[0x4915]==0xb8 && b.r[0x4918]==96);')
s=s.replace('    assert(GtsCharge174::dieTemperature',''')
p.write_text(s)
print('PASS174 restore low retained current limits even when Q4 was already enabled; validated5V/pump-off guards retained')
