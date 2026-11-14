from pathlib import Path
import difflib
import shutil

workspace = Path(__file__).resolve().parents[1]
out = workspace / 'work/gpu199'
driver = Path.home() / 'unixnu-work/UniXNU/drivers/Adreno740'
sources = out / 'sources'
sources.mkdir(parents=True, exist_ok=True)


def original(name):
    baseline = sources / (name + '.before199')
    if not baseline.exists():
        shutil.copyfile(driver / name, baseline)
    return baseline.read_text()


def replace(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


changes = {}
text = original('NativeAdrenoMemory.h')
text = replace(text, '    bool prepared_=false,quarantined_=false,',
    '    bool shared_=false; // upstream a8fa18f: device-lifetime buffers shared by every VM\n    bool prepared_=false,quarantined_=false,')
text = replace(text, '    void quarantine() {quarantined_=true;}', '''    // One failed VM retains its references; device-lifetime shared buffers
    // remain usable by other clients, as in upstream a8fa18f.
    void declareShared() {shared_=true;}
    void quarantine() {if(!shared_)quarantined_=true;}''')
changes['NativeAdrenoMemory.h'] = text
text = original('NativeAdrenoGpuContext.cpp')
text = replace(text, '        step(Prepare);', '''        for(unsigned i=0;i<GpuBufferCount;++i)buffers_[i].declareShared();
        step(Prepare);''')
changes['NativeAdrenoGpuContext.cpp'] = text
text = original('NativeAdrenoVm.cpp')
point = 'ArmSmmu4KStatus NativeAdrenoVm::observe() const'
helper = '''// Backport upstream 031f35c: an otherwise-valid route audit reporting a
// latched GPU access fault does not prove that this process's page tables broke.
// The caller still handles every configuration, route and table audit error.
extern "C" {volatile uint32_t native_adreno_global_fault[4];}
static ArmSmmu4KStatus gtsNotOurFault199(ArmSmmu4KStatus status,const ArmSmmu4KStreamResult &routes)
{
    if(status!=ArmSmmu4KFault)return status;
    native_adreno_global_fault[0]=native_adreno_global_fault[0]+1;
    native_adreno_global_fault[1]=routes.global_fault;
    return ArmSmmu4KSuccess;
}
'''
text = replace(text, point, helper + point)
call = 'ArmSmmu4KObserveStreams(&io_,streams_,context_,&routes)'
assert text.count(call) == 3
text = text.replace(call, 'gtsNotOurFault199(' + call + ',routes)')
text = text.replace('ArmSmmu4KStreamResult routes;', 'ArmSmmu4KStreamResult routes{};')
changes['NativeAdrenoVm.cpp'] = text
text = original('NativeAdrenoSubmit.cpp')
point = '''IOReturn NativeAdrenoSubmit::release(Job &job)
{
    IOReturn status=kIOReturnSuccess;
    NativeAdrenoVm *vm=job.vm?job.vm:vm_;'''
text = replace(text, point, point + '''
    // Upstream a8fa18f: a failed process VM already retains its buffers.
    // Finish that job without trying to retire those quarantined references.
    if(vm!=vm_ && vm->poisoned()) {job={};return kIOReturnSuccess;}''')
changes['NativeAdrenoSubmit.cpp'] = text
patch = []
for name, text in changes.items():
    patch.extend(difflib.unified_diff(original(name).splitlines(True), text.splitlines(True),
        fromfile='a/' + name, tofile='b/' + name))
    (driver / name).write_text(text)
    (sources / name).write_text(text)
(sources / 'adreno199-fault-isolation.patch').write_text(''.join(patch))
print('Staged199 compatible upstream a8fa18f/031f35c shared-buffer and VM fault isolation; hardware reset unchanged', flush=True)
