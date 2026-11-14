from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import json
import subprocess

workspace = Path(__file__).resolve().parents[1]
out = workspace / 'work/upstream199'
out.mkdir(parents=True, exist_ok=True)
root = Path.home() / 'unixnu-work'
core = root / 'UniXNU'
paths = [('UniXNU', core)] + [(name, core / 'drivers' / name) for name in
    ('ArmCpu', 'Adreno740', 'AdrenoMetal', 'ArmDTPlatform', 'RamBlock', 'GopFramebuffer', 'DarwinBoot')]
paths += [('ArmSmmu4K', core / 'kits/ArmSmmu4K')]
for name in ('UniXNU-sm8550-common', 'ShengUfs'):
    if (root / name / '.git').exists():
        paths.append((name, root / name))


def command(path, *args, check=True):
    result = subprocess.run(['git', '-C', str(path), *args], text=True, capture_output=True)
    if check and result.returncode:
        raise RuntimeError(result.stderr[-1800:])
    return result


def inspect(item):
    name, path = item
    result = dict(name=name, path=str(path))
    fetch = command(path, '-c', 'fetch.recurseSubmodules=false', '-c', 'http.version=HTTP/1.1',
                    'fetch', '--no-recurse-submodules', 'origin', 'main', check=False)
    result['fetch_exit'] = fetch.returncode
    result['fetch_log'] = fetch.stderr[-1800:]
    if fetch.returncode:
        return result
    for ref in ('HEAD', 'origin/main'):
        result[ref] = command(path, 'show', '-s', '--format=%H %cs %s', ref).stdout.strip()
    result['commits'] = command(path, 'log', '--format=%h %cs %s', 'HEAD..origin/main').stdout.splitlines()
    result['upstream_files'] = command(path, 'diff', '--stat', 'HEAD..origin/main').stdout.strip()
    result['local_files'] = command(path, 'diff', '--stat').stdout.strip()
    result['remote'] = command(path, 'remote', 'get-url', 'origin').stdout.strip()
    if name != 'UniXNU':
        (out / f'{name}.upstream.diff').write_text(command(path, 'diff', 'HEAD..origin/main').stdout)
        (out / f'{name}.local.diff').write_text(command(path, 'diff').stdout)
        result['worktree_vs_upstream'] = command(path, 'diff', '--stat', 'origin/main').stdout.strip()
    return result


rows = []
with ThreadPoolExecutor(max_workers=4) as pool:
    pending = {pool.submit(inspect, item): item[0] for item in paths}
    for future in as_completed(pending):
        try:
            row = future.result()
        except Exception as error:
            row = dict(name=pending[future], error=str(error))
        rows.append(row)
        print(json.dumps(row), flush=True)
(out / 'repositories.json').write_text(json.dumps(sorted(rows, key=lambda row: row['name']), indent=2))
