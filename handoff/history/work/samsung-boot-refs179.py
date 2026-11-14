from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json, re, tomllib, urllib.request

out = Path(__file__).resolve().parent / 'wifi179/refs'
out.mkdir(exist_ok=True)
def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent':'UniXNU-source-review'}), timeout=12).read()
catalog = tomllib.loads(get('https://raw.githubusercontent.com/UniXNU/UniXNU/main/devices.toml').decode())
targets = {'gts9u', 'gts7xlwifi', 'sm-t733', 'sm-t970', 'd2xq', 'q2q', 'gta4l', 'r8q'}
def inspect(item):
    repo, rev = item['repository'], item['revision']
    try:
        tree = json.loads(get(f'https://api.github.com/repos/{repo}/git/trees/{rev}?recursive=1'))['tree']
    except Exception as e:
        print(repo, e, flush=True)
        return
    selected = []
    for node in tree:
        p = node['path']
        if p in ('README.md','board.toml','porting.toml') or re.search(r'(pack|boot|payload|initrd|ramdisk).*(\.py|\.sh|\.md|\.toml)$', p, re.I):
            if node['type']=='blob' and node['size'] < 100000:
                selected.append(p)
    root = out / item['name']
    root.mkdir(exist_ok=True)
    (root/'paths.json').write_text(json.dumps(selected,indent=2))
    for p in selected[:28]:
        try:
            raw = get(f'https://raw.githubusercontent.com/{repo}/{rev}/{p}')
            dest = root / p
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(raw)
            for line in raw.decode(errors='replace').splitlines():
                if re.search(r'payload.*(MiB|size)|ramdisk.*(MiB|size|offset)|lz4|compress|vendor_boot|init_boot|payload_mib|size_mib',line,re.I):
                    print(repo,p,line[:220],flush=True)
        except Exception as e:
            print(repo,p,e,flush=True)
with ThreadPoolExecutor(max_workers=8) as workers:
    list(workers.map(inspect,[r for r in catalog['device'] if r['name'] in targets and r.get('revision')]))
