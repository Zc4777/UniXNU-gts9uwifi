def submit(text):
    def replace(old,new):
        nonlocal text
        assert text.count(old)==1,old
        text=text.replace(old,new)
    text='''#include <stdint.h>
extern "C" bool gts_gpu_user_enabled113(void);
extern "C" bool gts_runtime_write127(uint32_t,uint32_t);
extern "C" void gts_gpu_context_fault94(void);

extern "C" unsigned gts_fence_recovery_action162(bool published, uint32_t submitted, bool authorized)
{
    if (!published || submitted < 24)
        return 0; // legacy bring-up recovery
    return authorized ? 1 : 2; // repeat the exact committed WPTR, or defer
}
'''+text
    replace('    if(now && stage_due(stall_stage,0,pending,50000)) {','''    const uint32_t newest = stalled->lastSubmitted();
    const unsigned recovery = gts_fence_recovery_action162(gts_gpu_user_enabled113(), newest,
        gts_runtime_write127(0x807, stalled->writePointer()));
    if(now && recovery != 2 && stage_due(stall_stage,0,pending,50000)) {''')
    replace('        (void)vm_->invalidateTlb();(void)stalled->kick();','''        if (recovery == 0)
            (void)vm_->invalidateTlb();
        const IOReturn kicked = stalled->kick();
        if (recovery == 1) {
            static unsigned reported;
            if (reported < 8 || kicked) {
                ++reported;
                kprintf("GTSFENCE162 retry pending-us=%llu fence=%u newest=%u wptr=%u status=%x\\n",
                    (unsigned long long)pending, next, newest, w0, kicked);
            }
        }''')
    replace('    if(now && stage_due(stall_stage,1,pending,200000)) {',
            '    if(now && recovery == 0 && stage_due(stall_stage,1,pending,200000)) {')
    replace('    if(stalled->stallState(words))return;', '''    if(stalled->stallState(words)) {
        if (recovery != 0) {
            kprintf("GTSFENCE162 snapshot-failed fence=%u newest=%u pending-us=%llu\\n",
                next, newest, (unsigned long long)pending);
            gts_gpu_context_fault94();
        }
        return;
    }
    if (recovery != 0) {
        static unsigned reported;
        if (reported++ < 16)
            kprintf("GTSFENCE162 stall fence=%u newest=%u pending-us=%llu retry=%u status=%x br=%u/%u bv=%u\\n",
                next, newest, (unsigned long long)pending, recovery == 1,
                words[0], words[8], words[9], words[16]);
    }''')
    replace('    const NativeAdrenoRingFence result=r->wait(fence,clock,timeout_us,&observed);\n    if(result==NativeAdrenoRingFencePoisoned)return poison();', '''    const NativeAdrenoRingFence result=r->wait(fence,clock,timeout_us,&observed);
    if(result==NativeAdrenoRingFencePoisoned) {
        if (gts_gpu_user_enabled113()) {
            kprintf("GTSFENCE162 wait-failed fence=%u observed=%u newest=%u wptr=%u\\n",
                fence, observed, r->lastSubmitted(), r->writePointer());
            gts_gpu_context_fault94();
        }
        return poison();
    }''')
    return text
