#!/usr/bin/env python3
"""Install the panic drawer and a text marker in one pass, on a pristine kernel.

Why one pass: the panic screen is 0x9fd bytes and the padding after the kernel
entry is only 0xa30 bytes, so the marker has to be placed at an address computed
from where the panic screen actually lands. Doing both here keeps that layout in
one place.

The marker branches a chosen call site to a cave that calls panic() with a string
stored in the cave, so the string appears on the frame buffer even though this
board has no display driver and no console.

usage:
    python patch-kernel-marker.py KERNEL --in _arm_init --after _arm_vm_init \
        --occurrence 1 --text K01
"""
import argparse
import importlib.util
import struct
import tempfile
from pathlib import Path

TREE = Path(__file__).resolve().parents[1]
TOOL = TREE / 'scripts/patch-xnu-entry-probe.py'


def load_tool():
    spec = importlib.util.spec_from_file_location('entry_probe', TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('kernel', type=Path)
    parser.add_argument('--in', dest='function', default='_arm_init')
    parser.add_argument('--after', dest='symbol',
                        help='place the marker after this call; omit with --at-va')
    parser.add_argument('--at-va', type=lambda v: int(v, 0),
                        help='place the marker at this raw VA (already in kernel layout)')
    parser.add_argument('--at-mmu', action='store_true',
                        help='place the marker right after the MMU is enabled')
    parser.add_argument('--occurrence', type=int, default=1)
    parser.add_argument('--text', required=True)
    args = parser.parse_args()

    tool = load_tool()
    data = bytearray(args.kernel.read_bytes())
    tool.load_segments(data)
    kernel_names = tool.rebase(args.kernel, data)          # pristine kernel only
    # rebase() only trusts the symbol table when both _panic and _vinfo exist;
    # this kernel has _panic but no _vinfo, so pin the drawer's entry explicitly.
    if '_panic' in kernel_names:
        tool.PANIC_VA = kernel_names['_panic']
    if '_vinfo' in kernel_names:
        tool.VINFO_VA = kernel_names['_vinfo']

    def word(va):
        return struct.unpack_from('<I', data, tool.file_offset(va))[0]

    # The panic drawer goes first, at the cave slot right after the probe slots.
    panic_cave = tool.CAVES[3]
    if any(data[tool.file_offset(panic_cave):tool.file_offset(panic_cave) + tool.CAVE_SIZE]):
        raise SystemExit(f'cave at {panic_cave:#x} is not empty; patch a pristine kernel')
    if word(tool.PANIC_VA) in (0, 0xFFFFFFFF):
        raise SystemExit('panic() is not where the tool expects it; patch a pristine kernel')

    with tempfile.TemporaryDirectory() as tmp:
        code, load, entry = tool.assemble_c(TREE / 'scripts/xnu-panic-screen.c', panic_cave, Path(tmp), kernel_names)
        common_entry = tool.panic_common_entry(Path(tmp), code, load)
    if load + len(code) > tool.PANIC_CAVE_END:
        raise SystemExit(f'panic screen is {len(code):#x} bytes at {load:#x}, ends at {tool.PANIC_CAVE_END:#x}')
    data[tool.file_offset(load):tool.file_offset(load) + len(code)] = code
    struct.pack_into('<I', data, tool.file_offset(tool.PANIC_VA), tool.branch(tool.PANIC_VA, entry))
    common = kernel_names.get('_panic_trap_to_debugger')
    if common is None or word(common) in (0, 0xFFFFFFFF):
        raise SystemExit('common panic funnel missing')
    struct.pack_into('<I', data, tool.file_offset(common), tool.branch(common, common_entry))

    # The marker goes right after the drawer, inside the same padding.
    marker_cave = (load + len(code) + 15) & ~15
    if marker_cave + 0x28 > tool.PANIC_CAVE_END:
        raise SystemExit(f'no room for the marker: drawer ends {load + len(code):#x}, '
                         f'padding ends {tool.PANIC_CAVE_END:#x}')
    if any(data[tool.file_offset(marker_cave):tool.file_offset(marker_cave) + 0x28]):
        raise SystemExit(f'padding at {marker_cave:#x} is not empty')

    if args.at_mmu:
        # rebase() has already located the SCTLR/ISB/CPACR sequence in this
        # kernel and set AFTER_MMU_VA; that is the one post-MMU point the
        # stage-3 reset proved reachable.
        call_va = tool.AFTER_MMU_VA
    elif args.at_va is not None:
        call_va = args.at_va
    else:
        if not args.symbol:
            raise SystemExit('--after is required unless --at-va is given')
        symbols = tool.kernel_symbols(args.kernel)
        call_va, callee = tool.find_call(data, symbols, args.function, args.symbol, args.occurrence)

    text = args.text.encode()[:16].decode(errors='replace')
    source = f"""
.text
.global _start
_start:
  adrp x0, msg
  add  x0, x0, :lo12:msg
  bl   panic_addr
  b    .
.p2align 2
msg:
  .asciz "{text}"
"""
    with tempfile.TemporaryDirectory() as tmp:
        marker = tool.assemble(source, marker_cave, {'panic_addr': kernel_names['_panic']}, Path(tmp))
    if marker_cave + len(marker) > tool.PANIC_CAVE_END:
        raise SystemExit(f'marker is {len(marker)} bytes at {marker_cave:#x}, past the padding')

    data[tool.file_offset(marker_cave):tool.file_offset(marker_cave) + len(marker)] = marker
    struct.pack_into('<I', data, tool.file_offset(call_va), tool.branch(call_va, marker_cave))
    args.kernel.write_bytes(data)
    print(f'patched {args.kernel.name}: panic screen {len(code):#x} B at {load:#x}, '
          f'marker {text!r} at {marker_cave:#x} after call #{args.occurrence} to '
          f'{args.symbol or ("MMU-on" if args.at_mmu else hex(args.at_va or 0))} '
          f'(site {call_va:#x})')


if __name__ == '__main__':
    main()
