#!/usr/bin/env python3
"""Produce the firmware device tree the boot image carries.

The Samsung ABL does not accept an arbitrary device tree for the kernel it
loads: the tree has to describe THIS board (qcom,msm-id / qcom,board-id and a
compatible the bootloader recognises), and it has to carry the splash
reservation the bootloader passes the frame buffer through. A tree compiled
from mainline sources has neither, and ABL answers with Download mode.

So the firmware DTB is taken from the tablet's own images:

  * `vendor_boot` - the base hardware tree (root compatible `qcom,kalama`,
    msm-id 0x207, board-id 0x0, the whole /reserved-memory map). **Preferred.**
  * `dtbo`        - the Samsung overlay tree (has msm-id/board-id too, but as
    an overlay of fragments rather than a full base tree). Fallback.
  * `boot`        - usually carries no tree at all on this tablet (header v4
    with the ramdisk in init_boot), accepted for completeness.

The splash node is not in any of them; `unixnu bootimg` adds it from
`[[bootimg.dtb_node]]` in board.toml with fdtput, after this script has written
the tree.

Usage, from the assembled build tree:

    python3 scripts/fetch-gts9uwifi-dtb.py --vendor-boot dump/vendor_boot.img
    python3 scripts/fetch-gts9uwifi-dtb.py --dtbo dump/dtbo.img

Output: build/gts9uwifi/gts9uwifi.dtb
"""
import argparse
import shutil
import struct
import subprocess
import sys
from pathlib import Path

FDT_MAGIC = 0xD00DFEED
DTBO_MAGIC = 0xD7B7AB1E
OUTPUT = Path("build/gts9uwifi/gts9uwifi.dtb")


def fdt_size(data, offset):
    if offset + 8 > len(data):
        return None
    magic, size = struct.unpack_from(">II", data, offset)
    if magic != FDT_MAGIC or size < 0x40 or offset + size > len(data):
        return None
    version = struct.unpack_from(">I", data, offset + 20)[0]
    return size if 16 <= version <= 17 else None


def largest_fdt(data, start=0):
    """Scan an image for embedded device trees and return (offset, size) of the biggest."""
    best = None
    offset = data.find(struct.pack(">I", FDT_MAGIC), start)
    while offset >= 0:
        size = fdt_size(data, offset)
        if size and (best is None or size > best[1]):
            best = (offset, size)
        offset = data.find(struct.pack(">I", FDT_MAGIC), offset + 4)
    return best


def from_dtbo(data):
    """Android DTBO container: prefer its entry table, fall back to a scan."""
    if len(data) < 32 or struct.unpack_from(">I", data, 0)[0] != DTBO_MAGIC:
        return largest_fdt(data)
    total, header_size, entry_size, entry_count = struct.unpack_from(">4I", data, 4)
    best = None
    if header_size + entry_size * entry_count <= min(total, len(data)):
        for index in range(entry_count):
            offset, size = struct.unpack_from(">II", data, header_size + entry_size * index)
            if fdt_size(data, offset) == size and (best is None or size > best[1]):
                best = (offset, size)
    return best or largest_fdt(data)


def root_info(data, offset):
    """Root model and compatible strings, for the report line."""
    try:
        off_struct, off_strings = struct.unpack_from(">II", data, offset + 8)
        pos = offset + off_struct
        if struct.unpack_from(">I", data, pos)[0] != 1:   # FDT_BEGIN_NODE
            return None, None
        end = data.index(b"\0", pos + 4)
        strings = offset + off_strings
        model = compatible = None
        pos = (end + 4) & ~3
        while struct.unpack_from(">I", data, pos)[0] == 3:   # FDT_PROP
            length, nameoff = struct.unpack_from(">II", data, pos + 4)
            value = data[pos + 12:pos + 12 + length]
            name_end = data.index(b"\0", strings + nameoff)
            name = data[strings + nameoff:name_end].decode()
            if name == "model":
                model = value.rstrip(b"\0").decode("utf-8", "replace")
            elif name == "compatible":
                compatible = value.rstrip(b"\0").decode("utf-8", "replace").replace("\0", ", ")
            pos = (pos + 12 + length + 3) & ~3
        return model, compatible
    except (struct.error, ValueError):
        return None, None


