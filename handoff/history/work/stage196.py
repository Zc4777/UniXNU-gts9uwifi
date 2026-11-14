from pathlib import Path
import difflib
import hashlib
import json
import shutil
import struct
import zlib

workspace = Path(__file__).resolve().parents[1]
previous = workspace / 'work/gpu195'
out = workspace / 'work/gpu196'
root = Path.home() / 'unixnu-work'
board = root / 'UniXNU-gts9uwifi'
for name in ('kernel', 'metadata', 'sources'):
    (out / name).mkdir(parents=True, exist_ok=True)
for name in ('payload.img', 'unixnu.toml', 'kernel.macho.gpuaddon', 'kernel.macho.trustcache', 'kernel.macho.adt', 'checks.json'):
    shutil.copyfile(previous / 'metadata' / name, out / 'metadata' / name)
shutil.copyfile(previous / 'firmware.json', out / 'firmware.json')

addon = (out / 'metadata/kernel.macho.gpuaddon').read_bytes()
expected_hash = hashlib.sha256(addon).digest()
records = []
at = 24
for _ in range(struct.unpack_from('<I', addon, 8)[0]):
    length, mode, size, packed = struct.unpack_from('<IIQQ', addon, at)
    at += 24
    name = addon[at:at + length - 1].decode()
    at += (length + 7) & ~7
    body = addon[at:at + packed]
    records.append(dict(name=name, offset=at, packed=packed, size=size,
                        crc32=f'{zlib.crc32(body):08x}', sha256=hashlib.sha256(body).hexdigest()))
    at += (packed + 7) & ~7
assert at == len(addon)
(out / 'metadata/stream-checks.json').write_text(json.dumps(dict(
    boot_sha256=expected_hash.hex(), records=records), indent=2))

# Check both sides of the boot-to-owned-memory copy. The envelope is tied to
# this kernel's unmodified v194/195 userland and trust cache, not to userdata.
header = board / 'package/GtsUserdataGpu169.h'
baseline = out / 'sources/GtsUserdataGpu169.before196.h'
if not baseline.exists():
    shutil.copyfile(header, baseline)
before = baseline.read_text()
needle = '    auto extra=static_cast<uint8_t *>(IOMalloc(Padded));'
assert before.count(needle) == 1
checks = '''    static const uint8_t BootExpected196[32]={EXPECTED196};
    gtsHash169(boot,bootBytes,digest);
    char hex196[65];
    static const char digits196[]="0123456789abcdef";
    for(unsigned i=0;i<32;++i) { hex196[i*2]=digits196[digest[i]>>4];hex196[i*2+1]=digits196[digest[i]&15]; }
    hex196[64]=0;
    const bool bootValid196=!memcmp(digest,BootExpected196,32);
    kprintf("GTSADDON196 stage=boot bytes=%llu sha256=%s valid=%u\\n",bootBytes,hex196,unsigned(bootValid196));
    if(!bootValid196)return -1;
'''.replace('EXPECTED196', ','.join(f'0x{x:02x}' for x in expected_hash))
after = before.replace(needle, checks + needle)
needle = '    memcpy(merged,boot,bootBytes);memcpy(merged+bootBytes,extra+24,Size-24);IOFree(extra,Padded);'
assert after.count(needle) == 1
after = after.replace(needle, needle + '''
    gtsHash169(merged,bootBytes,digest);
    const bool copyValid196=!memcmp(digest,BootExpected196,32);
    kprintf("GTSADDON196 stage=copy bytes=%llu valid=%u\\n",bootBytes,unsigned(copyValid196));
    if(!copyValid196) { IOFree(merged,mergedBytes);return -1; }''')
header.write_text(after)
(out / 'sources/GtsUserdataGpu169.h').write_text(after)

xnu = root / 'UniXNU/out/gts9uwifi/ipados-17.7.11-21H461/gts9uwifi/tree/.cache/xnu-work/bsd/kern/kern_exec.c'
baseline = out / 'sources/kern_exec.before196.c'
if not baseline.exists():
    shutil.copyfile(xnu, baseline)
