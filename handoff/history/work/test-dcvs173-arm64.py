from pathlib import Path
import hashlib,json
B=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-11/f-tab-s9-ultra-wifi')
source=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-13/f-tab-s9-ultra-wifi-172-2/work/arm64_base173.py').read_text().split('state={};writes=[];reads=[]',1)[0]
source=source.replace('gpu-process-render-v112','audio-asp-v172').replace('B=Path(__file__).resolve().parent.parent',f'B=Path({str(B)!r})')
exec(compile(source,'packed DCVS setup','exec'))
policy=0x120000
sample=next(n for n in symbols if 'GtsGpuDcvsL6sample' in n)
def reset():
    emu.mem_write(policy,bytes(40))
def tick(current,t,busy=0,pending=False,touch=False):
    value=call(sample,[policy,current,t,16000,busy,int(pending),int(touch)])
    return value&0xffffffff,value>>32
reset()
assert tick(5,16000,16000)==(8,1)
reset()
assert tick(5,16000,9200)==(7,2)
reset()
for i in range(1,5):
    assert tick(5,i*16000,1)==(5,0)
assert tick(5,80000,1)==(3,4)
assert tick(3,96000,1,True)==(8,6)
reset()
for i in range(1,4):
    assert tick(5,i*16000,1000)==(5,0)
assert tick(5,64000,1000)==(4,3)
reset()
assert tick(3,16000,0,False,True)==(8,5)
assert tick(8,1000000)==(8,5)
assert tick(8,1100000)==(3,4)
# The exact Samsung pairing used by the linked HFI vote routine.
for level,bw in [(3,2),(4,2),(5,2),(6,3),(7,4),(8,5)]:
    assert call('_ShengGmuPerfVote',[level,0x121000])==level
    assert int.from_bytes(emu.mem_read(0x121000,4),'little')==bw
report=dict(passed=True,hardware=False,kernel_sha256=hashlib.sha256(raw).hexdigest(),checks=['busy boost','load selection','80ms idle and 50ms wake boost','four quiet windows','1s touch hold','Samsung bandwidth mapping'])
(R/'tests/dcvs173-arm64.json').write_text(json.dumps(report,indent=2)+'\n')
print('PASS164 actual packed ARM64 DCVS policy and Samsung OPP/bandwidth pairs')
