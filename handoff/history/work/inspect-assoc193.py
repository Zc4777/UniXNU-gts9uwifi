from pathlib import Path
import json
import struct
import subprocess

workspace = Path(__file__).resolve().parents[1]
out = workspace / 'work/wifi193'
out.mkdir(exist_ok=True)
tool = Path.home() / 'unixnu-work/UniXNU/scripts/audit-target-metal-discovery.py'
source = tool.read_text().split('\nregister = symbol(', 1)[0]
source = source.replace("directory = ROOT / '.cache/firmware/target-volumes/systemos-mount/System/Library/Caches/com.apple.dyld'",
    "directory = Path.home() / 'unixnu-work/tools/mnt-systemos162/root/System/Library/Caches/com.apple.dyld'")
source = source.replace("'/Metal.framework/Metal',", "'/IO80211.framework/IO80211', '/Metal.framework/Metal',")
source = source.replace('require(len(images) == 4,', 'require(len(images) == 5,')
context = {'__file__': str(tool)}
exec(compile(source, str(tool), 'exec'), context)
symbols = context['symbols']
selected = {key: value for key, value in symbols.items() if any(word in key.lower() for word in ('association', 'assocevent', 'apple80211assoc', 'asynccansevent', 'asyncscanevent', 'errorforassociateresult', 'dispatchasyncevent'))}
(out / 'assoc-symbols.json').write_text(json.dumps(selected, indent=2))
print(json.dumps(selected, indent=2))
reverse = {address: name for name, values in symbols.items() for address in values}
all_addresses = sorted(reverse)
for name, values in selected.items():
    if not any(word in name.lower() for word in ('performassociation', 'dispatchasyncassocevent', 'apple80211associate', 'errorforassociateresult', 'dispatchasyncevent')):
        continue
    for address in values:
        end = min(next(item for item in all_addresses if item > address), address + 32768)
        raw = context['read'](address, end - address)
        output = subprocess.check_output(['llvm-mc', '-triple=aarch64', '-disassemble', '--print-imm-hex'],
            input='\n'.join(' '.join(hex(byte) for byte in raw[at:at+4]) for at in range(0, len(raw), 4)), text=True)
        lines = [line for line in output.splitlines() if line.strip() and not line.strip().startswith('.')]
        rows = []
        for index, line in enumerate(lines):
            pc = address + index * 4
            word = struct.unpack_from('<I', raw, index * 4)[0]
            note = ''
            if word & 0x7c000000 == 0x14000000:
                immediate = word & 0x3ffffff
                if immediate & (1 << 25): immediate -= 1 << 26
                target = pc + immediate * 4
                note = f' -> {target:x} {reverse.get(target, "")}'
            if word & 0x9f000000 == 0x90000000:
                try:
                    pointer = context['pair'](pc, word & 31)
                    value = context['cfstring'](pointer)
                    note = f' -> {pointer:x} {value}'
                except (SystemExit, UnicodeDecodeError):
                    pass
            rows.append(f'{pc:x} {line}{note}')
        target = out / (name.replace('/', '_') + '.txt')
        target.write_text('\n'.join(rows))
        print('disassembly', name, hex(address), len(raw), target.name)

error_table = context['pair'](symbols['__errorForAssociateResult'][0] + 12, 9)
print('error table', hex(error_table), struct.unpack('<24i', context['read'](error_table, 96)))
image_entry = next(item for item in context['images'].values() if item['name'].endswith('/IO80211'))
va = image_entry['va']
size = struct.unpack('<I', context['read'](va + 20, 4))[0]
image = context['macho'](context['read'](va, 32 + size))
section = next(section for segment in image['segments'] for section in segment['sections'] if section['name'] == '__text')
raw = context['read'](section['va'], section['size'])
for offset in range(0, len(raw), 4):
    word = struct.unpack_from('<I', raw, offset)[0]
    if word & 0x7c000000 != 0x14000000: continue
    immediate = word & 0x3ffffff
    if immediate & (1 << 25): immediate -= 1 << 26
    pc = section['va'] + offset
    if pc + immediate * 4 != symbols['__dispatchAsyncAssocEvent'][0]: continue
    label = reverse[max(item for item in all_addresses if item <= pc)]
    print('association event caller', hex(pc), label)
    block = context['read'](pc - 160, 192)
    output = subprocess.check_output(['llvm-mc', '-triple=aarch64', '-disassemble', '--print-imm-hex'],
        input='\n'.join(' '.join(hex(byte) for byte in block[at:at+4]) for at in range(0, len(block), 4)), text=True)
    lines = [line for line in output.splitlines() if line.strip() and not line.strip().startswith('.')]
    print('\n'.join(f'{pc - 160 + index * 4:x} {line}' for index, line in enumerate(lines)))
