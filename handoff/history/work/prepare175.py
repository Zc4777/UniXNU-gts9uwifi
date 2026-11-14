from pathlib import Path
import shutil,hashlib,json
C=Path(__file__).resolve().parents[1];R=C/'work/fix175';U=Path.home()/'unixnu-work/UniXNU';D=U.parent/'UniXNU-gts9uwifi';old=U/'out/feeds/QcomXnuUsbDebug-f3fe1fcc';M=U.parent/'QcomXnuUsbDebug-gts175'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(old/'kernel/QcomXnuUsbDebug.c')=='ef56ad88ebac5cda42aeacfb3e48bc67ae55fee049bcf1303097460b8fe8ce19'
if not M.exists():shutil.copytree(old,M,ignore=shutil.ignore_patterns('.git','.cache','__pycache__'))
assert (M/'kernel/QcomXnuUsbDebug.c').read_bytes()==(old/'kernel/QcomXnuUsbDebug.c').read_bytes()
inventory={str(p.relative_to(D/'package')):sha(p) for p in (D/'package').rglob('*') if p.is_file()}
(R/'baseline.json').write_text(json.dumps(dict(package=inventory,usb={str(p.relative_to(old)):sha(p) for p in old.rglob('*') if p.is_file() and p.suffix in ('.c','.h','.patch')}),indent=2))
for n in ['GtsBattery167.cpp','GtsCharge174.h']:shutil.copyfile(D/'package'/n,R/'backups'/n)
for n in ['payload.img','checks.json']:shutil.copyfile(C/'work/charge-only-v174/metadata'/n,R/'metadata'/n)
p=M/'usb/Dwc3.c';s=p.read_text();start=s.index('    id = rd(d, DWC3_GSNPSID); trace(d, DWC3_TRACE_ID, id, 0);');end=s.index('\nint dwc3_start(',start)
body=s[start:end].replace('zero(dma_cpu, DWC3_DMA_BYTES);','zero(d->dma_cpu, DWC3_DMA_BYTES);').replace('sync(d, dma_cpu, DWC3_DMA_BYTES,','sync(d, d->dma_cpu, DWC3_DMA_BYTES,').replace('(uint32_t)dma_device','(uint32_t)d->dma_device').replace('(uint32_t)(dma_device >> 32)','(uint32_t)(d->dma_device >> 32)')
needle='    wr(d, DWC3_DEVTEN, 0); wr(d, DWC3_DALEPENA, 0);'
body=body.replace(needle,'''    /* Recovery must expose a real disconnect before the host retries EP0.
     * DMA is halted above; do not rewind or clear its buffers before that. */
    if (d->initialized) {
        d->io.delay_us(d->io.cookie, 10000);
        d->io.delay_us(d->io.cookie, 10000);
    }
'''+needle+'''
    d->running=d->configured=d->dtr=d->zlp_pending=0;
    d->event_offset=d->in_length=0;
    d->control_state=CTRL_SETUP;d->control_three_stage=0;d->control_length=0;
    d->packet_size=512;d->full_speed=0;
    zero(d->active,sizeof(d->active));zero(d->resource,sizeof(d->resource));
    rx_reset(d);
''',1)
body=body.replace('    return 0;\nfail:', '    d->failed=0;\n    return 0;\nfail:')
helper='''/* Common hardware sequence for initial ownership and checked recovery.
 * Static DMA lease, USB identity and queued CPU logs survive recovery. */
static int hardware_init175(struct dwc3 *d)
{
    unsigned ep, interrupts, total_eps, in_eps;
    uint32_t id,params;
'''+body
s=s[:start]+'    return hardware_init175(d);\n}\n'+s[end:]
s=s.replace('    unsigned ep, interrupts, total_eps, in_eps;\n    uint32_t id, params;\n','',1)
idx=s.index('size_t dwc3_context_bytes(void)');s=s[:idx]+helper+'\n'+s[idx:]
a=s.index('/* One DWC3 error used to end the console');z=s.index('\nsize_t dwc3_queue(',a)
s=s[:a]+'''/* Synchronize both event-ring cursors by halting and resetting the controller.
 * Every endpoint command is checked. Require a new configuration and DTR. */
int dwc3_recover(struct dwc3 *d)
{
    int ret;
    if(!d || !d->initialized)return -1;
    ret=hardware_init175(d);
    if(!ret)ret=dwc3_start(d);
    if(ret)d->failed=ret;
    return ret;
}
'''+s[z:];p.write_text(s)
p=M/'tests/test_dwc3.c';s=(C/'work/recovery-from173/withdrawn173-test_dwc3.c').read_text().replace('PASS173','PASS175');p.write_text(s)
p=M/'kernel/QcomXnuUsbDebug.c';s=p.read_text().replace('static uint32_t usb_recoveries;','static uint32_t usb_recoveries;\nstatic uint64_t usb_retry_at;\nstatic unsigned usb_recovery_pending;')
a=s.index('static int poll_owned(void)');z=s.index('\nstatic uint64_t control_mix',a)
s=s[:a]+'''/* Keep the worker alive across a recoverable disconnect. Retry at most once
 * per second instead of exhausting a lifetime budget during a cable outage.
 * No allocation, lease replacement, PHY reset or global SMMU write occurs. */
static int poll_owned(void)
{
    int ret;
    if(native.status.phase!=QCOM_USB_DEBUG_ACTIVE)return 0;
    if(usb_recovery_pending) {
        if(counter()<usb_retry_at)return 0;
        native.status.io_failed=0;
        ret=dwc3_recover(native.core);
        usb_recoveries++;
        if(!ret && !native.status.io_failed) {
            usb_recovery_pending=0;
            native.status.core_result=0;native.status.error=0;
            buffer_status_owned();usb_diag_update();return 1;
        }
    } else {
        backlog_drain_owned();loss_notice_owned();
        ret=dwc3_poll(native.core,32);
        native.status.poll_calls++;
        native.status.last_poll_events=ret<0?0u:(uint32_t)ret;
        buffer_status_owned();
        if(ret>=0 && !native.status.io_failed){usb_diag_update();return 1;}
    }
    native.status.core_result=ret;
    native.status.error=QCOM_USB_DEBUG_CORE_POLL_FAILED;
    usb_recovery_pending=1;
    usb_retry_at=counter()+native.status.counter_frequency;
    usb_diag_update();
    return 0;
}
'''+s[z:];p.write_text(s)
assert '[USB] cold start: repeater' in s
p=M/'tests/test_domain.c';s=p.read_text()
if '#define _POSIX_C_SOURCE' not in s:p.write_text(s.replace('#include <assert.h>','#define _POSIX_C_SOURCE 200112L\n#include <assert.h>',1))
print('Staged175 isolated USB module',M,flush=True)
