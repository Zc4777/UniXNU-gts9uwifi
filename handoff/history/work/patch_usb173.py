from pathlib import Path
import shutil
C=Path(__file__).resolve().parents[1];R=C/'work/audio-path-v173'
M=Path.home()/'unixnu-work/QcomXnuUsbDebug'
for name in ['usb/Dwc3.c','tests/test_dwc3.c']:
    b=R/'backups/usb'/name;b.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(M/name,b)
p=M/'usb/Dwc3.c';s=p.read_text()
# Extract the existing qualified hardware sequence and reuse it for recovery.
start=s.index('    id = rd(d, DWC3_GSNPSID); trace(d, DWC3_TRACE_ID, id, 0);')
end=s.index('\nint dwc3_start(',start)
body=s[start:end]
body=body.replace('zero(dma_cpu, DWC3_DMA_BYTES);','zero(d->dma_cpu, DWC3_DMA_BYTES);').replace('sync(d, dma_cpu, DWC3_DMA_BYTES,','sync(d, d->dma_cpu, DWC3_DMA_BYTES,').replace('(uint32_t)dma_device','(uint32_t)d->dma_device').replace('(uint32_t)(dma_device >> 32)','(uint32_t)(d->dma_device >> 32)')
needle='    wr(d, DWC3_DEVTEN, 0); wr(d, DWC3_DALEPENA, 0);'
body=body.replace(needle,needle+'''
    d->running=d->configured=d->dtr=d->zlp_pending=0;
    d->event_offset=d->in_length=0;
    d->control_state=CTRL_SETUP;d->control_three_stage=0;d->control_length=0;
    d->packet_size=512;d->full_speed=0;
    zero(d->active,sizeof(d->active));zero(d->resource,sizeof(d->resource));
    rx_reset(d);
''',1)
body=body.replace('    return 0;\nfail:', '    d->failed=0;\n    return 0;\nfail:')
helper='''/* Halt and soft-reset before resetting either side of the event ring.
 * Retain static DMA ownership and the CPU TX queue across a recovery. */
static int hardware_init173(struct dwc3 *d)
{
    unsigned ep, interrupts, total_eps, in_eps;
    uint32_t id,params;
'''+body
# body includes the closing function brace from original init.
s=s[:start]+'''    return hardware_init173(d);
}
'''+s[end:]
s=s.replace('    unsigned ep, interrupts, total_eps, in_eps;\n    uint32_t id, params;\n','',1)
idx=s.index('size_t dwc3_context_bytes(void)')
s=s[:idx]+helper+'\n'+s[idx:]
a=s.index('/* One DWC3 error used to end the console');z=s.index('\nsize_t dwc3_queue(',a)
s=s[:a]+'''/* Clearing a software failure and rewinding only event_offset cannot recover
 * the controller: its DMA producer still writes at its previous position.
 * Reuse the complete halt/reset/event-DMA/endpoint sequence. Check every
 * command result and require fresh SET_CONFIGURATION and DTR from the host.
 * The CPU TX queue remains intact; only aborted DMA/control state is reset. */
int dwc3_recover(struct dwc3 *d)
{
    int ret;
    if(!d || !d->initialized)return -1;
    ret=hardware_init173(d);
    if(!ret)ret=dwc3_start(d);
    if(ret)d->failed=ret;
    return ret;
}
'''+s[z:]
p.write_text(s)
# Add a regression after a real parser error at a nonzero producer offset.
p=M/'tests/test_dwc3.c';s=p.read_text();needle='    puts("PASS: OUT residual/cache-sync ordering, finite RX overflow, reset clearing and strict length rejection");'
assert needle in s
s=s.replace(needle,needle+'''
    assert(producer!=0);
    assert(dwc3_queue(dev,"after reconnect",15)==15);
    assert(dwc3_recover(dev)==0 && producer==0);
    dwc3_snapshot(dev,&snapshot);
    assert(snapshot.failed==0 && snapshot.event_offset==0 && snapshot.active_endpoints==0);
    assert(!snapshot.configured && !snapshot.dtr && !dwc3_ready(dev) && snapshot.queued==15);
    event(1u | (DWC3_DEVT_USBRST << 8));
    event(1u | (DWC3_DEVT_CONNECTDONE << 8));
    assert(dwc3_poll(dev,32)==2);
    setup(0,9,1,0,0);status_in(DWC3_TRBCTL_CONTROL_STATUS2);
    setup(0x21,0x22,1,0,0);status_in(DWC3_TRBCTL_CONTROL_STATUS2);
    assert(dwc3_ready(dev) && eptrb(5)->size==15);
    complete(5,0);assert(dwc3_queued(dev)==0);
    for(unsigned i=0;i<12;++i){
        event(1u | (DWC3_DEVT_DISCONN << 8));
        assert(dwc3_poll(dev,32)==1 && !dwc3_ready(dev));
        event(1u | (DWC3_DEVT_USBRST << 8));event(1u | (DWC3_DEVT_CONNECTDONE << 8));
        assert(dwc3_poll(dev,32)==2);
        setup(0,9,1,0,0);status_in(DWC3_TRBCTL_CONTROL_STATUS2);
        setup(0x21,0x22,1,0,0);status_in(DWC3_TRBCTL_CONTROL_STATUS2);
        assert(dwc3_ready(dev));
    }
    timeout_commands=1;
    assert(dwc3_recover(dev)!=0 && !dwc3_ready(dev));
    timeout_commands=0;
    assert(dwc3_recover(dev)==0);
    puts("PASS173: nonzero event offset recovery, retained queued log, fresh host enumeration/DTR, 12 hotplug cycles and failed command propagation");
''')
p.write_text(s)
print('PASS173 USB recovery patched with DMA producer reset and checked re-enumeration')
