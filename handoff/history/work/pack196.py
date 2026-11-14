from pathlib import Path
import hashlib, json, subprocess, tarfile, shutil, struct

C = Path(__file__).resolve().parents[1]
R = C / 'work/gpu196'
old = C / 'work/wifi-gpu177/firmware-final'
V = Path('/mnt/f/Tab S9 Ultra WIFI/out/progress-diag-v61-20261111')
out = R / 'firmware-final'
k = R / 'kernel/kernel.original.macho'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert json.loads((R / 'kernel/build-success.json').read_text())['exit'] == 0
subprocess.run(['python3','-I',str(C/'work/pack-audio196.py'),
    '--kernel',str(k),'--kernel-sha256',sha(k),'--out-dir',str(out),'--build-succeeded',
    '--reuse-metadata-compatible','--source-payload',str(R/'metadata/payload.img'),
    '--fd',str(V/'SILICIUM_UEFI.fd'),'--template-boot',str(V/'template-memory-fixed.img')],check=True)
original = json.loads((old/'manifest.json').read_text())
candidate = json.loads((out/'manifest.json').read_text())
assert original['boot'] == candidate['boot']
for field in ('kernel_offset_bytes','cluster_bytes'):
    assert original['payload'][field] == candidate['payload'][field]
before = original['payload']['candidate_efi_sha256']
after = candidate['payload']['candidate_efi_sha256']
assert before.keys() == after.keys()
assert set(name for name in before if before[name] != after[name]) == {'EFI/UniXNU/pad.bin','EFI/UniXNU/unixnu.toml','EFI/UniXNU/Payloads/kernel.macho','EFI/UniXNU/Payloads/kernel.macho.adt','EFI/UniXNU/Payloads/kernel.macho.gpuaddon','EFI/UniXNU/Payloads/kernel.macho.trustcache'}
image = out/'boot.img'
assert struct.unpack_from('<I',image.read_bytes(),16)[0] == 84 << 20
ap = out / 'boot-clockfix-candidate.tar'
with tarfile.open(ap) as tar:
    assert tar.getnames() == ['boot.img'] and tar.getmember('boot.img').size == 96 << 20
digest = sha(ap)
name = 'boot-wifi-driver-v196.tar'
for target in (C/'outputs'/name, Path('/mnt/f/Tab S9 Ultra WIFI/out')/name):
    assert not target.exists(),target
    shutil.copyfile(ap,target)
    assert sha(target) == digest
shutil.copyfile(R/'firmware.json',C/'outputs/v196-WiFi固件来源.json')
shutil.copyfile(C/'work/wifi178/firmware/Notice.txt',C/'outputs/v196-WiFi-firmware-Notice.txt')
(C/'outputs/v196-build-package.json').write_text(json.dumps(dict(sha256=digest,bytes=ap.stat().st_size,ramdisk_MiB=84,boot_MiB=96,leading_allocation_MiB=24,pad_bytes=candidate['payload']['pad_bytes'],kernel_offset_bytes=candidate['payload']['kernel_offset_bytes'],kernel_bytes=k.stat().st_size,hardware_tested=False,compaction=json.loads((R/'kernel/compaction.json').read_text())),indent=2))
print('PUBLISHED196',name,digest,flush=True)



