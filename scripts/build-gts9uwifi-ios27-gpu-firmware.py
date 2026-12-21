#!/usr/bin/env python3
"""Build the SM-X910 stock Adreno firmware object for the iPadOS 27 kernel."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile


FIRMWARE = (
    ("gmu_gen70200.bin", "_native_adreno_firmware_image",
     "1a2a419c39046d3141fc5fed5aa7f971de2db40cc7a1d89693c3e26fad64dd98"),
    ("a740_sqe.fw", "_native_adreno_sqe_firmware_image",
     "96fee336424b139100fc60b5b45a907360e4b3936d7e1d00406b9bd80ca48473"),
    ("a740_zap.mbn", "_native_adreno_zap_image",
     "b40e58cd2a91f7f31db813a9b9566752d9f5490f6858a6873ea43ed1fdfe3583"),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--firmware-dir", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--clang", default="clang", help="Clang with the arm64e Apple target")
    args = parser.parse_args()
    clang = shutil.which(args.clang)
    if clang is None:
        parser.error(f"Clang not found: {args.clang}")

    blobs = {}
    for name, _, digest in FIRMWARE:
        path = args.firmware_dir / name
        try:
            blob = path.read_bytes()
        except OSError as error:
            parser.error(f"Unable to read {path}: {error}")
        if hashlib.sha256(blob).hexdigest() != digest:
            parser.error(f"{path} does not match the pinned SM-X910 firmware digest")
        blobs[name] = blob

    out_dir = args.out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    obj = out_dir / "firmware-ios27-arm64e.o"
    manifest = {}
    with tempfile.TemporaryDirectory(dir=out_dir) as temp:
        staging = Path(temp)
        assembly = [".section __DATA_CONST,__const"]
        for name, symbol, digest in FIRMWARE:
            blob = blobs[name]
            (staging / name).write_bytes(blob)
            assembly.extend((
                ".p2align 12", f".globl {symbol}", f"{symbol}:",
                f".incbin {json.dumps(name)}", f"{symbol}_end:",
                ".p2align 3", f".globl {symbol}_size", f"{symbol}_size:",
                f".quad {symbol}_end-{symbol}",
            ))
            manifest[name] = {"bytes": len(blob), "sha256": digest}

        (staging / "firmware.S").write_text("\n".join(assembly) + "\n")
        subprocess.run([str(Path(clang).resolve()), "-target", "arm64e-apple-ios27.0", "-c",
                        "firmware.S", "-o", obj.name], cwd=staging, check=True)
        record = "firmware-inputs.json"
        (staging / record).write_text(json.dumps(manifest, indent=2) + "\n")
        (staging / record).replace(out_dir / record)
        (staging / obj.name).replace(obj)
    print(obj)


if __name__ == "__main__":
    main()
