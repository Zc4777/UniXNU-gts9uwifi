from pathlib import Path
import struct,json,hashlib
C=Path(__file__).resolve().parents[1];R=C/'work/wifi-gpu177'
exec(compile((C/'work/arm64_base177.py').read_text().split('state={};writes=[];reads=[]',1)[0].replace('count=1000000','count=60000000'),'packed177 ARM64 harness','exec'))
source=sym('__ZL12gtsGmuHex177');expected=sym('__ZL15gtsGmuDigest177');encoded=bytes(emu.mem_read(source,133688));firmware=bytes.fromhex(encoded.decode());digest=hashlib.sha256(firmware).digest()
assert len(firmware)==66844 and digest.hex()=='1a2a419c39046d3141fc5fed5aa7f971de2db40cc7a1d89693c3e26fad64dd98'
assert bytes(emu.mem_read(expected,32))==digest
section=next(s for seg in info['segments'] for s in seg['sections'] if s['va']<=source<s['va']+s['size'])
assert section['name']=='__gts_gmu177' and not source&4095
assert section['fileoff']>0 and section['size']>=133689+32
emu.mem_map(0x200000,0x80000);owned=0x220000;result=0x250000
rows=[]
def decode(label,blob,chars=133688,capacity=66844,want=0):
 emu.mem_write(source,blob);emu.mem_write(result,bytes(64));rc=call('_gts_gpu_decode86',[source,chars,66844,expected,owned,capacity,result]);phase,verified,n=struct.unpack('<IIQ',bytes(emu.mem_read(result,16)));assert rc==want and verified==(want==0),(label,rc,verified)
 if not want:assert n==66844 and bytes(emu.mem_read(owned,66844))==firmware and bytes(emu.mem_read(result+16,32))==digest
 rows.append(dict(test=label,result=rc,verified=verified,decoded=n))
decode('canonical',encoded)
for off in [0,12000,len(encoded)-1]:
 b=bytearray(encoded);b[off]=ord('X');decode('invalid-hex-'+str(off),bytes(b),want=2)
 b[off]=ord('1') if encoded[off]==ord('0') else ord('0');decode('mutated-hex-'+str(off),bytes(b),want=3)
decode('truncated-source',encoded,chars=133687,want=1);decode('short-allocation',encoded,capacity=66843,want=1)
# Exercise actual final startup, including allocation, decode, complete hash,
# firmware parser, board votes and HFI encoding. Only external resource lookup,
# allocator and context presence are supplied by recorded host-side fixtures.
inputs=0x210000;aux=0x211000;b=bytearray(168)
def add(data):
 global aux
 at=aux;emu.mem_write(at,data);aux+=len(data)+16;return at,len(data)
gfx=bytes([0,0,52,0,56,0,60,0,64,0,80,0,128,0,144,0,192,0,224,0,0,1,64,1,128,1,160,1,176,1,0,0]);mx=bytes([0,0,16,0,64,0,128,0,192,0,0,1,64,1,128,1,160,1,224,1,0,0,0,0,0,0,0,0,0,0,0,0])
for off,data in [(8,gfx),(24,mx),(40,mx)]:struct.pack_into('<QQ',b,off,*add(data))
for off,addr,data in [(80,0x50004,bytes([0x40,0x16,0x40,0,64,0,1,0])),(104,0x50000,bytes([0x40,0x16,0x40,0,16,0,0,0])),(128,0x50068,bytes([1,0,0,0,0,0,12,0]))]:
 struct.pack_into('<I',b,off,addr);struct.pack_into('<QQ',b,off+8,*add(data))
struct.pack_into('<I',b,152,0x50038);emu.mem_write(inputs,bytes(b))
state=dict(allocation=True,resources=True,context=True,allocations=0)
def alloc(*args):
 assert emu.reg_read(UC_ARM64_REG_X1)==66844;state['allocations']+=1;ret(owned if state['allocation'] else 0)
emu.hook_add(UC_HOOK_CODE,alloc,begin=sym('_IOMalloc_internal'),end=sym('_IOMalloc_internal'))
emu.hook_add(UC_HOOK_CODE,lambda *args:ret(inputs if state['resources'] else 0),begin=sym('_gts_gmu_resources_inputs73'),end=sym('_gts_gmu_resources_inputs73'))
emu.hook_add(UC_HOOK_CODE,lambda *args:ret(0 if state['context'] else 1),begin=sym('_NativeAdrenoGmuContextPayloads'),end=sym('_NativeAdrenoGmuContextPayloads'))
attempted=sym('__ZL14gtsAttempted74');ready=sym('__ZL18gtsFirmwareReady76');prepared=sym('__ZL13gtsPrepared74');validated=sym('__ZL14gtsValidated76')
def startup(label,code=encoded,allocation=True,resources=True,context=True,votes=True,want=False):
 emu.mem_write(source,code);emu.mem_write(attempted,b'\0');emu.mem_write(ready,b'\0');emu.mem_write(validated,bytes(8));emu.mem_write(prepared,bytes(0x880))
 bb=bytearray(b)
 if not votes:struct.pack_into('<Q',bb,16,0)
 emu.mem_write(inputs,bytes(bb));state.update(allocation=allocation,resources=resources,context=context)
 call('_gts_gmu_startup_prepare74',[]);published=bool(emu.mem_read(ready,1)[0]);assert published==want,(label,published)
 if want:
  ptr=struct.unpack('<Q',bytes(emu.mem_read(validated,8)))[0];assert ptr==owned and bytes(emu.mem_read(ptr,66844))==firmware
  assert struct.unpack('<Q',bytes(emu.mem_read(prepared+0x858,8)))[0]==15
 before=state['allocations'];call('_gts_gmu_startup_prepare74',[]);assert state['allocations']==before
 rows.append(dict(test='startup-'+label,published=published,replay_allocates=False))
startup('canonical',want=True)
bad=bytearray(encoded);bad[12000]=ord('X');startup('bad-hex',code=bytes(bad))
bad[12000]=ord('1') if encoded[12000]==ord('0') else ord('0');startup('hash-mismatch',code=bytes(bad))
startup('allocation-failure',allocation=False);startup('missing-resources',resources=False);startup('missing-context',context=False);startup('invalid-votes',votes=False)
record=dict(passed=True,hardware=False,kernel_sha256=hashlib.sha256(raw).hexdigest(),source_section=section['name'],source_page_aligned=True,source_file_backed=True,canonical_SHA256=digest.hex(),GMU_bytes=66844,cases=rows,limits='ARM64 CPU emulation with recorded command DB inputs; does not prove live GMU/GPU acceleration')
(R/'tests/gpu177-packed-arm64.json').write_text(json.dumps(record,indent=2));print('PASS177 packed ARM64 isolated GMU source, 9 decoder cases and 7 full startup/publish controls',flush=True)
