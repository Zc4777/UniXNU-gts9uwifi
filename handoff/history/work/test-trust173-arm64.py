from pathlib import Path
import struct,json,hashlib
B=Path(__file__).resolve().parent;s=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-13/f-tab-s9-ultra-wifi-172-2/work/arm64_base173.py').read_text();s=s[:s.index('state={};writes=[];reads=[]')].replace('gpu-process-render-v112','audio-asp-v172');exec(compile(s,'<final116 AP trust path>','exec'))
assert '_trust_cache_static1' in symbols
def q(at,v):emu.mem_write(at,struct.pack('<Q',v))
def cstr(at):return bytes(emu.mem_read(at,512)).split(b'\0',1)[0].decode()
def hook(n,f):
 if n in symbols:emu.hook_add(UC_HOOK_CODE,f,begin=sym(n),end=sym(n))
def zero(*args):
 p=emu.reg_read(UC_ARM64_REG_X0);n=emu.reg_read(UC_ARM64_REG_X1);emu.mem_write(p,bytes(n));ret()
def memset(*args):
 p,v,n=[emu.reg_read(UC_ARM64_REG_X0+i) for i in range(3)];emu.mem_write(p,bytes([v&255])*n);ret(p)
hook('_bzero',zero);hook('_memset',memset);hook('_lck_rw_init',lambda *a:ret());hook('_printf',lambda *a:ret())
def panic(*args):raise AssertionError('native panic: '+cstr(emu.reg_read(UC_ARM64_REG_X0)))
hook('_panic',panic)
# Controlled registered AMFI/Image4 peers; runtime initialization is actual ARM64.
emu.mem_write(0x130000,struct.pack('<Q',0x110100)*512);q(sym('_amfi'),0x130000);q(sym('_img4if'),0x132000)
call('_trust_cache_runtime_init',[]);rt=struct.unpack('<Q',emu.mem_read(sym('_trust_cache_rt'),8))[0];flags=list(emu.mem_read(rt+8,3));assert flags==[1,1,0],flags
trust=(R/'firmware-final/payload-verified/EFI/UniXNU/Payloads/kernel.macho.trustcache').read_bytes();emu.mem_map(0x200000,0x400000);emu.mem_write(0x200000,trust);q(0x120000,0x200000);q(0x120008,len(trust));loads=[];allocation=[0x300000]
def lookup(*args):
 assert cstr(emu.reg_read(UC_ARM64_REG_X1))=='chosen/memory-map';q(emu.reg_read(UC_ARM64_REG_X2),0x123000);ret(1)
def prop(*args):
 assert cstr(emu.reg_read(UC_ARM64_REG_X1))=='TrustCache';q(emu.reg_read(UC_ARM64_REG_X2),0x120000);emu.mem_write(emu.reg_read(UC_ARM64_REG_X3),struct.pack('<I',16));ret(1)
def alloc(*args):allocation[0]+=0x100;ret(allocation[0])
def load(*args):
 runtime,typ,obj,module,length=[emu.reg_read(UC_ARM64_REG_X0+i) for i in range(5)];assert runtime==rt;loads.append(dict(type=typ,object=obj,module=module,bytes=length));ret()
hook('_SecureDTLookupEntry',lookup);hook('_SecureDTGetProperty',prop);hook('_phystokv',lambda *a:ret(emu.reg_read(UC_ARM64_REG_X0)));hook('_kalloc_type_impl_internal',alloc)
emu.hook_add(UC_HOOK_CODE,load,begin=0x110100,end=0x110100)
call('_load_static_trust_cache',[]);assert [x['type'] for x in loads]==[0,0,1,1,1],loads;assert loads[0]['object']==sym('_trust_cache_static0') and loads[1]['object']==sym('_trust_cache_static1')
offsets=struct.unpack_from('<5I',trust,4);assert [x['module'] for x in loads]==[0x200000+n for n in offsets]
(R/'tests/trust-arm64.json').write_text(json.dumps(dict(passed=True,hardware=False,kernel_sha256=hashlib.sha256(raw).hexdigest(),runtime_flags=flags,module_types=[x['type'] for x in loads],native_static_slots=2,loads=loads,limits='Actual packed AP runtime initialization and module classification with controlled DT, allocator, AMFI load callbacks. Does not prove real AMFI acceptance or resolve hardware EPERM.'),indent=2)+'\n');print('PASS actual final116 ARM64 runtime flags and five-module loading: static0/static1/engineering/engineering/engineering')
