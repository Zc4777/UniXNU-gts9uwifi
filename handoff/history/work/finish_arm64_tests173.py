from pathlib import Path
import json,subprocess,sys
C=Path(__file__).resolve().parents[1];R=C/'work/audio-path-v173';B=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-11/f-tab-s9-ultra-wifi');O=B.parent.parent/'2026-11-12/f-tab-s9-ultra-wifi'
bp=C/'work/arm64_base173.py';base=bp.read_text();bp.write_text(base+'\nstate={};writes=[];reads=[]\n')
p=C/'work/test-trust173-arm64.py';s=p.read_text().replace("(B/'test-clock112-arm64.py').read_text()",f'Path({str(bp)!r}).read_text()');p.write_text(s)
h=(B/'work/emulate-process-render112-boundary.py').read_text()
h=h.replace("if gx84:R=B/'work/gpu-process-render-v112'",f'if gx84:R=Path({str(R)!r})')
h=h.replace("B/('work/'+candidate+'/firmware-final/payload-verified/EFI/UniXNU/Payloads/kernel.macho')",f"Path({str(R)!r})/'firmware-final/payload-verified/EFI/UniXNU/Payloads/kernel.macho'")
hp=C/'work/desktop_harness173.py';hp.write_text(h)
s=(O/'work/test-desktop-ring154-arm64.py').read_text().replace("(B/'work/emulate-process-render112-boundary.py').read_text()",f'Path({str(hp)!r}).read_text()').replace('desktop-ring154-arm64.json','desktop-ring173-arm64.json')
(C/'work/test-desktop-ring173-arm64.py').write_text(s)
results=json.loads((R/'tests/final-arm64-tests173.json').read_text())
for r in results:
    out=subprocess.run([sys.executable,str(C/'work'/r['test'])],capture_output=True,text=True)
    r.update(exit=out.returncode,stdout=out.stdout,stderr=out.stderr)
    print(r['test'],out.returncode,out.stdout,out.stderr,flush=True)
(R/'tests/final-arm64-tests173.json').write_text(json.dumps(results,indent=2))
assert all(r['exit']==0 for r in results)
print('PASS173 all11 final packed ARM64 regression groups')
