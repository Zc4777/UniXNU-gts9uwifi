raise SystemExit("v173 withdrawn after hardware regression; use build-kernel-recovery-guarded.py")
from pathlib import Path
import os,subprocess
C=Path(__file__).resolve().parents[1];R=C/'work/audio-path-v173';U=Path.home()/'unixnu-work/UniXNU';D=U.parent/'UniXNU-gts9uwifi'
with (R/'kernel/build.log').open('wb') as log:
    result=subprocess.run([str(U/'unixnu'),'build','kernel','-D',str(D),'--local-module','driver:ShengUfs='+str(U.parent/'ShengUfs'),'--local-module','driver:QcomXnuUsbDebug='+str(U.parent/'QcomXnuUsbDebug'),'--local-module','refer:Adreno740='+str(U/'drivers/Adreno740'),'--kernelcache',str(U/'out/ipsw/21H461/kernelcache.decompressed'),'-j8'],cwd=U,env=dict(os.environ,XNU_QCOM_USB_DEBUG='1'),stdout=log,stderr=subprocess.STDOUT)
print('Kernel173 exit',result.returncode,flush=True);raise SystemExit(result.returncode)

