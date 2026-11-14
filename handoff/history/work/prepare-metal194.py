from pathlib import Path
import io
import json
import os
import subprocess
import tarfile

workspace = Path(__file__).resolve().parents[1]
out = workspace / 'work/gpu194'
out.mkdir(parents=True, exist_ok=True)
root = Path.home() / 'unixnu-work'
core = root / 'UniXNU'
build = root / 'tools/gts-metal194'
build.mkdir(parents=True, exist_ok=True)
(build / 'build').mkdir(exist_ok=True)
metal = core / 'drivers/AdrenoMetal'
revision = subprocess.check_output(['git', '-C', str(metal), 'rev-parse', 'origin/main'], text=True).strip()
core_revision = subprocess.check_output(['git', '-C', str(core), 'rev-parse', 'origin/main'], text=True).strip()
target = build / 'drivers/AdrenoMetal'
target.mkdir(parents=True, exist_ok=True)
archive = subprocess.check_output(['git', '-C', str(metal), 'archive', revision])
with tarfile.open(fileobj=io.BytesIO(archive)) as stream:
    stream.extractall(target, filter='data')
for relative in ('scripts/build-adreno-metal-bridge.py', 'scripts/data/gpu-metal-vulkan-inputs.json'):
    path = build / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(subprocess.check_output(['git', '-C', str(core), 'show', core_revision + ':' + relative]))
pin = json.loads((build / 'scripts/data/gpu-metal-vulkan-inputs.json').read_text())['translator']
translator = build / '.cache/gpu-reference/metal2vulkan'
translator.parent.mkdir(parents=True, exist_ok=True)
if not (translator / '.git').exists():
    subprocess.run(['git', 'clone', '--no-checkout', '--shared', str(core / '.cache/gpu-reference/metal2vulkan'), str(translator)], check=True)
have = subprocess.run(['git', '-C', str(translator), 'cat-file', '-e', pin['commit'] + '^{commit}'], capture_output=True)
if have.returncode:
    subprocess.run(['git', '-C', str(translator), '-c', 'http.version=HTTP/1.1', 'fetch', '--no-recurse-submodules', '--depth=1', pin['repository'], pin['commit']], check=True)
if not (translator / 'Cargo.toml').exists():
    subprocess.run(['git', '-C', str(translator), 'checkout', '--detach', pin['commit']], check=True)
report = {'adreno_metal': revision, 'unixnu_build_scripts': core_revision, 'translator': pin['commit'],
          'upstream_build': str(build), 'old_checkouts_preserved': True, 'hardware_tested': False}
(out / 'upstream.json').write_text(json.dumps(report, indent=2))
tools = root / 'tools/metal122'
env = dict(os.environ, CARGO_HOME=str(tools / 'cargo'), RUSTUP_HOME=str(tools / 'rustup'),
    CARGO_PROFILE_RELEASE_OPT_LEVEL='s', CARGO_PROFILE_RELEASE_CODEGEN_UNITS='1')
env['PATH'] = str(tools / 'bin') + ':' + str(tools / 'cargo/bin') + ':' + env['PATH']
env['CC_aarch64_apple_ios'] = '/usr/bin/clang'
env['CFLAGS_aarch64_apple_ios'] = '-target arm64-apple-ios17.0 -isysroot ' + str(workspace.parents[1] / '2026-11-11/f-tab-s9-ultra-wifi/work/gpu-user-v113/toolchain/iPhoneOS16.5.sdk')
env['CARGO_BUILD_JOBS'] = '8'
print('Building194 upstream Metal', revision, 'translator', pin['commit'], flush=True)
with (out / 'bridge-build.log').open('w') as log:
    result = subprocess.run(['python3', str(build / 'scripts/build-adreno-metal-bridge.py'), '--target', 'ios'], cwd=build, env=env, stdout=log, stderr=subprocess.STDOUT)
if result.returncode:
    print((out / 'bridge-build.log').read_text()[-7500:])
raise SystemExit(result.returncode)
