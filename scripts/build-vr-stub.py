#!/usr/bin/env python3
"""Build the verified-root bring-up stub into an archive the kernel can link.

`component:ShengUfs` calls _vr_verify_block / _vr_xnu_crypto, which the
VerifiedRoot kit normally provides from a signed policy bundle this port does not
have. package/VrStub.c answers both with success so the UFS transport links; see
the header of that file for what that means.

Output: build/vr-stub/libVrStub.a (CONFIG_XNU_EXTRA_LD_ARCHIVES points at it).
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kernel_target import TRIPLE

out = ROOT / 'build/vr-stub'
out.mkdir(parents=True, exist_ok=True)

obj = out / 'VrStub.o'
subprocess.run(['xcrun', 'clang', '-target', TRIPLE, '-c', ROOT / 'scripts/VrStub.c',
                '-o', obj, '-O2', '-fno-builtin'], check=True)
archive = out / 'libVrStub.a'
archive.unlink(missing_ok=True)
subprocess.run(['xcrun', 'ar', 'rcs', archive, obj], check=True)
print(f'built {archive} ({archive.stat().st_size} bytes)')
