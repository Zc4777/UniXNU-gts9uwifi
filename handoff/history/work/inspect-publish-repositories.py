from pathlib import Path
import json, subprocess, shutil, re

def run(args, cwd=None, limit=18000):
    p = subprocess.run(args, cwd=cwd, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return p.returncode, p.stdout[:limit]

roots = [Path('/home/zc4777/unixnu-work'), Path('/mnt/f/Tab S9 Ultra WIFI')]
for root in roots:
    print('ROOT', root, flush=True)
    if not root.is_dir():
        continue
    for d in [root] + sorted(p for p in root.iterdir() if p.is_dir()):
        if not (d / '.git').exists():
            continue
        print('REPOSITORY', d, flush=True)
        for cmd in [['git', 'status', '--short', '--untracked-files=no'], ['git', 'branch', '--show-current'], ['git', 'remote', '-v']]:
            code, out = run(cmd, d)
            out = re.sub(r'(https?://)[^/@\s]+:[^/@\s]+@', r'\1REDACTED@', out)
            print(json.dumps({'cmd': cmd, 'code': code, 'out': out}, ensure_ascii=False), flush=True)
        if d.name == 'UniXNU-gts9uwifi':
            for f in ['AGENTS.md', '.gitignore', 'README.md']:
                p = d / f
                if p.is_file():
                    print('FILE', p, '\n', p.read_text(errors='replace')[:16000], flush=True)

for name in ['gh', 'git', 'curl']:
    print('TOOL', name, shutil.which(name), flush=True)
if shutil.which('gh'):
    print('GH_AUTH', run(['gh', 'auth', 'status']), flush=True)

for p in [Path('/home/zc4777/unixnu-work/AGENTS.md'), Path('/home/zc4777/AGENTS.md')]:
    if p.is_file():
        print('INSTRUCTIONS', p, '\n', p.read_text(errors='replace'), flush=True)