def apply_identity(dtb):
    """Give the tree the board identity the Samsung ABL matches on.

    The base tree in vendor_boot describes the SoC (compatible "qcom,kalama",
    board-id 0x0 0x0) and the bootloader refuses it. The values below are the
    ones the tablet's own overlay carries (dtbo fragment root):

        model        Samsung GTS9UWIFI PROJECT (board-id,03)
        compatible   qcom,kalama-mtp, qcom,kalama, qcom,mtp
        qcom,msm-id  four (chip, revision) pairs
        qcom,board-id 0x10008, 0x3

    and the board-specific tail of the compatible list copies what the working
    Tab S9 tree uses (samsung,<device>, qcom,sm8550).
    """
    fdtput = shutil.which("fdtput")
    if not fdtput:
        print("warning: fdtput not found (apt install device-tree-compiler); "
              "the tree keeps the SoC identity and ABL may refuse it", file=sys.stderr)
        return
    commands = [
        ["-t", "s", str(dtb), "/", "model", "Samsung Galaxy Tab S9 Ultra (Wi-Fi)"],
        ["-t", "s", str(dtb), "/", "compatible",
         "qcom,kalama-mtp", "qcom,kalama", "qcom,mtp", "samsung,gts9uwifi", "qcom,sm8550"],
        ["-t", "x", str(dtb), "/", "qcom,msm-id",
         "0x218", "0x20000", "0x207", "0x20000", "0x207", "0x10000", "0x218", "0x10000"],
        ["-t", "x", str(dtb), "/", "qcom,board-id", "0x10008", "0x3"],
    ]
    for command in commands:
        result = subprocess.run([fdtput, *command], capture_output=True, text=True)
        if result.returncode != 0:
            print(f"warning: fdtput {command[4]} failed: {result.stderr.strip()}", file=sys.stderr)
    model, compatible = root_info(dtb.read_bytes(), 0)
    print(f"  identity   {model}")
    print(f"             {compatible}")


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--vendor-boot", type=Path, help="stock vendor_boot.img (preferred)")
    parser.add_argument("--dtbo", type=Path, help="stock dtbo.img")
    parser.add_argument("--boot", type=Path, help="stock boot.img")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--no-identity", action="store_true",
                        help="keep the SoC identity of the source tree "
                             "(do not set model/compatible/msm-id/board-id)")
    args = parser.parse_args()

    if not (args.vendor_boot or args.dtbo or args.boot):
        parser.error("give --vendor-boot (preferred), --dtbo or --boot: the firmware device tree "
                     "comes from the tablet, a mainline DTS does not carry msm-id/board-id")

    for path, reader in ((args.vendor_boot, largest_fdt), (args.dtbo, from_dtbo), (args.boot, largest_fdt)):
        if not path:
            continue
        data = path.read_bytes()
        size = fdt_size(data, 0)
        found = (0, size) if size else reader(data)
        if not found:
            print(f"{path}: no device tree found", file=sys.stderr)
            continue
        offset, size = found
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(data[offset:offset + size])
        model, compatible = root_info(data, offset)
        print(f"firmware DTB: {args.output} ({size} bytes from {path.name} at {offset:#x})")
        if model:
            print(f"  model      {model}")
        if compatible:
            print(f"  compatible {compatible}")
        if not args.no_identity:
            apply_identity(args.output)
        print("  unixnu bootimg adds /reserved-memory/splash_region "
              "(cont_splash_region, 0xb8000000 + 0x2b00000) through [[bootimg.dtb_node]]")
        return 0

    print("no device tree found in the given images", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
