from pathlib import Path
import sys,os,subprocess,hashlib,json,struct
C=Path(__file__).resolve().parents[1];R=C/'work/wifi178';original=Path('/mnt/f/Tab S9 Ultra WIFI/tools/pack-clockfix-candidate.py')
source=original.read_text()
# Keep the proven 24MiB leading allocation gap. The 96MiB Android boot
# partition has room for a 92MiB FAT ramdisk plus the existing UEFI chain/DTB.
# The old 84MiB source/template remain readable; only this candidate grows.
for a,b in [
 ('rs == 84 * MIB and end <= len(data)','rs in (84 * MIB,92 * MIB) and end <= len(data)'),
 ('len(data) == 84 * MIB and data[510:512]','len(data) in (84 * MIB,92 * MIB) and data[510:512]'),
 ('total == 84 * 2048 and fat_sectors > 0','total * bps == len(data) and fat_sectors > 0'),
 ('str(84 * 2048)','str(92 * 2048)')]:
 assert source.count(a)==1,a;source=source.replace(a,b)
base={'__name__':'gts178_layout_base','__file__':str(original)};exec(compile(source,str(original),'exec'),base)
# Retain the exact existing Samsung audio reservation patch.
wrapper=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-12/f-tab-s9-ultra-wifi/work/pack-audio170.py').read_text()
body=wrapper[wrapper.index("g=base['main'].__globals__"):]
out=R/'firmware-layout92-ready';k=R/'kernel/kernel.original.macho';V=Path('/mnt/f/Tab S9 Ultra WIFI/out/progress-diag-v61-20261111')
sys.argv=[str(original),'--kernel',str(k),'--kernel-sha256',hashlib.sha256(k.read_bytes()).hexdigest(),'--out-dir',str(out),'--build-succeeded','--reuse-metadata-compatible','--source-payload',str(R/'metadata/payload.img'),'--fd',str(V/'SILICIUM_UEFI.fd'),'--template-boot',str(V/'template-memory-fixed.img')]
os.chdir(original.parent);exec(compile(body,'existing-audio170-wrapper','exec'))
