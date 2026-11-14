from pathlib import Path
import hashlib
import json
import struct
import sys

B=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-11/f-tab-s9-ultra-wifi')
sys.argv=['test','--gx84','--packed','--high','--native-memory','--real-guard','--fsr=0x400','--masked-rpmh-irq']
harness=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-13/f-tab-s9-ultra-wifi-172-2/work/desktop_harness173.py').read_text().replace('gpu-process-render-v112','gpu-desktop-ring-v154')
exec(compile(harness[:harness.index('# Inspect exact values')],'<ARM64 setup>','exec'))
cp=(B/'work/test-cp112-arm64.py').read_text()
exec(compile(cp[cp.index('ringAt='):cp.index('reset();st,result=run()')],'<ring peers>','exec'))
submit=next(n for n in symbols if n.startswith('__ZN16NativeAdrenoRing12submitFramedE') and 'jPj' in n)
cases={}
for desktop, admitted, number in [(0,0,23),(0,0,24),(1,0,24),(0,1,24),(1,1,23),(1,1,24),(1,1,128),(0,1,120),(0,1,128)]:
    reset()
    measuring=False
    call(sym('_gts_desktop_scope144'),[desktop])
    call(sym('_gts_runtime_scope127'),[admitted])
    full=120<=number<=127 or (desktop and admitted and number>=24)
    assert call(sym('_gts_runtime_framing154'),[number])&1==full
    ib=0x123000
    nop=0x70100000
    emu.mem_write(ib,struct.pack('<I',nop))
    assert call(sym(submit),[ringAt,ib,1,number,outAt])==0
    assert struct.unpack('<I',emu.mem_read(outAt,4))[0]==number
    end=regs[0x807]
    words=struct.unpack('<'+'I'*end,emu.mem_read(commands,end*4))
    assert type7(words[0],0x17,1)
    assert bool(words[1]&(1<<27))==(not full)
    fence_size=31 if full else 7
    assert words[-fence_size-1]==nop
    trailer=words[-fence_size:]
    assert trailer[0]>>28==4 and (trailer[0]>>8)&0x3ffff==0x885 and trailer[1]==number
    if full:
        assert any(type7(word,0x14,4) for word in trailer)
        assert number in trailer[2:]
    else:
        assert type7(trailer[2],0x46,4) and trailer[-1]==number
    cases[f'{desktop}/{admitted}/{number}']=dict(words=end, fence_words=fence_size, thread_control=words[1])
    call(sym('_gts_runtime_scope127'),[0])
    call(sym('_gts_desktop_scope144'),[0])
assert cases['1/1/24']['words']==cases['0/1/120']['words']==cases['1/1/128']['words']
assert cases['1/1/24']['words']-cases['0/0/24']['words']==24
report=dict(passed=True,hardware=False,kernel_sha256=hashlib.sha256(raw).hexdigest(),cases=cases,
            limits='Actual packed ARM64 ring code with modelled read, MMIO write and cache callbacks. Validates PM4 output, not execution by SQE.')
(R/'tests/desktop-ring173-arm64.json').write_text(json.dumps(report,indent=2)+'\n')
print('PASS154 packed ARM64 submits full A7xx framing for validated desktop fences and preserves legacy/probe framing')


