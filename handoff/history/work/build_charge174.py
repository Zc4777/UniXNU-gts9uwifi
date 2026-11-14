from pathlib import Path
import os,subprocess,json,hashlib
C=Path(__file__).resolve().parents[1];R=C/'work/charge-only-v174';U=Path.home()/'unixnu-work/UniXNU';D=U.parent/'UniXNU-gts9uwifi';usb=U/'out/feeds/QcomXnuUsbDebug-f3fe1fcc'
scope=json.loads((R/'baseline-scope.json').read_text())
for n,digest in scope['USB_inventory'].items():assert hashlib.sha256((usb/n).read_bytes()).hexdigest()==digest,n
args=[str(U/'unixnu'),'build','kernel','-D',str(D),'--local-module','driver:ShengUfs='+str(U.parent/'ShengUfs'),'--local-module','driver:QcomXnuUsbDebug='+str(usb),'--local-module','refer:Adreno740='+str(U/'drivers/Adreno740'),'--kernelcache',str(U/'out/ipsw/21H461/kernelcache.decompressed'),'-j8']
with (R/'kernel/build.log').open('wb') as log:p=subprocess.run(args,cwd=U,env=dict(os.environ,XNU_QCOM_USB_DEBUG='1'),stdout=log,stderr=subprocess.STDOUT)
assert p.returncode==0,p.returncode
(R/'kernel/build-success.json').write_text(json.dumps(dict(exit=0,args=args)))
print('PASS174 kernel build complete')
