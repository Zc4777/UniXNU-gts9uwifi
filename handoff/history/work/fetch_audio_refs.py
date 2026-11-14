from pathlib import Path
import json, urllib.request

R = Path(__file__).resolve().parent / 'audio-refs173'
R.mkdir(exist_ok=True)
def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent':'Codex-audio-debug'}),timeout=30) as r:
        return r.read()
url='https://api.github.com/repos/agcarbajo/ubuntu-galaxy-tab-s9-ultra/git/trees/main?recursive=1'
data=json.loads(fetch(url))
(R/'ubuntu-tree.json').write_text(json.dumps(data))
for item in data['tree']:
    p=item['path']
    if any(s in p.lower() for s in ['audio','mi2s','sound','topology','sm8550.c']):
        if item['type']=='blob': print(p)
for name,url in {
    'mi2s.patch':'https://raw.githubusercontent.com/agcarbajo/ubuntu-galaxy-tab-s9-ultra/main/kernel/patches/set-mi2s-codec-dai-format.patch',
    'sc8280xp.c':'https://raw.githubusercontent.com/torvalds/linux/master/sound/soc/qcom/sc8280xp.c',
    'q6apm.c':'https://raw.githubusercontent.com/torvalds/linux/master/sound/soc/qcom/qdsp6/q6apm.c',
    'q6apm-tplg.c':'https://raw.githubusercontent.com/torvalds/linux/master/sound/soc/qcom/qdsp6/q6apm-tplg.c',
}.items():
    blob=fetch(url);(R/name).write_bytes(blob)
    if name.endswith('.patch'): print(blob.decode())
