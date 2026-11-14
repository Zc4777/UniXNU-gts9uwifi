#!/usr/bin/env python3
"""Link real VerifiedRoot and audited original-family ABI; no duplicate family."""
from pathlib import Path
import hashlib,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from kernel_target import TRIPLE
out=ROOT/'build/sheng-ufs';archive=out/'libShengUfs.a'
partial=ROOT/'build/sheng-source-drivers/source-drivers.partial.o'
# Exact OS cache input pinned by the board port's audited prelink.
cache=Path.home()/'unixnu-work/UniXNU/out/ipsw/21H461/kernelcache.decompressed'
expected='f18b4df865405f2a287b84977d7aca745e056d656d9fc9df1662970ce2969de7'
if hashlib.sha256(cache.read_bytes()).hexdigest()!=expected:raise SystemExit('Refuse storage ABI binding: different kernelcache')
source=ROOT/'scripts/data/native-storage-original-bindings.S';obj=out/'original-storage-bindings.o'
subprocess.run(['xcrun','clang','-target',TRIPLE,'-mkernel','-c',str(source),'-o',str(obj)],check=True)
subprocess.run(['ar','r',str(archive),str(partial),str(obj)],check=True)
names=subprocess.check_output(['xcrun','nm','-j','-U',str(partial)],text=True).splitlines()
if any('IOUserBlockStorageDevice' in name or 'IOBlockStorageDevice' in name for name in names):raise SystemExit('Duplicate source storage family unexpectedly present')
print('PASS: real VerifiedRoot plus audited original IOStorageFamily ABI; no source-family classes')
