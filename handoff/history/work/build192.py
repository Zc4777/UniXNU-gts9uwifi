from pathlib import Path
import subprocess,os,json,hashlib
C=Path(__file__).resolve().parents[1];R=C/'work/wifi192';U=Path.home()/'unixnu-work/UniXNU';D=U.parent/'UniXNU-gts9uwifi';M=U.parent/'QcomXnuUsbDebug-gts175'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
old=json.loads((C/'work/fix175/baseline.json').read_text())
assert sha(D/'package/GtsCharge175.h')==json.loads((C/'work/fix175/tests/charge175-host.json').read_text())['source_sha256']
args=[str(U/'unixnu'),'build','kernel','-D',str(D),'--local-module','driver:ShengUfs='+str(U.parent/'ShengUfs'),'--local-module','driver:QcomXnuUsbDebug='+str(M),'--local-module','refer:Adreno740='+str(U/'drivers/Adreno740'),'--local-module','driver:Ath12kWifi='+str(U.parent/'Ath12kWifi'),'--kernelcache',str(U/'out/ipsw/21H461/kernelcache.decompressed'),'-j8']
with (R/'kernel/build.log').open('wb') as log:p=subprocess.run(args,cwd=U,env=dict(os.environ,XNU_QCOM_USB_DEBUG='1'),stdout=log,stderr=subprocess.STDOUT)
print('kernel192 build exit',p.returncode,flush=True);assert p.returncode==0
(R/'kernel/build-success.json').write_text(json.dumps(dict(exit=0,args=args)))




