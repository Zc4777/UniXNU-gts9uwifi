"""Remove stale desktop-only IB byte caps that turn legal submits into device loss."""
from pathlib import Path
import json
import shutil

workspace = Path(__file__).resolve().parents[1]
prior = workspace / 'work/gpu201'
out = workspace / 'work/gpu202'
board = Path.home() / 'unixnu-work/UniXNU-gts9uwifi'
out.mkdir(exist_ok=True)
for directory in ('kernel', 'metadata', 'sources', 'before202'):
    (out / directory).mkdir(exist_ok=True)
for name in ('payload.img', 'unixnu.toml', 'kernel.macho.gpuaddon', 'kernel.macho.trustcache',
             'kernel.macho.adt', 'checks.json', 'reload-layout.json'):
    shutil.copyfile(prior / 'metadata' / name, out / 'metadata' / name)
shutil.copyfile(prior / 'firmware.json', out / 'firmware.json')

path = board / 'package/GtsDesktopPolicy144.h'
copy = out / 'before202/GtsDesktopPolicy144.h'
if not copy.exists():
    shutil.copyfile(path, copy)
text = copy.read_text()
needle = ' if(method==NativeAdrenoMethodSubmit)'
start = text.index(needle)
end = text.index('\n', start)
old = text[start:end]
assert 'b.bytes>1048576' in old and 'total>4194304' in old
new = ''' // Keep the fixed ABI, alignment and mounted desktop aperture checks here.
 // NativeAdrenoUserClient/Submit validate every active BO against this client's
 // live VM and the CP's 20-bit IB length. The former extra 1MiB/IB and 4MiB/job
 // limits rejected legal Turnip submissions, which Vulkan treats as device loss.
 if(method==NativeAdrenoMethodSubmit){
  if(!input||size!=sizeof(NativeAdrenoAbiSubmit)||output!=sizeof(NativeAdrenoAbiSubmitReply))return false;
  const auto &r=*static_cast<const NativeAdrenoAbiSubmit*>(input);
  if(!r.buffer_count||r.buffer_count>NativeAdrenoAbiMaxBuffers||r.reserved||r.wait_timeout_ns>2000000000ull)return false;
  for(unsigned i=0;i<NativeAdrenoAbiMaxBuffers;++i){
   const auto &b=r.buffers[i];
   if(i>=r.buffer_count){if(b.handle||b.iova||b.bytes)return false;continue;}
   if(!b.handle||!b.bytes||(b.iova&3)||(b.bytes&3)||b.iova<0x100000000ull||
      b.iova>=0x100000000ull+GtsDesktopVa144||b.bytes>0x100000000ull+GtsDesktopVa144-b.iova)return false;
  }
  return true;
 }'''
text = text[:start] + new + text[end:]
path.write_text(text)
(out / 'sources/GtsDesktopPolicy144.h').write_text(text)

path = board / 'scripts/gts-desktop-compat144.py'
copy = out / 'before202/gts-desktop-compat144.py'
if not copy.exists():
    shutil.copyfile(path, copy)
text = copy.read_text()
needle = '            if(n<=4 || !(n%120))kprintf("GTSDESKTOP161 pid=%d submit=%u status=%x us=%llu lock-us=%llu\\\\n",proc_selfpid(),n,status,(unsigned long long)elapsed,(unsigned long long)microseconds(0,lockClock[LockWaited]));'
assert text.count(needle) == 1
new = '''            if(n<=4 || !(n%120) || status) {
                kprintf("GTSDESKTOP161 pid=%d submit=%u status=%x us=%llu lock-us=%llu\\\\n",proc_selfpid(),n,status,(unsigned long long)elapsed,(unsigned long long)microseconds(0,lockClock[LockWaited]));
                if(input && input_size==sizeof(NativeAdrenoAbiSubmit)) {
                    const auto &request=*static_cast<const NativeAdrenoAbiSubmit *>(input);
                    uint64_t total=0,largest=0;uint32_t large=0;
                    for(unsigned i=0;i<request.buffer_count && i<NativeAdrenoAbiMaxBuffers;++i) {
                        const uint64_t bytes=request.buffers[i].bytes;
                        if(bytes>largest)largest=bytes;
                        if(bytes>1048576)++large;
                        total=bytes>UINT64_MAX-total?UINT64_MAX:total+bytes;
                    }
                    kprintf("GTSSUBMIT202 pid=%d n=%u count=%u bytes=%llu largest=%llu old-single-cap=%u old-total-cap=%u wait-ns=%llu status=%x\\\\n",
                        proc_selfpid(),n,request.buffer_count,(unsigned long long)total,(unsigned long long)largest,
                        large,unsigned(total>4194304),(unsigned long long)request.wait_timeout_ns,status);
                }
            }'''
text = text.replace(needle, new)
path.write_text(text)
(out / 'sources/gts-desktop-compat144.py').write_text(text)

for name in ('build', 'compact', 'pack', 'pack-audio'):
    text = (workspace / f'work/{name}201.py').read_text()
    for old, new in [('gpu201', 'gpu202'), ('kernel201', 'kernel202'),
                     ('metadata201', 'metadata202'), ('baseline201', 'baseline202'),
                     ('make_payload201', 'make_payload202'), ('reload_layout201', 'reload_layout202'),
                     ('pack-audio201.py', 'pack-audio202.py'), ('PUBLISHED201', 'PUBLISHED202'),
                     ('v201', 'v202')]:
        text = text.replace(old, new)
    (workspace / f'work/{name}202.py').write_text(text)
(out / 'change.json').write_text(json.dumps(dict(parent=201,userspace_changed=False,
    removed_desktop_ib_byte_caps=[1048576,4194304],native_validation_preserved=True,
    fixed_abi_and_aperture_checks_preserved=True,hardware_tested=False),indent=2))
print('Staged202 remove stale desktop 1MiB/4MiB IB caps; native VM/CP validation retained; submit dimensions logged',flush=True)
