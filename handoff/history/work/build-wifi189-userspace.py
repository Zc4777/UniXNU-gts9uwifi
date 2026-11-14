from pathlib import Path
import json
import plistlib
import shutil
import subprocess

workspace = Path(__file__).resolve().parents[1]
root = Path.home() / 'unixnu-work/Ath12kWifi'
out = workspace / 'work/wifi189/userspace'
out.mkdir(parents=True, exist_ok=True)
toolchain = workspace.parents[1] / '2026-11-11/f-tab-s9-ultra-wifi/work/gpu-user-v113/toolchain'
script = (root / 'tools/build-supplicant.py').read_text()
script = script.replace('"xcrun", "--sdk", "iphoneos" if args.target == "ios" else "macosx", "--show-sdk-path"',
                        '"/bin/echo", "' + str(toolchain / 'iPhoneOS16.5.sdk') + '"')
script = script.replace('"arm64e-apple-ios27.0"', '"arm64-apple-ios17.0"')
script = script.replace('"-isysroot", sdk]', '"-isysroot", sdk, "--ld-path=/usr/lib/llvm-18/bin/ld64.lld", "-mlinker-version=951", "-Wl,-no_adhoc_codesign"]')
script_path = root / 'tools/build-supplicant-gts189.py'
script_path.write_text(script)
with (out / 'build.log').open('w') as log:
    result = subprocess.run(['python3', str(script_path), '--target', 'ios', '--jobs', '4'], stdout=log, stderr=subprocess.STDOUT)
if result.returncode:
    print((out / 'build.log').read_text()[-12000:])
    raise SystemExit(result.returncode)
binary = out / 'unixnu-wpa_supplicant'
shutil.copyfile(root / 'out/wpa-ios/bin/wpa_supplicant', binary)
binary.chmod(0o755)
subprocess.run(['llvm-strip', '-S', str(binary)], check=True)
entitlements = out / 'entitlements.plist'
entitlements.write_bytes(plistlib.dumps({'platform-application': True, 'com.apple.private.security.no-container': True}))
subprocess.run([str(toolchain / 'ldid/ldid'), '-Cadhoc', '-S' + str(entitlements),
                '-Iorg.unixnu.wifi.supplicant', str(binary)], check=True)
print('Built and signed iOS17 Wi-Fi supplicant', binary, flush=True)
