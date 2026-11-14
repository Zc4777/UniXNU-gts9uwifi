from pathlib import Path
import urllib.request,json,hashlib,tarfile,io,shutil
C=Path(__file__).resolve().parents[1];R=C/'work/wifi176';R.mkdir(exist_ok=True);H=Path.home()/'unixnu-work';D=H/'UniXNU-gts9uwifi';U=H/'UniXNU'
for n in ['refs','sources','tests','backups','kernel','metadata']:(R/n).mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if not (R/'baseline.json').exists():
    files={str(p.relative_to(D)):sha(p) for folder in ['package','scripts','configs'] for p in (D/folder).rglob('*') if p.is_file()}
    for n in ['board.toml','feeds.toml','proprietary-files.txt']:files[n]=sha(D/n)
    (R/'baseline.json').write_text(json.dumps(dict(files=files,base=175),indent=2))
    for n in ['board.toml','feeds.toml','proprietary-files.txt','scripts/build-gts-legacy-display.py','package/GtsLegacyDisplay.cpp']:
        p=R/'backups'/n;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(D/n,p)
def get(url):
    return urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Codex-porting-source'}),timeout=60).read()
rev='5f7f5a8a9f02f7ab45ed10a2f226e348c519a838';M=H/'Ath12kWifi'
if not M.exists():
    data=get('https://codeload.github.com/UniXNU/Ath12kWifi/tar.gz/'+rev)
    with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as tf:
        tf.extractall(H,filter='data')
    (H/('Ath12kWifi-'+rev)).rename(M)
    (M/'.source-revision.json').write_text(json.dumps(dict(repo='UniXNU/Ath12kWifi',revision=rev,archive_sha256=hashlib.sha256(data).hexdigest())))
print('Ath12kWifi',rev,flush=True)
rev='1108068537d5396edb2c63b2f8c6f5b97b0a4bbc';tree=json.loads(get('https://api.github.com/repos/UniXNU/UniXNU-sheng/git/trees/'+rev+'?recursive=1'))
(R/'refs/sheng-tree.json').write_text(json.dumps(tree));paths=[x['path'] for x in tree['tree'] if x['type']=='blob']
selected=[p for p in paths if p.startswith('package/') and any(t in Path(p).name for t in ['Wifi','Wcn','Mhi','BootResetCore'])]
selected+=['AGENTS.md','README.md','scripts/build-gop-legacy-display.py','scripts/kernel_target.py','scripts/make-device-tree.py','board.toml','configs/sheng_defconfig']
for name in selected:
    if name not in paths:continue
    p=R/'refs/sheng'/name;p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(get('https://raw.githubusercontent.com/UniXNU/UniXNU-sheng/'+rev+'/'+name))
print('Sheng files',len(selected),flush=True)
for name in ['payload.img','checks.json']:shutil.copyfile(C/'work/fix175/metadata'/name,R/'metadata'/name)
print('BASELINE recorded; inputs fetched',flush=True)
