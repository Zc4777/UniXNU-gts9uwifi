from pathlib import Path
import hashlib,os,subprocess
U=Path.home()/'unixnu-work/UniXNU';D=U.parent/'UniXNU-gts9uwifi';usb=U/'out/feeds/QcomXnuUsbDebug-f3fe1fcc'
backend=usb/'kernel/QcomXnuUsbDebug.c'
expected='ef56ad88ebac5cda42aeacfb3e48bc67ae55fee049bcf1303097460b8fe8ce19'
assert hashlib.sha256(backend.read_bytes()).hexdigest()==expected,'USB board backend changed; review before building'
assert 'gts_usb_cold_start();' in backend.read_text(),'Samsung USB cold-start hook missing'
args=[str(U/'unixnu'),'build','kernel','-D',str(D),'--local-module','driver:ShengUfs='+str(U.parent/'ShengUfs'),'--local-module','driver:QcomXnuUsbDebug='+str(usb),'--local-module','refer:Adreno740='+str(U/'drivers/Adreno740'),'--kernelcache',str(U/'out/ipsw/21H461/kernelcache.decompressed'),'-j8']
raise SystemExit(subprocess.run(args,cwd=U,env=dict(os.environ,XNU_QCOM_USB_DEBUG='1')).returncode)
