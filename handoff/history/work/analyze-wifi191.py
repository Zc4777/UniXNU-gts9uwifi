from pathlib import Path
import json
import struct
import subprocess

workspace = Path(__file__).resolve().parents[1]
out = workspace / 'work/wifi191'
out.mkdir(parents=True, exist_ok=True)
tool = Path.home() / 'unixnu-work/UniXNU/scripts/audit-target-metal-discovery.py'
source = tool.read_text().split('\nregister = symbol(', 1)[0]
source = source.replace("directory = ROOT / '.cache/firmware/target-volumes/systemos-mount/System/Library/Caches/com.apple.dyld'",
                        "directory = Path.home() / 'unixnu-work/tools/mnt-systemos162/root/System/Library/Caches/com.apple.dyld'")
source = source.replace("'/Metal.framework/Metal',", "'/usr/lib/libMobileGestalt.dylib', '/Metal.framework/Metal',")
source = source.replace('require(len(images) == 4,', 'require(len(images) == 5,')
context = {'__file__': str(tool)}
exec(compile(source, str(tool), 'exec'), context)
symbols = context['symbols']
selected = {name: values for name, values in symbols.items() if any(
    key in name.lower() for key in ('wificapab', 'wi-fi', 'wificap', 'gestalt_get_wifi', 'copywificap', 'wifi_cap'))}
print(json.dumps(selected, indent=2))
(out / 'mg-symbols.json').write_text(json.dumps({name: values for name, values in symbols.items()
    if any(key in name.lower() for key in ('wifi', 'gestalt', 'capabilit'))}, indent=2))
reverse = {value: name for name, values in symbols.items() for value in values}
rows = []
for name, values in selected.items():
    for address in values:
        data = context['read'](address, 160)
        instructions = subprocess.check_output(['llvm-mc', '-triple=aarch64', '-disassemble', '--print-imm-hex'],
            input='\n'.join(' '.join(hex(byte) for byte in data[at:at + 4]) for at in range(0, len(data), 4)), text=True)
        rows.append(f'{name} {address:x}')
        lines = [line for line in instructions.splitlines() if line.strip() and not line.strip().startswith('.')]
        for index, line in enumerate(lines):
            pc = address + index * 4
            word = struct.unpack_from('<I', data, index * 4)[0]
            annotation = ''
            if word & 0x7c000000 == 0x14000000:
                immediate = word & 0x3ffffff
                if immediate & (1 << 25): immediate -= 1 << 26
                target = pc + 4 * immediate
                annotation = f' -> {target:x} {reverse.get(target, "")}'
            rows.append(f'{pc:x} {line}{annotation}')
(out / 'mg-wifi-disassembly.txt').write_text('\n'.join(rows))
print('\n'.join(rows[:95]))

target = context['pair'](0x1a0221fd0, 0)
print('WiFi key', hex(target), context['cfstring'](target))
image_entry = next(item for item in context['images'].values() if item['name'].endswith('/libMobileGestalt.dylib'))
address = image_entry['va']
size = struct.unpack('<I', context['read'](address + 20, 4))[0]
image = context['macho'](context['read'](address, 32 + size))
for segment in image['segments']:
    for section in segment['sections']:
        if section['name'] == '__cstring':
            strings = context['read'](section['va'], section['size'])
            for value in strings.split(b'\0'):
                if any(word in value.lower() for word in (b'capabilit', b'wifi', b'wi-fi', b'wlan', b'IODeviceTree:', b'IOService:')):
                    print('string', value[:180])
        if section['name'] in ('__const', '__data') and section['size'] < 2000000:
            for offset in range(0, section['size'] - 32, 8):
                location = section['va'] + offset
                if context['pointer'](location) in (target, context['pointer'](target + 16)):
                    print('key-ref', section['name'], hex(location), [hex(context['pointer'](location + index * 8)) for index in range(-1, 5)])
                    callback = context['pointer'](location + 8)
                    raw = context['read'](callback, 224)
                    text = subprocess.check_output(['llvm-mc', '-triple=aarch64', '-disassemble', '--print-imm-hex'],
                        input='\n'.join(' '.join(hex(byte) for byte in raw[at:at + 4]) for at in range(0, len(raw), 4)), text=True)
                    print('CALLBACK', hex(callback), text)
                    (out / 'wifi-callback.bin').write_bytes(raw)
                    print('callback-key', context['cfstring'](context['pair'](callback, 0)))
                    helper = context['branch'](callback + 12, linked=False)
                    print('helper', hex(helper), reverse.get(helper, ''))
                    raw = context['read'](helper, 256)
                    text = subprocess.check_output(['llvm-mc', '-triple=aarch64', '-disassemble', '--print-imm-hex'],
                        input='\n'.join(' '.join(hex(byte) for byte in raw[at:at + 4]) for at in range(0, len(raw), 4)), text=True)
                    print('HELPER', text)
