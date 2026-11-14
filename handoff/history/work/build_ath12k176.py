from pathlib import Path
import subprocess,json,shutil
C=Path(__file__).resolve().parents[1];R=C/'work/wifi176';H=Path.home()/'unixnu-work';M=H/'Ath12kWifi';B=C/'work/fix175/refs/UniXNU__UniXNU-sheng/scripts/build-ath12k-wifi.py'
s=B.read_text().replace('from kernel_target import TRIPLE',"TRIPLE='arm64-apple-ios17.0'")
s=s.replace("clang = subprocess.run(['xcrun', '-f', 'clang'], check=True, capture_output=True, text=True).stdout.strip()", "clang = '/opt/unixnu-linux/llvm/bin/clang'")
s=s.replace("llvm = Path(subprocess.run(['brew', '--prefix', 'llvm'], check=True, capture_output=True, text=True).stdout.strip()) / 'bin'", "llvm = Path('/usr/bin')")
runner=H/'tools/build-ath12k-gts176.py';runner.write_text(s)
out=H/'out/ath12k-gts176';out.mkdir(parents=True,exist_ok=True)
with (R/'tests/ath12k-build.log').open('wb') as log:p=subprocess.run(['python3',runner,M,out],stdout=log,stderr=subprocess.STDOUT)
print('Ath12k build exit',p.returncode,flush=True)
assert p.returncode==0
shutil.copyfile(out/'build-report.json',R/'tests/ath12k-build-report.json')
print('PASS176 production wireless objects compiled for arm64 iOS17; not yet linked or hardware enabled',flush=True)