before = baseline.read_text()
start = before.index('static int\nnative_gpu_addon_inflate(')
end = before.index('\nvolatile int native_gpu_addon_files', start)
replacement = '''static int
native_gpu_addon_inflate(const uint8_t *packed, uint64_t packed_size, uint8_t *data, uint64_t size)
{
	z_stream stream;
	memset(&stream, 0, sizeof(stream));
	stream.zalloc = native_gpu_addon_zalloc;
	stream.zfree = native_gpu_addon_zfree;
	const int init196 = inflateInit(&stream);
	if (init196 != Z_OK) {
		printf("GTSINFLATE196 init=%d bytes=%llu packed=%llu\\n", init196,
		    (unsigned long long)size, (unsigned long long)packed_size);
		return init196 == Z_MEM_ERROR ? ENOMEM : EINVAL;
	}
	/* Bound both sides of each call; retain zlib state across chunks. A spare
	 * output byte lets an exact-size (including empty) stream consume its end
	 * marker, but any output beyond the declared size is still rejected. */
	const uint64_t chunk196 = 64 * 1024;
	uint64_t supplied_in196 = 0, supplied_out196 = 0;
	uint8_t overflow196 = 0;
	const uint32_t crc196 = (uint32_t)crc32(0, packed, (uInt)packed_size);
	int result196;
	for (;;) {
		if (!stream.avail_in && supplied_in196 < packed_size) {
			const uInt length196 = (uInt)MIN(chunk196, packed_size - supplied_in196);
			stream.next_in = (Bytef *)(uintptr_t)(packed + supplied_in196);
			stream.avail_in = length196;
			supplied_in196 += length196;
		}
		if (!stream.avail_out) {
			if (supplied_out196 < size) {
				const uInt length196 = (uInt)MIN(chunk196, size - supplied_out196);
				stream.next_out = data + supplied_out196;
				stream.avail_out = length196;
				supplied_out196 += length196;
			} else {
				stream.next_out = &overflow196;
				stream.avail_out = 1;
			}
		}
		const uLong previous_in196 = stream.total_in, previous_out196 = stream.total_out;
		result196 = inflate(&stream, Z_NO_FLUSH);
		if (stream.total_out > size) { result196 = Z_DATA_ERROR; break; }
		if (result196 != Z_OK) break;
		if (stream.total_in == previous_in196 && stream.total_out == previous_out196) {
			result196 = Z_BUF_ERROR;
			break;
		}
	}
	const int valid196 = result196 == Z_STREAM_END && stream.total_in == packed_size && stream.total_out == size;
	if (!valid196 || size > 1024 * 1024) {
		const uint32_t after196 = (uint32_t)crc32(0, packed, (uInt)packed_size);
		printf("GTSINFLATE196 result=%d in=%llu/%llu out=%llu/%llu crc=%08x/%08x message=%s\\n", result196,
		    (unsigned long long)stream.total_in, (unsigned long long)packed_size,
		    (unsigned long long)stream.total_out, (unsigned long long)size, crc196, after196,
		    stream.msg ? stream.msg : "none");
	}
	inflateEnd(&stream);
	return valid196 ? 0 : (result196 == Z_MEM_ERROR ? ENOMEM : EINVAL);
}'''
after = before[:start] + replacement + before[end:]
patch_name = 'zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz-installer196-stream.patch'
(board / 'patches/xnu' / patch_name).write_text(''.join(difflib.unified_diff(
    before.splitlines(True), after.splitlines(True), fromfile='a/bsd/kern/kern_exec.c', tofile='b/bsd/kern/kern_exec.c')))
series = board / 'patches/xnu/series'
entries = series.read_text()
if patch_name not in entries:
    series.write_text(entries.rstrip() + '\n' + patch_name + '\n')
(out / 'sources/kern_exec.c').write_text(after)

for name in ('build', 'compact', 'pack', 'pack-audio'):
    source = workspace / f'work/{name}195.py'
    (workspace / f'work/{name}196.py').write_text(source.read_text().replace('195', '196'))
print('Staged196 bounded streaming inflate, boot/copy SHA256 and exact inflate diagnostics; userland unchanged', flush=True)
