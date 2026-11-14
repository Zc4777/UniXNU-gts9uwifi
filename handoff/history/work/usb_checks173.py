from pathlib import Path
import subprocess,shutil,json
C=Path(__file__).resolve().parents[1];R=C/'work/audio-path-v173';M=Path.home()/'unixnu-work/QcomXnuUsbDebug'
p=M/'tests/test_domain.c';s=p.read_text()
if '#define _POSIX_C_SOURCE' not in s:p.write_text(s.replace('#include <assert.h>','#define _POSIX_C_SOURCE 200112L\n#include <assert.h>',1))
shutil.copyfile('/tmp/qud-check173d/check-report.json',R/'tests/usb173-models.json')
U=M.parent/'UniXNU';T=U/'out/gts9uwifi/ipados-17.7.11-21H461/gts9uwifi/tree'
s=(M/'tests/check_xnu.py').read_text().replace("ROOT = Path(__file__).resolve().parents[1]",f'ROOT = Path({str(M)!r})').replace("'darwin22'","'darwin23'")
runner=C/'work/check-usb-xnu173.py';runner.write_text(s)
p=subprocess.run(['python3',str(runner),'--xnu',str(T/'.cache/xnu-work'),'--records',str(T/'build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837'),'--archive',str(T/'.cache/qcom-usb-debug/libQcomXnuUsbDebug.a'),'--nm','/usr/bin/llvm-nm','--output','/tmp/qud-xnu-check173'],capture_output=True,text=True)
(R/'tests/usb173-xnu.log').write_text(p.stdout+p.stderr);print(p.returncode,p.stdout,p.stderr,flush=True)
if p.returncode:raise SystemExit(p.returncode)
print('PASS173 USB models and selected Darwin23 hook integration')
