from pathlib import Path
import hashlib,json,struct
B=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-11/f-tab-s9-ultra-wifi')
s=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-13/f-tab-s9-ultra-wifi-172-2/work/arm64_base173.py').read_text().split('state={};writes=[];reads=[]',1)[0]
s=s.replace('gpu-process-render-v112','audio-asp-v172').replace('B=Path(__file__).resolve().parent.parent',f'B=Path({str(B)!r})')
exec(compile(s,'packed cache161 setup','exec'))
emu.mem_write(sym('_gPhysBase'),struct.pack('<Q',0x80000000));emu.mem_write(sym('_gPhysSize'),struct.pack('<Q',0x1000000))
spans=0x120000;emu.mem_write(spans,struct.pack('<6Q',0,0x80001000,8192,8192,0x80008000,4096))
attributes={0x80001:4,0x80002:4,0x80008:4};seen=[]
def attr(*args):
 page=emu.reg_read(UC_ARM64_REG_X0);seen.append(page);assert page in attributes;ret(attributes[page])
emu.hook_add(UC_HOOK_CODE,attr,begin=sym('_pmap_cache_attributes'),end=sym('_pmap_cache_attributes'))
def force(distrusted=0,wc=1,address=spans,count=2):
 seen.clear();return call('_gts_system_publish_force161',[distrusted,wc,address,count])&1
assert force()==0 and seen==list(attributes),seen
# A single page reverting to write-back restores full maintenance on this very call.
for page in attributes:
 attributes[page]=0;assert force()==1 and page in seen;attributes[page]=4
assert force()==0 and seen==list(attributes)
assert force(distrusted=1)==1 and not seen
assert force(wc=0)==1 and not seen
assert force(address=0)==1 and not seen
assert force(count=0)==1 and not seen
# A non-cacheable page's other pmap bits are harmless; write-through alone is cacheable.
attributes[0x80002]=0x44;assert force()==0
attributes[0x80002]=0x8;assert force()==1
report=dict(passed=True,hardware=False,kernel_sha256=hashlib.sha256(raw).hexdigest(),actual_ARM64_policy_and_page_walk=True,scatter_pages_checked=3,each_page_reversion_falls_back=True,rechecked_every_call=True,distrusted_forces_maintenance=True,non_WC_forces_maintenance=True,null_empty_force_maintenance=True,limits='Actual packed page-cache predicate and board publication decision with controlled pmap_cache_attributes; the enclosing VM validates owned DRAM spans. Does not establish hardware frame time or display colours.')
(R/'tests/cache173-arm64.json').write_text(json.dumps(report,indent=2)+'\n')
print('PASS161 actual packed ARM64 page verification, scatter spans and cache-attribute drift fallbacks')
