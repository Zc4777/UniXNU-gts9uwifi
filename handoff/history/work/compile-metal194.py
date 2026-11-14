from pathlib import Path
import subprocess

workspace = Path(__file__).resolve().parents[1]
out = workspace / 'work/gpu194'
(out / 'userspace').mkdir(exist_ok=True)
root = Path.home() / 'unixnu-work'
upstream = root / 'tools/gts-metal194/drivers/AdrenoMetal'
sdk = workspace.parents[1] / '2026-11-11/f-tab-s9-ultra-wifi/work/gpu-user-v113/toolchain/iPhoneOS16.5.sdk'
common = ['/usr/bin/clang++', '-target', 'arm64-apple-ios17.0', '-isysroot', str(sdk), '-std=c++17', '-O2',
    '-fobjc-arc', '-fblocks', '-Wno-deprecated-declarations', '-I', str(upstream), '-I', str(root / 'UniXNU/drivers/Adreno740'),
    '-I', str(root / 'UniXNU/.cache/mesa-work/include'), '-I', str(root / 'UniXNU-gts9uwifi/package'),
    '-include', str(root / 'UniXNU-gts9uwifi/package/GtsMetalSdk136.h')]
with (out / 'frontend-build.log').open('w') as log:
    result = subprocess.run(common + ['-c', str(upstream / 'NativeBridgeMetalFrontend.mm'), '-o', str(out / 'userspace/NativeBridgeMetalFrontend.o')],
        stdout=log, stderr=subprocess.STDOUT)
if result.returncode:
    print((out / 'frontend-build.log').read_text()[-10000:])
print('Latest194 frontend iOS17 compilation', result.returncode, flush=True)
raise SystemExit(result.returncode)
