from pathlib import Path
import hashlib,json
B=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-11/f-tab-s9-ultra-wifi')
s=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-13/f-tab-s9-ultra-wifi-172-2/work/arm64_base173.py').read_text().split('state={};writes=[];reads=[]',1)[0]
s=s.replace('gpu-process-render-v112','audio-asp-v172').replace('B=Path(__file__).resolve().parent.parent',f'B=Path({str(B)!r})')
exec(compile(s,'packed fence162 setup','exec'))
def check(fence,latest_ptr,expected):
    call('_gts_desktop_scope144',[1])
    call('_gts_runtime_wait128',[fence])
    authorized=call('_gts_runtime_write127',[0x807,latest_ptr])&1
    assert call('_gts_fence_recovery_action162',[1,1250,authorized])==expected
    assert call('_gts_runtime_write127',[0x3c45,latest_ptr])&1==0
    call('_gts_runtime_scope127',[0])
    call('_gts_desktop_scope144',[0])
call('_gts_desktop_scope144',[1])
call('_gts_runtime_scope127',[1])
call('_gts_runtime_arm127',[1250,8191])
call('_gts_runtime_commit128',[])
call('_gts_runtime_scope127',[0])
assert call('_gts_fence_recovery_action162',[0,1250,0])==0
assert call('_gts_fence_recovery_action162',[1,23,0])==0
check(1249,8191,2)
check(1250,8190,2)
check(1250,8191,1)
check(1251,8191,2)
assert call('_gts_runtime_write127',[0x807,8191])&1==0
report=dict(passed=True,hardware=False,kernel_sha256=hashlib.sha256(raw).hexdigest(),legacy_preserved=True,older_fence_deferred=True,mismatched_pointer_deferred=True,exact_committed_pointer_retry=True,scope_cleared=True,bus_halt_write_refused=True)
(R/'tests/fence173-arm64.json').write_text(json.dumps(report,indent=2)+'\n')
print('PASS162 exact committed WPTR only; older/future fence and pointer mismatch defer')
