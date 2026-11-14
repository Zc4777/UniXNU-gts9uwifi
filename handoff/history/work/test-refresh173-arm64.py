from pathlib import Path
import hashlib, json, struct
C=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-12/f-tab-s9-ultra-wifi')
B=C.parent.parent/'2026-11-11/f-tab-s9-ultra-wifi'
source=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-13/f-tab-s9-ultra-wifi-172-2/work/arm64_base173.py').read_text().split('state={};writes=[];reads=[]',1)[0]
source=source.replace('gpu-process-render-v112','audio-asp-v172').replace('B=Path(__file__).resolve().parent.parent',f'B=Path({str(B)!r})')
exec(compile(source,'packed refresh setup','exec'))
refresh=next(name for name in symbols if 'NativeLegacyDisplay20getRefreshAttributes' in name)
base=0xfffffff00579ea5c
arg='sheng-vsync'
data=0x120000
control=dict(hz=120,locked=0,base_ok=True)
default=(0x04444444,320000,0x0aaaaaaa,800000,0x1,0x1)
def hook_at(addr,fn):
    emu.hook_add(UC_HOOK_CODE,fn,begin=addr,end=addr)
def argument(*_):
    addr=emu.reg_read(UC_ARM64_REG_X0)
    name=bytes(emu.mem_read(addr,40)).split(b'\0',1)[0].decode()
    assert name in (arg,arg+'-fixed')
    ptr=emu.reg_read(UC_ARM64_REG_X1)
    emu.mem_write(ptr,struct.pack('<I',control['hz' if name==arg else 'locked']))
    ret(1)
def original(*_):
    ptr=emu.reg_read(UC_ARM64_REG_X1)
    assert ptr==data
    emu.mem_write(ptr,struct.pack('<6Q',*default))
    ret(int(control['base_ok']))
def convert(*_):
    ns=emu.reg_read(UC_ARM64_REG_X0)
    dst=emu.reg_read(UC_ARM64_REG_X1)
    emu.mem_write(dst,struct.pack('<Q',ns*192//10000))
    ret()
hook_at(base,original)
hook_at(sym('_PE_parse_boot_argn'),argument)
hook_at(sym('_nanoseconds_to_absolutetime'),convert)
def read():
    ok=call(refresh,[0x121000,data,0])
    return ok,struct.unpack('<6Q',emu.mem_read(data,48))
assert read()==(1,((1<<32)//120,159999,*default[2:]))
control['locked']=1
assert read()==(1,((1<<32)//120,159999,(1<<32)//120,159999,*default[4:]))
control['hz']=60
assert read()==(1,default)
control['hz']=241
assert read()==(1,default)
control['base_ok']=False
assert read()==(0,default)
report=dict(passed=True,hardware=False,kernel_sha256=hashlib.sha256(raw).hexdigest(),cases=['120 Hz minimum interval','120 Hz fixed minimum and maximum','60 Hz original values','out-of-range original values','original method error'])
(R/'tests/refresh173-arm64.json').write_text(json.dumps(report,indent=2)+'\n')
print('PASS packed ARM64 display refresh attributes at 120/60 Hz and invalid policy')
