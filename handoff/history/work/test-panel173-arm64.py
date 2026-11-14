from pathlib import Path
import hashlib,json,struct
C=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-12/f-tab-s9-ultra-wifi');B=C.parent.parent/'2026-11-11/f-tab-s9-ultra-wifi'
s=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-13/f-tab-s9-ultra-wifi-172-2/work/arm64_base173.py').read_text().split('state={};writes=[];reads=[]',1)[0].replace('gpu-process-render-v112','audio-asp-v172').replace('B=Path(__file__).resolve().parent.parent',f'B=Path({str(B)!r})');exec(compile(s,'panel169','exec'))
apply=next(n for n in symbols if 'gtsPanel120Apply169' in n);rate=next(n for n in symbols if 'gtsPanel120Rate169' in n)
base=0x120000
original=bytearray(4096)
for offset,value in [(0x284,1),(0x288,0x180056),(0x294,1848),(0x2b4,0x80000002)]:struct.pack_into('<I',original,offset,value)
cases=[]
for label,offset,value,te,expected in [('observed 120 Hz',None,0,120012,1),('60 Hz TE',None,0,60000,0),('unknown divider',0x2b4,0x80000003,120012,0),('counter disabled',0x288,0x100056,120012,0),('TE disabled',0x284,0,120012,0),('unknown active height',0x294,2960,120012,0),('already 120 Hz',0x2b4,0x80000001,120012,0)]:
 data=bytearray(original)
 if offset is not None:struct.pack_into('<I',data,offset,value)
 emu.mem_write(base,bytes(data));assert call(apply,[base,te])==expected,label
 wanted=bytearray(data)
 if expected:struct.pack_into('<I',wanted,0x2b4,0x80000001)
 assert bytes(emu.mem_read(base,4096))==wanted,label
 cases.append(label)
for label,before,after,us,expected in [('120 Hz confirmed',100,220,1000000,1),('60 Hz rollback',100,160,1000000,0),('stall rollback',100,100,1000000,0),('counter wrap',0xfffffff0,104,1000000,1),('short sample rollback',100,112,100000,0),('suspended worker rollback',100,460,3000000,0)]:
 assert call(rate,[before,after,us])==expected,label;cases.append(label)
(R/'tests/panel173-arm64.json').write_text(json.dumps(dict(passed=True,hardware=False,kernel_sha256=hashlib.sha256(raw).hexdigest(),cases=cases,mmio_limit='Only 0x2b4 changed under the observed firmware configuration',limits='No physical refresh measurement until flashed'),indent=2)+'\n')
print('PASS169 packed ARM64 exact DPU register gate and 120 Hz rate/rollback decision')
