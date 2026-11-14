"""Use the upstream submit validator; observe obsolete board checks separately."""
from pathlib import Path
import json
import shutil

workspace = Path(__file__).resolve().parents[1]
prior = workspace / 'work/gpu203'
out = workspace / 'work/gpu204'
board = Path.home() / 'unixnu-work/UniXNU-gts9uwifi'
out.mkdir(exist_ok=True)
for directory in ('kernel', 'metadata', 'sources', 'before204'):
    (out / directory).mkdir(exist_ok=True)
for name in ('payload.img', 'unixnu.toml', 'kernel.macho.gpuaddon', 'kernel.macho.trustcache',
             'kernel.macho.adt', 'checks.json', 'reload-layout.json'):
    shutil.copyfile(prior / 'metadata' / name, out / 'metadata' / name)
shutil.copyfile(prior / 'firmware.json', out / 'firmware.json')

def baseline(path):
    copy = out / 'before204' / path.name
    if not copy.exists():
        shutil.copyfile(path, copy)
    return copy.read_text()

path = board / 'package/GtsDesktopPolicy144.h'
text = baseline(path)
start = text.index(' // Keep the fixed ABI, alignment and mounted desktop aperture checks here.')
end = text.index(' if(method==NativeAdrenoMethodBoMap)', start)
text = text[:start] + ''' // Match the upstream dispatch contract: fixed wire sizes at this entry.
 // The core checks count, reserved flags, queue, each live BO's ownership and
 // mapped extent, permissions and CP length. It consumes only buffer_count
 // entries; unused array storage is not another command or a permission grant.
 if(method==NativeAdrenoMethodSubmit)
  return input && size==sizeof(NativeAdrenoAbiSubmit) && output==sizeof(NativeAdrenoAbiSubmitReply);
''' + text[end:]
helper = '''
// Observe the old board predicate without using it to admit GPU work. Native
// validation still has to succeed. Flags are documented in v204's change note.
static inline uint32_t gtsSubmitLegacy204(const NativeAdrenoAbiSubmit &r,uint32_t *bad)
{
 uint32_t flags=0;*bad=UINT32_MAX;
 if(!r.buffer_count||r.buffer_count>NativeAdrenoAbiMaxBuffers)flags|=1;
 if(r.reserved)flags|=2;
 if(r.wait_timeout_ns>2000000000ull)flags|=4;
 const uint64_t start=0x100000000ull,end=start+GtsDesktopVa144;
 for(unsigned i=0;i<NativeAdrenoAbiMaxBuffers;++i){
  const auto &b=r.buffers[i];uint32_t here=0;
  if(i>=r.buffer_count){if(b.handle||b.iova||b.bytes)here|=8;}
  else {
   if(!b.handle)here|=16;if(!b.bytes)here|=32;
   if(b.iova&3)here|=64;if(b.bytes&3)here|=128;
   if(b.iova<start)here|=256;
   else if(b.iova>=end)here|=512;
   else if(b.bytes>end-b.iova)here|=1024;
  }
  if(here && *bad==UINT32_MAX)*bad=i;
  flags|=here;
 }
 return flags;
}
'''
text += helper
path.write_text(text)
(out / 'sources' / path.name).write_text(text)

path = board / 'scripts/gts-desktop-compat144.py'
text = baseline(path)
needle = '            if(n<=4 || !(n%120) || status) {'
assert text.count(needle) == 1
observe = '''            if(input && input_size==sizeof(NativeAdrenoAbiSubmit)) {
                const auto &request=*static_cast<const NativeAdrenoAbiSubmit *>(input);
                uint32_t bad=UINT32_MAX;const uint32_t legacy=gtsSubmitLegacy204(request,&bad);
                if(legacy) {
                    static uint32_t reports204;const uint32_t report=__atomic_add_fetch(&reports204,1,__ATOMIC_RELAXED);
                    if(report<=8 || !(report%120) || status) {
                        NativeAdrenoAbiSubmitBuffer entry{};
                        if(bad<NativeAdrenoAbiMaxBuffers)entry=request.buffers[bad];
                        kprintf("GTSADMIT204 pid=%d n=%u count=%u legacy-flags=%x bad=%u handle=%llx iova=%llx bytes=%llu wait-ns=%llu native-status=%x\\\\n",
                            proc_selfpid(),n,request.buffer_count,legacy,bad,(unsigned long long)entry.handle,
                            (unsigned long long)entry.iova,(unsigned long long)entry.bytes,
                            (unsigned long long)request.wait_timeout_ns,status);
                    }
                }
            }
'''
text = text.replace(needle, observe + needle)
path.write_text(text)
(out / 'sources' / path.name).write_text(text)

for name in ('build', 'compact', 'pack', 'pack-audio'):
    text = (workspace / f'work/{name}203.py').read_text()
    for old, new in [('gpu203', 'gpu204'), ('kernel203', 'kernel204'),
                     ('metadata203', 'metadata204'), ('baseline203', 'baseline204'),
                     ('make_payload203', 'make_payload204'), ('reload_layout203', 'reload_layout204'),
                     ('pack-audio203.py', 'pack-audio204.py'), ('PUBLISHED203', 'PUBLISHED204'),
                     ('v203', 'v204')]:
        text = text.replace(old, new)
    (workspace / f'work/{name}204.py').write_text(text)
(out / 'change.json').write_text(json.dumps(dict(parent=203,userspace_changed=False,
    submit_entry='upstream wire contract',native_vm_validation_preserved=True,
    old_board_predicate='diagnostic only',cache_batch203_preserved=True,hardware_tested=False),indent=2))
print('Staged204 upstream submit validation, obsolete board checks observed without rejecting work; native errors retained',flush=True)
