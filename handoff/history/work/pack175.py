from pathlib import Path
import shutil,hashlib,subprocess,json
C=Path(__file__).resolve().parents[1];R=C/'work/fix175';U=Path.home()/'unixnu-work/UniXNU';W=U/'out/gts9uwifi/ipados-17.7.11-21H461/gts9uwifi';V=Path('/mnt/f/Tab S9 Ultra WIFI/out/progress-diag-v61-20261111')
assert json.loads((R/'kernel/build-success.json').read_text())['exit']==0
for n in ['kernel.macho','kernel.json']:shutil.copyfile(W/'kernel'/n,R/'kernel'/('kernel.original.macho' if n=='kernel.macho' else n))
k=R/'kernel/kernel.original.macho';b=k.read_bytes()
for m in [b'[USB] cold start: repeater',b'GTSCHG175',b'GTSPCM172']:assert m in b,m
assert b'GTSCHG174' not in b
subprocess.run(['python3','-I','/mnt/c/Users/Zc4777/Documents/Codex/2026-11-12/f-tab-s9-ultra-wifi/work/pack-audio170.py','--kernel',str(k),'--kernel-sha256',hashlib.sha256(b).hexdigest(),'--out-dir',str(R/'firmware-final'),'--build-succeeded','--reuse-metadata-compatible','--source-payload',str(R/'metadata/payload.img'),'--fd',str(V/'SILICIUM_UEFI.fd'),'--template-boot',str(V/'template-memory-fixed.img')],check=True)
print('PASS175 packed',flush=True)
