from pathlib import Path
import subprocess,json,hashlib
C=Path(__file__).resolve().parents[1];R=C/'work/charge-only-v174';D=Path.home()/'unixnu-work/UniXNU-gts9uwifi'
s=(C/'work/test-charge173.cpp').read_text().replace('GtsCharge173','GtsCharge174')
s='\n'.join(line for line in s.splitlines() if not any(x in line for x in ['usbRestores','b.r[0x2505]=2;b.r[0x2506]=0x89','b.failReg=0x2506']))+'\n'
s=s.replace('bool write(unsigned a,uint8_t reg,uint8_t v){','bool write(unsigned a,uint8_t reg,uint8_t v){assert(a==0x49);')
s=s.replace('assert(run(c,b)==5 && b.writes.empty());','assert(run(c,b)==7 && b.r[0x4915]==0xb8 && b.r[0x4918]==96);')
s=s.replace('    assert(GtsCharge174::dieTemperature', '''    {Bus b;GtsCharge174 c;b.r[0x2505]=2;b.r[0x2506]=0x89;b.failReg=0x2506;assert(run(c,b)==7);assert(b.r[0x2505]==2 && b.r[0x2506]==0x89);++cases;}
    assert(GtsCharge174::dieTemperature''')
p=R/'tests/charge174.cpp';p.write_text(s)
subprocess.run(['clang++','-std=c++17','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-I'+str(D/'package'),str(p),'-o','/tmp/charge174'],check=True)
out=subprocess.check_output(['/tmp/charge174'],text=True);print(out)
(R/'tests/charge174-host.json').write_text(json.dumps(dict(passed=True,hardware=False,result=out,source_sha256=hashlib.sha256((D/'package/GtsCharge174.h').read_bytes()).hexdigest()),indent=2))
s=(C/'work/test_vbus173.py').read_text().replace("R=C/'work/audio-path-v173'","R=C/'work/charge-only-v174'").replace('vbus173','vbus174')
target=C/'work/test_vbus174.py';target.write_text(s);subprocess.run(['python3',str(target)],check=True)
print('PASS174 only charger register writes; no MUIC switch or USB modifications')
