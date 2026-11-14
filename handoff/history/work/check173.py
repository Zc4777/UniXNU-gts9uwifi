from pathlib import Path
import subprocess,json,hashlib
C=Path(__file__).resolve().parents[1];R=C/'work/audio-path-v173';D=Path.home()/'unixnu-work/UniXNU-gts9uwifi';M=D.parent/'QcomXnuUsbDebug'
def run(argv,check=True):
    p=subprocess.run(list(map(str,argv)),capture_output=True,text=True)
    if check and p.returncode:raise RuntimeError(p.stdout+p.stderr)
    print(p.stdout+p.stderr,flush=True);return p
run(['clang++','-std=c++17','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-fno-sanitize-recover=all','-I'+str(D/'package'),C/'work/test-charge173.cpp','-o','/tmp/charge173'])
p=run(['/tmp/charge173']);(R/'tests/charge173-host.json').write_text(json.dumps(dict(passed=True,hardware=False,result=p.stdout,source_sha256=hashlib.sha256((D/'package/GtsCharge173.h').read_bytes()).hexdigest()),indent=2))
# Reproduce the event-DMA cursor bug using the same regression against172.
old=R/'backups/usb/usb/Dwc3.c'
run(['clang','-std=c11','-I'+str(M/'usb'),'-I'+str(M),M/'tests/test_dwc3.c',old,'-o','/tmp/dwc3-before173'])
before=run(['/tmp/dwc3-before173'],False);assert before.returncode!=0 and 'dwc3_recover(dev)==0 && producer==0' in before.stderr
(R/'tests/usb173-regression.json').write_text(json.dumps(dict(before_failed=True,failure=before.stderr.strip(),hardware=False),indent=2))
report=json.loads(Path('/tmp/qud-check173d/check-report.json').read_text())
assert len(report['checks'])==28
assert report['source_sha256']['usb/Dwc3.c']==hashlib.sha256((M/'usb/Dwc3.c').read_bytes()).hexdigest()
(R/'tests/usb173-models.json').write_text(json.dumps(report,indent=2))
print('PASS173 source-matched USB28 checks retained; charging40 cases passed')
