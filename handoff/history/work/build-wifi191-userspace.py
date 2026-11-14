from pathlib import Path
import plistlib
import subprocess

workspace = Path(__file__).resolve().parents[1]
out = workspace / 'work/wifi191/userspace'
board = Path.home() / 'unixnu-work/UniXNU-gts9uwifi'
toolchain = workspace.parents[1] / '2026-11-11/f-tab-s9-ultra-wifi/work/gpu-user-v113/toolchain'
binary = out / 'gtsgpulaunch117'
command = ['/usr/bin/clang++', '-target', 'arm64-apple-ios17.0', '-isysroot', str(toolchain / 'iPhoneOS16.5.sdk'),
    '-std=c++17', '-O2', '-Wall', '-Wextra', '-Werror', '-fno-exceptions', '-fno-rtti', '-nostdlib++',
    '--ld-path=/usr/lib/llvm-18/bin/ld64.lld', '-mlinker-version=951', '-Wl,-no_adhoc_codesign',
    str(board / 'package/GtsGpuBootLauncher120.cpp'), '-o', str(binary)]
with (out / 'launcher-build.log').open('w') as log:
    result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT)
if result.returncode:
    print((out / 'launcher-build.log').read_text())
    raise SystemExit(result.returncode)
entitlements = out / 'launcher-entitlements.plist'
entitlements.write_bytes(plistlib.dumps({'platform-application': True, 'com.apple.private.security.no-container': True}))
subprocess.run([str(toolchain / 'ldid/ldid'), '-Cadhoc', '-S' + str(entitlements),
                '-Iorg.unixnu.gtsgpulaunch117', str(binary)], check=True)
print('Built signed iOS17 Wi-Fi supervisor in existing startup carrier', flush=True)
