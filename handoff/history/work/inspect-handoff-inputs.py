from pathlib import Path
import subprocess, json
root = Path('/home/zc4777/unixnu-work')
for name in ['QcomXnuUsbDebug-gts175','Ath12kWifi','tools/gts-upstream200/Adreno740','tools/gts-upstream200/AdrenoMetal','tools/gts-metal194/drivers/AdrenoMetal','tools/gts-turnip199/scripts','UniXNU-gts9uwifi/patches/xnu']:
    p = root/name
    print('PATH',name,'RESOLVED',p.resolve())
    print('FILES',[(x.name,x.stat().st_size) for x in p.iterdir() if x.is_file()][:50])
for name in ['UniXNU-gts9uwifi/package/AdspFirmware.c','UniXNU-gts9uwifi/package/GtsGpuZapAsset110.h','UniXNU-gts9uwifi/package/GtsGmuFirmware177.h']:
    p = root/name
    print('HEADER',name,'\n','\n'.join(p.read_text(errors='replace').splitlines()[:12]))
out = Path(__file__).resolve().parent/'github-handoff'
for name in ['tools/gts-upstream200/Adreno740','tools/gts-upstream200/ArmCpu','ShengUfs','QcomXnuUsbDebug-gts175','Ath12kWifi','UniXNU/drivers/AdrenoMetal','UniXNU/drivers/AppleKeyStoreState','UniXNU/drivers/DarwinBoot','UniXNU/drivers/RamBlock']:
    p = root/name
    if not p.exists(): continue
    q=subprocess.run(['git','rev-parse','--show-toplevel'],cwd=p,capture_output=True,text=True)
    if q.returncode==0:
        s=subprocess.run(['git','status','--porcelain','--untracked-files=normal'],cwd=p,capture_output=True,text=True)
        print('GIT',name,'ROOT',q.stdout.strip(),'STATUS',s.stdout[:5000])
for p in [root/'tools/gts-upstream200/upstream.json',root/'tools/gts-upstream200/source.json']:
    if p.is_file(): print('PIN',p,p.read_text())
