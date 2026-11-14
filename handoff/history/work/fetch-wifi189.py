from pathlib import Path
import json
import urllib.request
import base64

workspace = Path(__file__).resolve().parents[1]
tree = json.loads((workspace / 'work/wifi176/refs/sheng-tree.json').read_text())
out = workspace / 'work/wifi189/refs'
selected = {'scripts/build-wifi-userspace.py', 'scripts/check-wifi-launchd.py',
            'scripts/check-wifi-association.py', 'reports/ipados27-wifi-association.md',
            'scripts/build-ath12k-wifi.py'}
for item in tree['tree']:
    if item['path'] not in selected:
        continue
    path = out / item['path']
    path.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(item['url'], timeout=40) as response:
        record = json.load(response)
    path.write_bytes(base64.b64decode(record['content']))
    print(item['path'], flush=True)
