from pathlib import Path
import hashlib,subprocess,shutil
C=Path(__file__).resolve().parents[1];R=C/'work/audio-path-v173';U=Path.home()/'unixnu-work/UniXNU';W=U/'out/gts9uwifi/ipados-17.7.11-21H461/gts9uwifi';V=Path('/mnt/f/Tab S9 Ultra WIFI/out/progress-diag-v61-20261111')
for n in ['kernel.macho','kernel.json']:shutil.copyfile(W/'kernel'/n,R/'kernel'/('kernel.original.macho' if n=='kernel.macho' else n))
k=R/'kernel/kernel.original.macho'
previous=R/'firmware-final';backup=R/'firmware-before-vbus173'
if previous.exists():
    assert previous.resolve().parent==R.resolve() and backup.resolve().parent==R.resolve() and not backup.exists()
    previous.rename(backup)
subprocess.run(['python3','-I','/mnt/c/Users/Zc4777/Documents/Codex/2026-11-12/f-tab-s9-ultra-wifi/work/pack-audio170.py','--kernel',str(k),'--kernel-sha256',hashlib.sha256(k.read_bytes()).hexdigest(),'--out-dir',str(R/'firmware-final'),'--build-succeeded','--reuse-metadata-compatible','--source-payload',str(R/'metadata/payload.img'),'--fd',str(V/'SILICIUM_UEFI.fd'),'--template-boot',str(V/'template-memory-fixed.img')],check=True)
print('PASS173 final package created; metadata preserved')
