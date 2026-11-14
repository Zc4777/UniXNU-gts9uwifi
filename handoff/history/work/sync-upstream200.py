from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import hashlib
import io
import json
import shutil
import subprocess
import tarfile
import urllib.request

workspace = Path(__file__).resolve().parents[1]
out = workspace / 'work/gpu200'
out.mkdir(parents=True, exist_ok=True)
root = Path.home() / 'unixnu-work'
core = root / 'UniXNU'
stage = root / 'tools/gts-upstream200'
stage.mkdir(parents=True, exist_ok=True)
modules = [(name, core / area / name) for name, area in (
    ('Adreno740', 'drivers'), ('AdrenoMetal', 'drivers'), ('GopFramebuffer', 'drivers'),
    ('ArmCpu', 'drivers'), ('ArmDTPlatform', 'drivers'), ('DarwinBoot', 'drivers'),
    ('AdrenoFirmware', 'kits'), ('AdrenoPM4', 'kits'), ('ArmSmmu4K', 'kits'))]
modules.append(('sm8550', core / 'out/feeds/UniXNU-sm8550-common-650dc0ae'))


def run(path, *args):
    return subprocess.check_output(['git', '-C', str(path), *args])


def synchronize(item):
    name, source = item
    subprocess.run(['git', '-C', str(source), '-c', 'fetch.recurseSubmodules=false', '-c', 'http.version=HTTP/1.1',
                    'fetch', '--no-recurse-submodules', 'origin', 'main'], check=True, capture_output=True)
    revision = run(source, 'rev-parse', 'origin/main').decode().strip()
    target = stage / name
    target.mkdir(exist_ok=True)
    raw = run(source, 'archive', revision)
    with tarfile.open(fileobj=io.BytesIO(raw)) as archive:
        archive.extractall(target, filter='data')
    snapshot = out / 'before200'
    snapshot.mkdir(exist_ok=True)
    (snapshot / f'{name}.local.diff').write_bytes(run(source, 'diff', 'HEAD', '--binary'))
    row = dict(name=name, source=str(source), revision=revision, target=str(target),
        remote=run(source, 'remote', 'get-url', 'origin').decode().strip(),
        upstream_tree=run(source, 'rev-parse', revision + '^{tree}').decode().strip())
    print(name, revision, 'full upstream snapshot', flush=True)
    return row


rows = []
with ThreadPoolExecutor(max_workers=4) as pool:
    futures = [pool.submit(synchronize, item) for item in modules]
    for future in as_completed(futures):
        rows.append(future.result())
(out / 'upstream-sources.json').write_text(json.dumps(rows, indent=2))
board = root / 'UniXNU-gts9uwifi'
backup = out / 'before200/board'
for area in ('scripts', 'package'):
    for path in (board / area).iterdir():
        if path.is_file() and path.suffix in ('.py', '.cpp', '.c', '.h', '.mm'):
            target = backup / area / path.name
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.exists():
                shutil.copyfile(path, target)
refs = out / 'refs'
refs.mkdir(exist_ok=True)
for relative in ('package/GpuPowerProbe.cpp', 'scripts/build-sheng-source-drivers.py'):
    url = 'https://raw.githubusercontent.com/UniXNU/UniXNU-sheng/main/' + relative
    try:
        raw = urllib.request.urlopen(url, timeout=30).read()
        (refs / Path(relative).name).write_bytes(raw)
        print('Reference', relative, len(raw), hashlib.sha256(raw).hexdigest(), flush=True)
    except Exception as error:
        print('Reference unavailable', relative, str(error), flush=True)
print('All upstream GPU dependencies snapshotted; original checkouts and board backup retained', flush=True)
