from pathlib import Path
import subprocess,json,hashlib,shutil
C=Path(__file__).resolve().parents[1];R=C/'work/fix175';M=Path.home()/'unixnu-work/QcomXnuUsbDebug-gts175';D=M.parent/'UniXNU-gts9uwifi'
def run(args):
    p=subprocess.run(list(map(str,args)),capture_output=True,text=True)
    print(p.stdout+p.stderr,flush=True)
    if p.returncode:raise RuntimeError(str(args))
    return p.stdout
# Board snapshot increased reply capacity to 2048 without updating this test.
# Test the actual board capacity, retaining the small-buffer truncation checks.
p=M/'tests/test_usb_control.c';s=p.read_text().replace('SXNU_CONTROL_REPLY_BYTES == 512u','SXNU_CONTROL_REPLY_BYTES == 2048u').replace('512-byte status reply','2048-byte status reply');p.write_text(s)
out=run(['clang++','-std=c++17','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-fno-sanitize-recover=all','-I'+str(D/'package'),C/'work/test_charge175.cpp','-o','/tmp/charge175'])
out=run(['/tmp/charge175']);shutil.copyfile(C/'work/test_charge175.cpp',R/'tests/charge175.cpp')
(R/'tests/charge175-host.json').write_text(json.dumps(dict(passed=True,hardware=False,result=out,source_sha256=hashlib.sha256((D/'package/GtsCharge175.h').read_bytes()).hexdigest()),indent=2))
run(['python3',M/'tests/check.py','--target-clang','/usr/bin/clang','--output','/tmp/qud-check175b'])
shutil.copyfile('/tmp/qud-check175b/check-report.json',R/'tests/usb175-models.json')
s=(C/'work/test_vbus173.py').read_text().replace("R=C/'work/audio-path-v173'","R=C/'work/fix175'").replace('vbus173','vbus175')
target=C/'work/test_vbus175.py';target.write_text(s);run(['python3',target])
# Compile the real poll_owned function to exercise deferred recovery beyond
# the old lifetime limit. The fixture supplies only controller callbacks/time.
s=(M/'kernel/QcomXnuUsbDebug.c').read_text();a=s.index('static int poll_owned(void)');z=s.index('\nstatic uint64_t control_mix',a)
h='''#include <stdint.h>
#include <assert.h>
#include <stdio.h>
#define QCOM_USB_DEBUG_ACTIVE 2
#define QCOM_USB_DEBUG_CORE_POLL_FAILED 99
static struct {struct {unsigned phase,io_failed,poll_calls,last_poll_events,error;int core_result;uint64_t counter_frequency;} status;void *core;} native;
static uint32_t usb_recoveries;static uint64_t usb_retry_at,now;static unsigned usb_recovery_pending;
static unsigned attempts,polls,failures;
static uint64_t counter(void){return now;}
static void backlog_drain_owned(void){} static void loss_notice_owned(void){}
static void buffer_status_owned(void){} static void usb_diag_update(void){}
static int dwc3_poll(void *p,unsigned b){(void)p;assert(b==32);++polls;return -8;}
static int dwc3_recover(void *p){(void)p;++attempts;if(failures){--failures;return -4;}return 0;}
'''+s[a:z]+'''
int main(void){native.status.phase=2;native.status.counter_frequency=1000;
for(unsigned i=0;i<100;++i){assert(poll_owned()==0 && usb_recovery_pending);unsigned old=attempts;for(unsigned j=0;j<500;++j)assert(poll_owned()==0);assert(attempts==old);now+=1000;assert(poll_owned()==1 && !usb_recovery_pending && native.status.phase==2);}
failures=4;assert(poll_owned()==0);for(unsigned i=0;i<4;++i){now+=1000;assert(poll_owned()==0 && usb_recovery_pending && native.status.phase==2);}now+=1000;assert(poll_owned()==1 && !usb_recovery_pending && native.status.error==0);
assert(usb_recoveries==105 && attempts==105 && polls==101);puts("PASS175 real worker policy: 100 recoveries, one-second backoff, four failed resets then success; ACTIVE survives");}
'''
p=R/'tests/usb-worker175.c';p.write_text(h);run(['clang','-std=c11','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',p,'-o','/tmp/usb-worker175']);out=run(['/tmp/usb-worker175']);(R/'tests/usb-worker175.json').write_text(json.dumps(dict(passed=True,hardware=False,result=out),indent=2))
print('PASS175 source-matched charge, USB and ADC checks',flush=True)
