"""Samsung ABI overlay over the complete upstream A740 implementation."""


def replace(text, before, after):
    assert text.count(before) == 1, before
    return text.replace(before, after)


def context200(text):
    before = '        status=buffers_[i].allocate(kBytes[i],report->output_bits,true,kBytes[i]);'
    return replace(text, before, before + '''
        if(!status)status=buffers_[i].makeWriteCombined();
        if(!status && !NativeAdrenoPagesUncached(buffers_[i].spans(),buffers_[i].spanCount()))status=kIOReturnUnsupported;''')


def ring200(text):
    text = 'extern "C" bool gts_gpu_zap_ready110(void);\n' + text
    before = '''IOReturn NativeAdrenoRing::emitFramedFence(uint32_t at,uint32_t seqno,uint32_t *end,bool yield)
{'''
    text = replace(text, before, before + '''
    // The Samsung bootstrap's fixed packets were qualified before BV starts.
    // Normal desktop submissions keep upstream's complete BR/BV and yield path.
    if(seqno<24 && !yield && !stamps_ && !preempt_)return emitFence(at,seqno,end);''')
    begin = text.index('IOReturn NativeAdrenoRing::emitPrologue(')
    end = text.index('/* Writes the timestamp fence', begin)
    function = text[begin:end]
    function = replace(function, '    const uint32_t br=RingSyncThreads|RingThreadBr,',
        '    const uint32_t br=RingSyncThreads|RingThreadBr|(number<24?(1u<<27):0),')
    function = replace(function, 'syncBoth=RingSyncThreads|RingThreadBoth,both=RingThreadBoth,',
        'syncBoth=RingSyncThreads|(number<24?((1u<<27)|RingThreadBr):RingThreadBoth),both=(number<24?((1u<<27)|RingThreadBr):RingThreadBoth),')
    old = 'uint32_t words[RingPrologueWords+RingResetWords+RingTableWords+RingTableSnapshotWords+RingStampWords+RingPseudoWords]={0};'
    if old not in function:
        old = 'uint32_t words[RingPrologueWords+RingResetWords+RingTableWords+RingStampWords+RingPseudoWords]={0};'
    function = replace(function, old, 'const bool secure200=seqno_==14 && gts_gpu_zap_ready110();\n    ' + old.replace(']={0}', '+2]={0}'))
    function = replace(function, 'const uint32_t count=RingPrologueWords+',
        'const uint32_t count=(secure200?2:0)+RingPrologueWords+')
    function = replace(function, 'size_t n=packet(words,0,RingThreadControl,&br,1);',
        'size_t n=0;if(secure200){const uint32_t unsecure=0;n=packet(words,0,0x66,&unsecure,1);if(n!=2)return poison();}\n    n=packet(words,n,RingThreadControl,&br,1);')
    return text[:begin] + function + text[end:]


def userclient200(text):
    before = 'task_get_gpu_role(current_task())'
    assert text.count(before) == 3
    text = text.replace(before, 'gtsTaskGpuRole200(current_task())')
    # XNU23 task_category_policy carries the same foreground/background role
    # used by the newer task_get_gpu_role SPI, with GPU-denied tasks background.
    helper = '''#include <mach/task_policy.h>
#ifndef PRIO_DARWIN_GPU_DENY
#define PRIO_DARWIN_GPU_DENY 0x2
#endif
#ifndef PRIO_DARWIN_GPU_BACKGROUND
#define PRIO_DARWIN_GPU_BACKGROUND 0x3
#define PRIO_DARWIN_GPU_UTILITY 0x4
#define PRIO_DARWIN_GPU_UI 0x6
#endif
static int gtsTaskGpuRole200(task_t task)
{
    if(task_is_gpu_denied(task))return PRIO_DARWIN_GPU_BACKGROUND;
    task_category_policy_data_t category{};
    mach_msg_type_number_t count=TASK_CATEGORY_POLICY_COUNT;
    boolean_t defaults=false;
    if(task_policy_get(task,TASK_CATEGORY_POLICY,(task_policy_t)&category,&count,&defaults)==KERN_SUCCESS &&
       category.role==TASK_BACKGROUND_APPLICATION)return PRIO_DARWIN_GPU_BACKGROUND;
    return PRIO_DARWIN_GPU_UI;
}
'''
    point = text.index('\n', text.index('#include <kern/task.h>')) + 1
    return text[:point] + helper + text[point:]


def publish200(text):
    declaration = 'extern "C" kern_return_t iokit_physical_descriptor_close_notify(IOMemoryDescriptor *,void (*)(void *),void *) __attribute__((weak_import));'
    text = replace(text, declaration, '''using GtsDescriptorCloseNotify200=kern_return_t (*)(IOMemoryDescriptor *,void (*)(void *),void *);
static constexpr GtsDescriptorCloseNotify200 iokit_physical_descriptor_close_notify=nullptr;''')
    text = replace(text, '&iokit_physical_descriptor_close_notify!=nullptr',
                   'iokit_physical_descriptor_close_notify!=nullptr')
    text = replace(text, '                NativeAdrenoRecovery result{};',
        '                kprintf("GTSREC201 begin fault=%x far=%x/%x syndrome=%x dead=%u outstanding=%lu\\n",fault[0],fault[1],fault[2],fault[3],g.submit->deadReason(),(unsigned long)g.submit->outstanding());\n                NativeAdrenoRecovery result{};')
    point = '                native_adreno_recovery[3]=result.fence;'
    text = replace(text, point,
        '                kprintf("GTSREC201 done fence=%u status=%x guilty=%u replayed=%u stranded=%u info=%x/%x/%x/%x\\n",result.fence,uint32_t(status?status:result.status),unsigned(result.guilty!=nullptr),result.replayed,unsigned(g.submit->lastRecoveryStranded()),g.submit->recoveryInfo(0),g.submit->recoveryInfo(1),g.submit->recoveryInfo(2),g.submit->recoveryInfo(3));\n' + point)
    return text
