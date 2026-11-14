from pathlib import Path
import hashlib,json,struct
C=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-12/f-tab-s9-ultra-wifi')
B=C.parent.parent/'2026-11-11/f-tab-s9-ultra-wifi'
source=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-13/f-tab-s9-ultra-wifi-172-2/work/arm64_base173.py').read_text().split('state={};writes=[];reads=[]',1)[0]
source=source.replace('gpu-process-render-v112','audio-asp-v172').replace('B=Path(__file__).resolve().parent.parent',f'B=Path({str(B)!r})')
exec(compile(source,'packed battery setup','exec'))
decode=next(n for n in symbols if 'decodeBattery167' in n)
out=0x120000
cases=[
 ('unplugged',50*256,13080,0x8000+2044,0,(50,3900,-1000,False,False,False)),
 ('charging',50*256+128,13080,2044,1|1<<11,(51,3900,1000,True,True,False)),
 ('plugged but discharging',43*256,13080,0x8000+2044,1,(43,3900,-1000,True,False,False)),
 ('charger enabled but net discharge',2*256,8200,0x8000+1912,1|1<<11,(2,3452,-935,True,False,False)),
 ('usb host',50*256,13080,2044,1|1<<11|1<<16,(50,3900,1000,False,False,False)),
 ('full',101*256,13080,0,1|1<<11|1<<13,(100,3900,0,True,False,True)),
 ('invalid percent',0xffff,13080,2044,1,None),
 ('invalid voltage',50*256,0xffff,2044,1,None),
 ('invalid current',50*256,13080,0xffff,1,None),
]
for name,soc,voltage,current,flags,expected in cases:
    emu.mem_write(out,bytes([0xcc])*16)
    rc=call(decode,[soc,voltage,current,flags,out])
    actual=bytes(emu.mem_read(out,16))
    if expected is None:
        assert rc==0 and actual==bytes([0xcc])*16,name
    else:
        assert rc==1 and struct.unpack_from('<IIi???',actual)==expected,(name,actual,expected)
report=dict(passed=True,hardware=False,kernel_sha256=hashlib.sha256(raw).hexdigest(),cases=[row[0] for row in cases])
(R/'tests/battery173-arm64.json').write_text(json.dumps(report,indent=2)+'\n')
print('PASS167 packed battery conversion, charger classification and invalid sample refusals')
