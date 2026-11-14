from pathlib import Path
import hashlib
import io
import json
import os
import subprocess
import tarfile

workspace = Path(__file__).resolve().parents[1]
out = workspace / 'work/gpu199'
out.mkdir(parents=True, exist_ok=True)
root = Path.home() / 'unixnu-work'
core = root / 'UniXNU'
stage = root / 'tools/gts-turnip199'
stage.mkdir(parents=True, exist_ok=True)
revision = subprocess.check_output(['git', '-C', str(core), 'rev-parse', 'origin/main'], text=True).strip()
archive = subprocess.check_output(['git', '-C', str(core), 'archive', revision,
    'scripts/build-turnip-darwin.py', 'scripts/mesa_patch_identity.py',
    'scripts/data/adreno-compiler-inputs.json', 'patches/mesa'])
with tarfile.open(fileobj=io.BytesIO(archive)) as stream:
    stream.extractall(stage, filter='data')
pins = json.loads((stage / 'scripts/data/adreno-compiler-inputs.json').read_text())
cache = stage / '.cache'
cache.mkdir(exist_ok=True)
mesa = cache / 'mesa-work'
if not mesa.exists():
    # The source is a partial clone. A local clone asks its upload-pack to
    # traverse unavailable history; a new index can share the already present
    # object store without fetching or touching that source checkout.
    subprocess.run(['git', 'init', '-q', str(mesa)], check=True)
    source_git = Path(subprocess.check_output(['git', '-C', str(core / '.cache/mesa-work'),
        'rev-parse', '--absolute-git-dir'], text=True).strip())
    (mesa / '.git/objects/info/alternates').write_text(str(source_git / 'objects') + '\n')
    if (source_git / 'shallow').exists():
        (mesa / '.git/shallow').write_bytes((source_git / 'shallow').read_bytes())
    subprocess.run(['git', '-C', str(mesa), 'sparse-checkout', 'init', '--cone'], check=True)
    subprocess.run(['git', '-C', str(mesa), 'sparse-checkout', 'set', *pins['mesa']['sparse_directories']], check=True)
    subprocess.run(['git', '-C', str(mesa), 'checkout', '--detach', pins['mesa']['commit']], check=True)
state = out / 'turnip-source.json'
if not state.exists():
    for name in pins['patches']:
        patch = stage / name
        subprocess.run(['git', '-C', str(mesa), 'apply', '--check', str(patch)], check=True)
        subprocess.run(['git', '-C', str(mesa), 'apply', str(patch)], check=True)
    state.write_text(json.dumps(dict(core=revision, mesa=pins['mesa']['commit'], stage=str(stage),
        patches={name: hashlib.sha256((stage / name).read_bytes()).hexdigest() for name in pins['patches']}), indent=2))
for name in ('mesa-tools', 'mesa-venv'):
    target = cache / name
    if not target.exists():
        target.symlink_to(core / '.cache' / name, target_is_directory=True)
(stage / 'drivers').mkdir(exist_ok=True)
driver = stage / 'drivers/Adreno740'
if not driver.exists():
    driver.symlink_to(core / 'drivers/Adreno740', target_is_directory=True)
tools = root / 'tools/metal122'
old = workspace.parents[1] / '2026-11-11/f-tab-s9-ultra-wifi'
env = dict(os.environ, UNIXNU_SDKROOT=str(old / 'work/gpu-user-v113/toolchain/iPhoneOS16.5.sdk'),
           XNU_TOOLCHAIN_BIN=str(tools / 'ios-bin'))
env['PATH'] = ':'.join(map(str, [tools / 'bin', old / 'work/gpu-metal-v122/tools/glslang/usr/bin',
    cache / 'mesa-tools/bin', cache / 'mesa-venv/bin', env['PATH']]))
print('Building199 Turnip with', len(pins['patches']), 'current upstream patches; Mesa', pins['mesa']['commit'], flush=True)
with (out / 'turnip-build.log').open('w') as log:
    result = subprocess.run(['python3', str(stage / 'scripts/build-turnip-darwin.py'), '--target', 'ios'],
                            cwd=stage, env=env, stdout=log, stderr=subprocess.STDOUT)
if result.returncode:
    print((out / 'turnip-build.log').read_text()[-6000:], flush=True)
raise SystemExit(result.returncode)
