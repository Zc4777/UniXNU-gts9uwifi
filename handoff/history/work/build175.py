from pathlib import Path
import os,subprocess,json,hashlib
C=Path(__file__).resolve().parents[1];R=C/'work/fix175';U=Path.home()/'unixnu-work/UniXNU';D=U.parent/'UniXNU-gts9uwifi';M=U.parent/'QcomXnuUsbDebug-gts175'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
baseline=json.loads((R/'baseline.json').read_text())['package']
diff=[p for p,h in baseline.items() if sha(D/'package'/p)!=h]
assert diff==['GtsBattery167.cpp'],diff
assert b'[USB] cold start: repeater' in (M/'kernel/QcomXnuUsbDebug.c').read_bytes()
assert json.loads((R/'tests/charge175-host.json').read_text())['source_sha256']==sha(D/'package/GtsCharge175.h')
assert json.loads((R/'tests/usb175-models.json').read_text())['source_sha256']['usb/Dwc3.c']==sha(M/'usb/Dwc3.c')
args=[str(U/'unixnu'),'build','kernel','-D',str(D),'--local-module','driver:ShengUfs='+str(U.parent/'ShengUfs'),'--local-module','driver:QcomXnuUsbDebug='+str(M),'--local-module','refer:Adreno740='+str(U/'drivers/Adreno740'),'--kernelcache',str(U/'out/ipsw/21H461/kernelcache.decompressed'),'-j8']
print('Building175 with isolated board USB source',M,flush=True)
with (R/'kernel/build.log').open('wb') as log:p=subprocess.run(args,cwd=U,env=dict(os.environ,XNU_QCOM_USB_DEBUG='1'),stdout=log,stderr=subprocess.STDOUT)
print('build exit',p.returncode,flush=True);assert p.returncode==0
(R/'kernel/build-success.json').write_text(json.dumps(dict(exit=0,args=args)))
