#!/usr/bin/env python3
"""Make XNU's video console print kprintf() output on this tablet.

The console is mapped but never enabled: PE_create_console() runs
initialize_screen(kPEGraphicsMode), which leaves gc_enabled FALSE, so vcputc()
drops every character. On Apple hardware the console only comes up later, in
vcattach(), and in graphics boot it stays off. With no UART on this board that
leaves panic() and kprintf() invisible, which is why every bring-up step so far
needed a reset probe.

This tool branches the `bl PE_init_printf` in arm_init() - the call right after
PE_create_console() - to a cave that first asks for the text screen
(kPETextScreen sets gc_desire_text) and then acquires it (kPEAcquireScreen then
sees graphics_now == FALSE and calls gc_enable(TRUE)). The screen is cleared and
the console starts drawing, so the kernel's own kprintf() output appears from
this point on. Pair it with the `-enable_kprintf_spam` boot argument, which is
what un-gates kprintf() in a DEVELOPMENT kernel (disable_kprintf_output).

usage:
    python patch-kernel-console.py KERNEL
    python patch-kernel-console.py KERNEL --dry-run
"""
import argparse
import importlib.util
import struct
import tempfile
from pathlib import Path

TREE = Path(__file__).resolve().parents[1]
TOOL = TREE / 'scripts/patch-xnu-entry-probe.py'

kPETextScreen = 3
kPEAcquireScreen = 4


def load_tool():
    spec = importlib.util.spec_from_file_location('entry_probe', TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def cave_source(target, ret):
    return f"""
.text
.global _start
_start:
  sub  sp, sp, #0x20
  stp  x29, x30, [sp, #0x10]
  mov  x0, #0
  mov  w1, #{kPETextScreen}
  bl   screen
  mov  x0, #0
  mov  w1, #{kPEAcquireScreen}
  bl   screen
  ldp  x29, x30, [sp, #0x10]
  add  sp, sp, #0x20
  mov  x0, #0
  mov  x16, #{(ret >> 0) & 0xFFFF}
  movk x16, #{(ret >> 16) & 0xFFFF}, lsl #16
  movk x16, #{(ret >> 32) & 0xFFFF}, lsl #32
  movk x16, #{(ret >> 48) & 0xFFFF}, lsl #48
  mov  x30, x16
  b    target
.ltorg
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('kernel', type=Path)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()

    tool = load_tool()
    data = bytearray(args.kernel.read_bytes())
    tool.load_segments(data)
    names = tool.rebase(args.kernel, data)

    screen = names.get('_initialize_screen')
    printf = names.get('_PE_init_printf')
    if screen is None or printf is None:
        raise SystemExit('the kernel lacks _initialize_screen or _PE_init_printf')

    symbols = tool.kernel_symbols(args.kernel)
    site, target = tool.find_call(data, symbols, '_arm_init', '_PE_init_printf', 1)
    print(f'arm_init: bl _PE_init_printf at {site:#x} (target {target:#x})')

    cave = max(tool.CAVES.values()) + tool.CAVE_SIZE
    if any(data[tool.file_offset(cave):tool.file_offset(cave) + 0x40]):
        raise SystemExit(f'padding at {cave:#x} is not empty; patch a pristine kernel')

    with tempfile.TemporaryDirectory() as tmp:
        blob = tool.assemble(cave_source(target, site + 4), cave,
                             {'target': target, 'screen': screen}, Path(tmp))
    print(f'console cave: {len(blob)} bytes at {cave:#x}')
    if cave + len(blob) > tool.PANIC_CAVE_END:
        raise SystemExit(f'cave ends at {cave + len(blob):#x}, padding ends at {tool.PANIC_CAVE_END:#x}')
    if args.dry_run:
        return

    start = tool.file_offset(cave)
    if any(data[start:start + len(blob)]):
        raise SystemExit(f'padding at {cave:#x} is not empty')
    data[start:start + len(blob)] = blob
    struct.pack_into('<I', data, tool.file_offset(site), tool.branch(site, cave))
    args.kernel.write_bytes(data)
    print(f'patched {args.kernel.name}: video console acquired before PE_init_printf')


if __name__ == '__main__':
    main()
