extern "C" void gts_backlight_start170(void);
extern "C" void gts_audio_start170(void);
// SPDX-License-Identifier: BSD-2-Clause-Patent
// Bounded offline original lifecycle instrument; no desktop claim.
#include <IOKit/IOPlatformExpert.h>
#include <IOKit/IODeviceMemory.h>
#include <IOKit/IODeviceTreeSupport.h>
#include <IOKit/IOLib.h>
#include <IOKit/IOWorkLoop.h>
#include <IOKit/IOTimerEventSource.h>
#include <IOKit/IOUserClient.h>
#include <libkern/c++/OSMetaClass.h>
#include <libkern/c++/OSSerialize.h>
#include <libkern/c++/OSData.h>
#include <kern/task.h>
#include <kern/thread.h>
#include <sys/proc.h>
#include <pexpert/pexpert.h>
#include <mach/kmod.h>
#include <machine/machine_routines.h>
#include <console/serial_protos.h>
extern "C" kmod_info_t g_kernel_kmod_info;
extern "C" void gts_battery_init167(void);
extern "C" void gts_battery_start167(void);
extern "C" void gts_wifi_start176(void);
extern "C" void native_legacy_display_static_init(void) __asm__("_gts_legacy_display_static_init");
extern "C" IOService *native_legacy_display_allocate(void);
static IOService *pendingLegacyDisplay;
static IOService *activeGOPNub;
#include "GtsGopPresenter142.h"
// GPU hand-off presenter (sheng-fb-gpu=1, phase 4): lives beside the display driver, which offers it frames instead of copying them.

volatile uint32_t native_legacy_gpu_fallbacks,native_legacy_gpu_last_status;
static IOService *activeLegacyDisplay;
// Keep one diagnostic mapping alive until reboot, even after backend stop.
// The pulse is permanently closed before any system-frame copy.

// The GOP mapping retained below stays readable until reboot.
extern "C" int qcom_usb_debug_register_screenshot(
    int (*capture)(void *,uint8_t *,size_t,uint32_t *,uint32_t *),void *);
struct GtsShot159 {
    const volatile uint32_t *base;
    uint32_t width,height,strideWords;
};
static GtsShot159 gtsShot159;
static int gtsCapture159(void *cookie,uint8_t *rgb,size_t capacity,uint32_t *width,uint32_t *height) {
    const auto &shot=*static_cast<const GtsShot159 *>(cookie);
    const uint32_t w=shot.width/2,h=shot.height/2;
    if(!rgb || !width || !height || !w || !h || uint64_t(w)*h*3>capacity)return 0;
    for(uint32_t y=0;y<h;++y) {
        const volatile uint32_t *row=shot.base+size_t(y)*2*shot.strideWords;
        for(uint32_t x=0;x<w;++x) {
            const uint32_t pixel=row[2*x];
            *rgb++=uint8_t(pixel>>16);*rgb++=uint8_t(pixel>>8);*rgb++=uint8_t(pixel);
        }
    }
    *width=w;*height=h;return 1;
}
static void gtsRegisterShot159(IOMemoryMap *map,const PE_Video &video) {
    if(!map || gtsShot159.base || !map->getVirtualAddress() || (map->getVirtualAddress()&3) ||
       map->getPhysicalAddress()!=video.v_baseAddr || (video.v_rowBytes&3) ||
       video.v_width<2 || video.v_height<2 || video.v_width>8192 || video.v_height>8192 ||
       video.v_rowBytes<video.v_width*4 || video.v_rowBytes/4>UINT32_MAX ||
       video.v_height>map->getLength()/video.v_rowBytes)return;
    map->retain();
    gtsShot159={reinterpret_cast<const volatile uint32_t *>(map->getVirtualAddress()),
        uint32_t(video.v_width),uint32_t(video.v_height),uint32_t(video.v_rowBytes/4)};
    if(!qcom_usb_debug_register_screenshot(gtsCapture159,&gtsShot159)) {
        gtsShot159={};map->release();return;
    }
    kprintf("GTSSHOT159 registered=1 width=%u height=%u\n",gtsShot159.width/2,gtsShot159.height/2);
}
static IORegistryEntry *unitScaleChosen;
static bool unitScaleAdded,unitRotationAdded;
static void finishUnitScalePolicy(bool keep) {
    if(unitScaleChosen && !keep) {
        if(unitScaleAdded)unitScaleChosen->removeProperty("display-scale");
        if(unitRotationAdded)unitScaleChosen->removeProperty("display-rotation");
    }
    OSSafeReleaseNULL(unitScaleChosen);unitScaleAdded=false;unitRotationAdded=false;
}
static bool publishOrMatchWord(IORegistryEntry *entry,const char *key,uint32_t value,bool &added) {
    OSObject *previous=entry->getProperty(key);
    if(previous) {
        OSData *data=OSDynamicCast(OSData,previous);uint32_t word=0;
        if(!data || data->getLength()!=sizeof(word))return false;
        memcpy(&word,data->getBytesNoCopy(),sizeof(word));return word==value;
    }
    OSData *data=OSData::withBytes(&value,sizeof(value));
    bool result=data && entry->setProperty(key,data);OSSafeReleaseNULL(data);added=result;return result;
}
extern "C" {
volatile uint32_t native_legacy_stage;
volatile int native_legacy_meta_status=-1;
volatile uint32_t native_legacy_init_result,native_legacy_start_result,native_legacy_probe_match;
volatile uint32_t native_legacy_parent_match,native_legacy_object_size,native_legacy_released;
volatile uint64_t native_legacy_object,native_legacy_nub,native_legacy_workloop;
volatile uint32_t native_legacy_guard_slot;
volatile uint64_t native_legacy_guard_object,native_legacy_guard_caller;
volatile int native_legacy_surface_status=-1;
volatile uint32_t native_legacy_surface_found;
volatile uint64_t native_legacy_video_base,native_legacy_video_bytes;
volatile uint64_t native_legacy_gop_map,native_legacy_gop_virtual,native_legacy_gop_physical,native_legacy_gop_bytes;
volatile uint32_t native_legacy_gop_width,native_legacy_gop_height;
volatile uint32_t native_legacy_registration_calls,native_legacy_properties_length;
volatile uint32_t native_legacy_dt_attached;
volatile int native_legacy_unit_scale_status=-1;
volatile uint32_t native_legacy_unit_scale_calls,native_legacy_chosen_scale,native_legacy_chosen_rotation;
volatile uint32_t native_legacy_pm_stage,native_legacy_pm_calls,native_legacy_pm_callbacks,native_legacy_pm_ordinal;
volatile int native_legacy_pm_status=-1;
volatile uint32_t native_legacy_swap_validation_calls,native_legacy_swap_validation_result,native_legacy_swap_validation_reason;
volatile uint64_t native_legacy_swap_request,native_legacy_swap_surface;
volatile uint32_t native_legacy_transfer_calls;
volatile int native_legacy_transfer_status=-1;
volatile uint64_t native_legacy_transfer_bytes,native_legacy_transfer_request;
volatile uint32_t native_legacy_retirement_calls,native_legacy_retired_generation,native_legacy_presented_generation,native_legacy_retired_frames;
volatile uint64_t native_legacy_retired_current,native_legacy_retired_pending;
char native_legacy_properties[4096];
volatile uint32_t native_legacy_client_calls,native_legacy_client_type;
volatile int native_legacy_client_pid,native_legacy_client_status=-1;
volatile uint64_t native_legacy_client_task,native_legacy_client_object;
char native_legacy_client_class[64];
extern kern_return_t OSKextLoadKextWithIdentifier(const char *);
volatile uint32_t native_legacy_prepare_calls,native_legacy_prepare_reason,native_legacy_prepare_attempts;
volatile uint32_t native_legacy_prepare_failures,native_legacy_prepare_retried,native_legacy_prepare_max_attempts;
volatile uint64_t native_legacy_prepare_wait_us;

static uint64_t probeNowUs(void) {uint64_t ns;absolutetime_to_nanoseconds(mach_absolute_time(),&ns);return ns/1000;}
// This build has XNU_BOOT_PROGRESS=0: there is no diagnostic framebuffer painter to yield.
static volatile uint32_t gts_scanout_console_state52;
bool native_legacy_prepare_scanout(void) {
    native_legacy_prepare_calls=native_legacy_prepare_calls+1;
    if(ml_at_interrupt_context() || !ml_get_interrupts_enabled()) {native_legacy_prepare_reason=1;return false;}
    if(!native_legacy_gop_map || !native_legacy_gop_width || !native_legacy_gop_height) {native_legacy_prepare_reason=2;return false;}
    unsigned enabled=1;PE_parse_boot_argn("gts-console-handoff",&enabled,sizeof(enabled));
    if(enabled!=1){gts_scanout_console_state52=3;return true;}
    if(__sync_bool_compare_and_swap(&gts_scanout_console_state52,0,1)) {
        kprintf("GTSCONSOLE56 before-pause=1\n");
        // Pause the existing video console and select the serial console; no progress initialization or release.
        int error=PE_initialize_console(nullptr,kPEDisableScreen);
        if(error){gts_scanout_console_state52=0;native_legacy_prepare_reason=3;return false;}
        __sync_synchronize();gts_scanout_console_state52=4;
        kprintf("GTSCONSOLE56 paused=1 serial=%u gop=%ux%u\n",console_is_serial(),native_legacy_gop_width,native_legacy_gop_height);
    }
    return gts_scanout_console_state52==4;
}
// GPU fence reporting is supplied by the linked official NativeAdrenoPublish bridge.
__attribute__((noinline)) void native_legacy_display_checkpoint(void) {
 kprintf("GTSDISPLAY48 stage=%u meta=%d parent=%u init=%u surface=%d/%u probe=%u start=%u dt=%u reg=%u video=%ux%u bytes=%llu PM=%u/%d guard=%u active=%d/%d\n",native_legacy_stage,native_legacy_meta_status,native_legacy_parent_match,native_legacy_init_result,native_legacy_surface_status,native_legacy_surface_found,native_legacy_probe_match,native_legacy_start_result,native_legacy_dt_attached,native_legacy_registration_calls,native_legacy_gop_width,native_legacy_gop_height,native_legacy_gop_bytes,native_legacy_pm_stage,native_legacy_pm_status,native_legacy_guard_slot,activeLegacyDisplay!=nullptr,activeGOPNub!=nullptr);
 __asm__ volatile("" ::: "memory");
}
__attribute__((noinline)) void native_legacy_gop_mapping_checkpoint(void) {__asm__ volatile("" ::: "memory");}
__attribute__((noinline)) void native_legacy_client_checkpoint(void) {__asm__ volatile("" ::: "memory");}
void native_legacy_pm_observed(unsigned stage,IOReturn status,unsigned long ordinal) {
    native_legacy_pm_stage=stage;native_legacy_pm_status=status;native_legacy_pm_ordinal=(uint32_t)ordinal;
    native_legacy_pm_calls=native_legacy_pm_calls+1;
    if(stage==3)native_legacy_pm_callbacks=native_legacy_pm_callbacks+1;
}
__attribute__((noinline)) void native_legacy_swap_validation_checkpoint(bool,unsigned,const void *,const void *) {__asm__ volatile("" ::: "memory");}
// Last rejected swap request, copied from the original request layout the validator reads (offsets
// qualified in NativeLegacyDisplay::validateSwap). Observation only; nothing here changes the verdict.
volatile uint32_t native_legacy_swap_accepted_count,native_legacy_swap_rejected_count,native_legacy_rej_reason;
volatile uint64_t native_legacy_rej_surfaces[4];
volatile uint32_t native_legacy_rej_state[3],native_legacy_rej_options[3],native_legacy_rej_size[2],native_legacy_rej_rects[2][4];
char native_legacy_rej_class[32];
volatile uint64_t native_legacy_rej_surface[7];   // width, height, format, planes, stride, allocation, descriptor bytes of the last rejected surface
void native_legacy_surface_rejected(uint64_t width,uint64_t height,uint32_t format,uint32_t planes,uint64_t stride,uint64_t allocation,uint64_t bytes) {
    native_legacy_rej_surface[0]=width;native_legacy_rej_surface[1]=height;native_legacy_rej_surface[2]=format;native_legacy_rej_surface[3]=planes;
    native_legacy_rej_surface[4]=stride;native_legacy_rej_surface[5]=allocation;native_legacy_rej_surface[6]=bytes;
}
static void recordRejectedSwap(unsigned reason,const void *request,const void *surface) {
    const unsigned char *bytes=reinterpret_cast<const unsigned char *>(request);
    if(!bytes)return;
    native_legacy_rej_reason=reason;
    uint64_t surfaces[4]={};memcpy(surfaces,bytes+2624,sizeof(surfaces));
    for(unsigned i=0;i<4;++i)native_legacy_rej_surfaces[i]=surfaces[i];
    const unsigned stateOffsets[3]={792,796,800},optionOffsets[3]={804,808,812};
    for(unsigned i=0;i<3;++i){uint32_t a=0,b=0;memcpy(&a,bytes+stateOffsets[i],4);memcpy(&b,bytes+optionOffsets[i],4);
        native_legacy_rej_state[i]=a;native_legacy_rej_options[i]=b;}
    uint32_t w=0,h=0;memcpy(&w,bytes+816,4);memcpy(&h,bytes+820,4);native_legacy_rej_size[0]=w;native_legacy_rej_size[1]=h;
    const unsigned rectOffsets[2]={17,81};
    for(unsigned r=0;r<2;++r){uint32_t rect[4]={};memcpy(rect,bytes+rectOffsets[r],sizeof(rect));
        for(unsigned i=0;i<4;++i)native_legacy_rej_rects[r][i]=rect[i];}
    char name[32]={};
    if(surface){const OSObject *object=reinterpret_cast<const OSObject *>(surface);
        const OSMetaClass *meta=object->getMetaClass();const char *cls=meta?meta->getClassName():nullptr;
        if(cls)strlcpy(name,cls,sizeof(name));}
    memcpy(native_legacy_rej_class,name,sizeof(name));
    static unsigned reported170=0;
    if(reported170++<4)kprintf("GTSREJECT170 reason=%u masks=%x/%x/%x options=%x/%x/%x dims=%u/%u rect0=%u/%u/%u/%u rect1=%u/%u/%u/%u surface=%llu/%llu fmt=%x planes=%u stride=%llu bytes=%llu/%llu\n",
        reason,native_legacy_rej_state[0],native_legacy_rej_state[1],native_legacy_rej_state[2],
        native_legacy_rej_options[0],native_legacy_rej_options[1],native_legacy_rej_options[2],
        native_legacy_rej_size[0],native_legacy_rej_size[1],native_legacy_rej_rects[0][0],native_legacy_rej_rects[0][1],native_legacy_rej_rects[0][2],native_legacy_rej_rects[0][3],
        native_legacy_rej_rects[1][0],native_legacy_rej_rects[1][1],native_legacy_rej_rects[1][2],native_legacy_rej_rects[1][3],
        native_legacy_rej_surface[0],native_legacy_rej_surface[1],unsigned(native_legacy_rej_surface[2]),unsigned(native_legacy_rej_surface[3]),native_legacy_rej_surface[4],native_legacy_rej_surface[5],native_legacy_rej_surface[6]);

}
// Content statistics of presented frames (copy = kind 0, blank fill = kind 1): the first 32 are kept, with the time
// in seconds since the first frame. A per-frame record shows the animation cadence and when the OS blanks the panel.
#define NATIVE_LEGACY_FRAMES 32
volatile uint32_t native_legacy_frame_count;
volatile uint32_t native_legacy_frame_kind[NATIVE_LEGACY_FRAMES];
volatile uint32_t native_legacy_frame_time[NATIVE_LEGACY_FRAMES];
volatile uint64_t native_legacy_frame_stats[NATIVE_LEGACY_FRAMES][5];
static uint64_t frameEpoch;
void native_legacy_frame_observed(unsigned kind,uint64_t count,uint64_t minx,uint64_t miny,uint64_t maxx,uint64_t maxy) {
    uint32_t n=native_legacy_frame_count;
    uint64_t now,frequency;
    __asm__ volatile("isb\n\tmrs %0, cntpct_el0":"=r"(now));__asm__ volatile("mrs %0, cntfrq_el0":"=r"(frequency));
    if(!frameEpoch)frameEpoch=now;
    if(n<NATIVE_LEGACY_FRAMES) {
        native_legacy_frame_kind[n]=kind;
        native_legacy_frame_time[n]=frequency?(uint32_t)((now-frameEpoch)/frequency):0;
        native_legacy_frame_stats[n][0]=count;native_legacy_frame_stats[n][1]=minx;native_legacy_frame_stats[n][2]=miny;
        native_legacy_frame_stats[n][3]=maxx;native_legacy_frame_stats[n][4]=maxy;
    }
    native_legacy_frame_count=n+1;
    if(kind==1){static unsigned blankReports60;if(blankReports60++<16)kprintf("GTSPOWER60 system-blank=%u frame=%u\n",blankReports60,n+1);}
    if(n<8)kprintf("GTSPIXEL56 frame=%u kind=%u nonblack=%llu box=%llu/%llu/%llu/%llu\n",n+1,kind,count,minx,miny,maxx,maxy);
}
volatile uint32_t native_legacy_frame_colors[8][4];
volatile uint64_t native_legacy_frame_color_counts[8][4],native_legacy_frame_color_other[8];
// Called right after the matching native_legacy_frame_observed(); fills slot count-1 (or the blank slot).
void native_legacy_frame_colors_observed(const uint32_t *colors,const uint64_t *counts,uint64_t other) {
    uint32_t n=native_legacy_frame_count;
    if(!n || n>8)return;   // dominant colours are kept for the first eight frames only
    n-=1;
    for(unsigned i=0;i<4;++i){native_legacy_frame_colors[n][i]=colors[i];native_legacy_frame_color_counts[n][i]=counts[i];}
    native_legacy_frame_color_other[n]=other;
    kprintf("GTSPIXEL56 palette frame=%u colors=%08x/%08x/%08x/%08x counts=%llu/%llu/%llu/%llu other=%llu\n",n+1,colors[0],colors[1],colors[2],colors[3],counts[0],counts[1],counts[2],counts[3],other);
}
// The life of every accepted swap, from the kernel's side: validated (the client submitted it), offered to the GPU copy (or started on the CPU),
// and retired. Times are microseconds since boot; the last 64 are kept.
struct SwapEvent {uint64_t submitted,offered,done;uint32_t number;};
static SwapEvent swapEvents[64];static uint32_t swapEventCount;
extern "C" void native_legacy_swap_stage(unsigned stage) {
    const uint64_t now=probeNowUs();
    uint32_t total=swapEventCount;
    if(stage==0) {
        SwapEvent &e=swapEvents[total%64];e={now,0,0,total+1};swapEventCount=total+1;return;
    }
    uint32_t first=total>64?total-64:0;
    for(uint32_t i=first;i<total;++i) {
        SwapEvent &e=swapEvents[i%64];
        if(stage==1 && !e.offered && !e.done){e.offered=now;return;}
        if(stage==2 && !e.done){e.done=now;if(!e.offered)e.offered=now;return;}
    }
}
extern "C" unsigned native_legacy_swap_timeline(char *out,unsigned cap) {
    unsigned at=0;out[0]=0;
    uint32_t total=swapEventCount,first=total>40?total-40:0;
    for(uint32_t i=first;i<total && at+90<cap;++i) {
        const SwapEvent &e=swapEvents[i%64];
        uint64_t previous=i>first?swapEvents[(i-1)%64].submitted:e.submitted;
        at+=snprintf(out+at,cap-at,"W%u t=%llu.%03llus +%llums offer=%lldms done=%lldms\n",e.number,(unsigned long long)(e.submitted/1000000),
            (unsigned long long)((e.submitted/1000)%1000),(unsigned long long)((e.submitted-previous)/1000),
            e.offered?(long long)((e.offered-e.submitted)/1000):-1LL,e.done?(long long)((e.done-e.submitted)/1000):-1LL);
    }
    return at;
}
// The display refresh tick (NativeLegacyDisplay, sheng-vsync): vsync messages sent, arms, idle stops, late ticks, starts, refresh
// properties reported at that rate, and the rate.
static volatile uint64_t vsyncEvents[6];
static volatile unsigned vsyncHz;
void native_legacy_vsync_observed(unsigned event,unsigned hz) {
    if(event<6)vsyncEvents[event]=vsyncEvents[event]+1;
    vsyncHz=hz;
}
extern "C" unsigned native_legacy_prepare_report(char *out,unsigned cap) {
    return snprintf(out,cap,"prepare calls=%u failures=%u retried=%u max_attempts=%u waited_ms=%llu vsync hz=%u sent=%llu arms=%llu idle=%llu late=%llu start=%llu refresh=%llu",
        native_legacy_prepare_calls,native_legacy_prepare_failures,native_legacy_prepare_retried,native_legacy_prepare_max_attempts,
        (unsigned long long)(native_legacy_prepare_wait_us/1000),vsyncHz,(unsigned long long)vsyncEvents[1],(unsigned long long)vsyncEvents[0],
        (unsigned long long)vsyncEvents[2],(unsigned long long)vsyncEvents[3],(unsigned long long)vsyncEvents[4],(unsigned long long)vsyncEvents[5]);
}
void native_legacy_swap_validation_observed(bool accepted,unsigned reason,const void *request,const void *surface) {
    if(accepted)native_legacy_swap_stage(0);
    if(accepted)native_legacy_swap_accepted_count=native_legacy_swap_accepted_count+1;
    else {native_legacy_swap_rejected_count=native_legacy_swap_rejected_count+1;recordRejectedSwap(reason,request,surface);}
    native_legacy_swap_validation_calls=native_legacy_swap_validation_calls+1;
    native_legacy_swap_validation_result=accepted;native_legacy_swap_validation_reason=reason;
    native_legacy_swap_request=(uintptr_t)request;native_legacy_swap_surface=(uintptr_t)surface;
    if(native_legacy_swap_validation_calls<=12)kprintf("GTSSCANOUT52 validate n=%u accepted=%d reason=%u\n",native_legacy_swap_validation_calls,accepted,reason);
    native_legacy_swap_validation_checkpoint(accepted,reason,request,surface);
}
// Time of the pixel copy into the scanout buffer (counter ticks): swaps completed, last/maximum/sum, for the banner.
volatile uint64_t native_legacy_copy_n,native_legacy_copy_last,native_legacy_copy_max,native_legacy_copy_sum,native_legacy_copy_bytes_last,native_legacy_copy_bytes_sum;
void native_legacy_copy_timing_observed(uint64_t ticks,uint64_t bytes) {
    native_legacy_copy_bytes_last=bytes;native_legacy_copy_bytes_sum=native_legacy_copy_bytes_sum+bytes;
    native_legacy_copy_n=native_legacy_copy_n+1;native_legacy_copy_last=ticks;native_legacy_copy_sum=native_legacy_copy_sum+ticks;
    if(ticks>native_legacy_copy_max)native_legacy_copy_max=ticks;
}
__attribute__((noinline)) void native_legacy_transfer_observed(IOReturn status,const void *request,uint64_t bytes) {
    native_legacy_transfer_calls=native_legacy_transfer_calls+1;
    if(status==kIOReturnSuccess)native_legacy_swap_stage(2);
    native_legacy_transfer_status=status;native_legacy_transfer_request=(uintptr_t)request;native_legacy_transfer_bytes=bytes;
    if(native_legacy_transfer_calls<=8)kprintf("GTSSCANOUT52 copy n=%u status=%x bytes=%llu\n",native_legacy_transfer_calls,(unsigned)status,bytes);
    if(status!=kIOReturnSuccess)kprintf("GTSDISPLAY48 copy_error=%x prepare=%u\n",(unsigned)status,native_legacy_prepare_reason);
}
bool native_legacy_gpu_offer(void *display,IOMemoryDescriptor *memory,uint64_t stride,uint32_t width,uint32_t height,uint32_t format) {
    return gtsPresenter142 && native_gop_gpu_offer(gtsPresenter142,display,memory,stride,width,height,format);
}
void native_legacy_gpu_fallback_observed(int status) {
    native_legacy_gpu_last_status=(uint32_t)status;native_legacy_gpu_fallbacks=native_legacy_gpu_fallbacks+1;
}
__attribute__((noinline)) void native_legacy_retirement_observed(IOService *display) {
    const unsigned char *bytes=reinterpret_cast<const unsigned char *>(display);
    uint64_t current=0,pending=0;uint32_t completed=0,presented=0,frames=0;
    memcpy(&current,bytes+5472,8);memcpy(&pending,bytes+5480,8);
    memcpy(&completed,bytes+5820,4);memcpy(&presented,bytes+5824,4);memcpy(&frames,bytes+252,4);
    native_legacy_retired_current=current;native_legacy_retired_pending=pending;
    native_legacy_retired_generation=completed;native_legacy_presented_generation=presented;native_legacy_retired_frames=frames;
    native_legacy_retirement_calls=native_legacy_retirement_calls+1;
    if(native_legacy_retirement_calls<=8)kprintf("GTSSCANOUT52 completed n=%u generation=%u frames=%u\n",native_legacy_retirement_calls,completed,frames);
}
// The display object's properties as they are now (the registration copy above predates setDisplayRefreshProperties and the rest): for the
// UFS log. Returns the bytes written (NUL-terminated).
extern "C" unsigned native_legacy_properties_now(char *out,unsigned cap) {
    if(!out || !cap)return 0;
    out[0]=0;
    IOService *display=reinterpret_cast<IOService *>(native_legacy_object);
    if(!display)return 0;
    OSSerialize *xml=OSSerialize::withCapacity(8192);
    unsigned size=0;
    if(xml && display->serializeProperties(xml)) {
        size=xml->getLength();if(size>=cap)size=cap-1;
        memcpy(out,xml->text(),size);out[size]=0;
    }
    OSSafeReleaseNULL(xml);
    return size;
}
void native_legacy_registration_observed(IOService *display) {
    native_legacy_registration_calls=native_legacy_registration_calls+1;
    OSSerialize *xml=OSSerialize::withCapacity(2048);
    if(xml && display->serializeProperties(xml)) {
        unsigned size=xml->getLength();if(size>=sizeof(native_legacy_properties))size=sizeof(native_legacy_properties)-1;
        memcpy(native_legacy_properties,xml->text(),size);native_legacy_properties[size]=0;native_legacy_properties_length=size;
    }
    OSSafeReleaseNULL(xml);
}
void native_legacy_client_enter(task_t task,uint32_t type) {
    native_legacy_client_calls=native_legacy_client_calls+1;native_legacy_client_task=(uintptr_t)task;
    native_legacy_client_type=type;native_legacy_client_pid=task?proc_pid((proc_t)get_bsdtask_info(task)):0;
}
// The display object's state words the original wait selector tests (offsets 5832..5864, as dwords), for the log.
extern "C" unsigned native_legacy_state_words(char *out,unsigned cap) {
    out[0]=0;
    const unsigned char *object=reinterpret_cast<const unsigned char *>(native_legacy_object);
    if(!object)return 0;
    unsigned at=snprintf(out,cap,"d+5808:");
    for(unsigned o=5808;o<5872 && at+16<cap;o+=4){uint32_t v;memcpy(&v,object+o,4);at+=snprintf(out+at,cap-at," %x",v);}
    return at;
}
void native_legacy_client_observed(IOReturn status,IOUserClient *client) {
    native_legacy_client_status=status;native_legacy_client_object=(uintptr_t)client;
    if(client)strlcpy(native_legacy_client_class,client->getMetaClass()->getClassName(),sizeof(native_legacy_client_class));
    if(native_legacy_client_calls<=12)kprintf("GTSSCANOUT52 client pid=%d type=%u status=%x\n",native_legacy_client_pid,native_legacy_client_type,(unsigned)status);
    native_legacy_client_checkpoint();
}
__attribute__((noinline)) bool native_legacy_gop_mapping_observed(IOService *object,IOMemoryMap *mapping,uint32_t width,uint32_t height) {
    if((uintptr_t)object!=native_legacy_object)panic("NativeLegacyDisplay: wrong mapping owner");
    native_legacy_gop_map=(uintptr_t)mapping;native_legacy_gop_virtual=mapping->getVirtualAddress();
    native_legacy_gop_physical=mapping->getPhysicalAddress();native_legacy_gop_bytes=mapping->getLength();
    native_legacy_gop_width=width;native_legacy_gop_height=height;
    native_legacy_gop_mapping_checkpoint();
    unsigned enabled=0;PE_parse_boot_argn("offline-legacy-unit-scale",&enabled,sizeof(enabled));
    if(!enabled)return true;
    native_legacy_unit_scale_calls=native_legacy_unit_scale_calls+1;native_legacy_unit_scale_status=1;
    unsigned phase=0;PE_parse_boot_argn("offline-legacy-phase",&phase,sizeof(phase));
    PE_Video video={};
    // The value is the UI scale: logical points = actual scanout pixels / scale (1..3). It changes
    // only the published display-scale; the scanout copy still moves one actual pixel per pixel.
    if(enabled<1 || enabled>3 || phase!=4 || unitScaleChosen || PE_current_console(&video) ||
       video.v_width!=width || video.v_height!=height || video.v_rotate ||
       mapping->getPhysicalAddress()!=video.v_baseAddr)return false;
    // Explicit offline UI policy: `enabled` actual GOP scanout pixels per logical
    // point in each direction (1 = native pixels). This is not physical pixel density,
    // panel timing, an Apple device identity or a synthesized mode list.
    unitScaleChosen=IORegistryEntry::fromPath("/chosen",gIODTPlane);
    if(!unitScaleChosen || !publishOrMatchWord(unitScaleChosen,"display-scale",enabled,unitScaleAdded) ||
       !publishOrMatchWord(unitScaleChosen,"display-rotation",video.v_rotate,unitRotationAdded)) {
        finishUnitScalePolicy(false);return false;
    }
    OSData *scale=OSDynamicCast(OSData,unitScaleChosen->getProperty("display-scale"));
    OSData *rotation=OSDynamicCast(OSData,unitScaleChosen->getProperty("display-rotation"));
    uint32_t actualScale=0,actualRotation=0;
    if(!scale || !rotation || scale->getLength()!=4 || rotation->getLength()!=4) {
        finishUnitScalePolicy(false);return false;
    }
    memcpy(&actualScale,scale->getBytesNoCopy(),4);memcpy(&actualRotation,rotation->getBytesNoCopy(),4);
    native_legacy_chosen_scale=actualScale;native_legacy_chosen_rotation=actualRotation;
    native_legacy_unit_scale_status=actualScale==enabled && actualRotation==video.v_rotate?0:2;
    kprintf("GTSCHOSEN51 phase=mapped scale_word=%u rotation=%u status=%d\n",actualScale,actualRotation,native_legacy_unit_scale_status);
    if(native_legacy_unit_scale_status){finishUnitScalePolicy(false);return false;}
    return true;
}
__attribute__((noreturn,noinline)) void native_legacy_backend_guard(unsigned slot,void *object,void *caller) {
    native_legacy_guard_slot=slot;native_legacy_guard_object=(uintptr_t)object;native_legacy_guard_caller=(uintptr_t)caller;
    panic("NativeLegacyDisplay: leaf=%u caller=%llx stage=%u PM=%u swap=%u/%u copy=%08x bytes=%llu retire=%u handoff=%u/%u",
      slot,(uint64_t)(uintptr_t)caller,native_legacy_stage,native_legacy_pm_stage,
      native_legacy_swap_validation_result,native_legacy_swap_validation_reason,
      (unsigned)native_legacy_transfer_status,native_legacy_transfer_bytes,native_legacy_retirement_calls,
      native_legacy_prepare_reason,native_legacy_prepare_attempts);
}
void native_legacy_display_probe(void);
void native_legacy_display_probe(void) {
    // The registration path and optional original-userclient inspection both
    // reach this boot-thread entry. Run class constructors only once; a second
    // postModLoad would attempt to register the same metaclasses again.
    if(native_legacy_stage)return;
    native_legacy_stage=1;void *handle=OSMetaClass::preModLoad(g_kernel_kmod_info.name);
    if(!handle){native_legacy_display_checkpoint();return;}
    native_legacy_display_static_init();gts_gop_presenter_static_init142();gts_battery_init167();native_legacy_meta_status=OSMetaClass::postModLoad(handle);
    if(native_legacy_meta_status){native_legacy_display_checkpoint();return;}
    PE_Video video={};native_legacy_stage=2;
    if(PE_current_console(&video) || !video.v_baseAddr || !video.v_width || !video.v_height || video.v_depth!=32
        || video.v_rotate || video.v_width>16384 || video.v_height>16384 || video.v_rowBytes<video.v_width*4
        || video.v_rowBytes>UINT64_MAX/video.v_height){native_legacy_display_checkpoint();return;}
    IOService *display=native_legacy_display_allocate();native_legacy_object=(uintptr_t)display;
    if(!display){native_legacy_display_checkpoint();return;}
    native_legacy_object_size=display->getMetaClass()->getClassSize();
    native_legacy_parent_match=(display->metaCast("IOMobileFramebufferLegacy") && display->metaCast("IOMobileFramebuffer") && display->metaCast("IOService"));
    native_legacy_stage=3;native_legacy_init_result=display->init();
    unsigned phase=1;PE_parse_boot_argn("offline-legacy-phase",&phase,sizeof(phase));
    if(native_legacy_init_result && (phase==2 || phase==3 || phase==4)) {
        // IOSurface matches the real IOBSD resource, published by bsd_autoconf.
        // Retain this actual object until that normal lifecycle boundary.
        pendingLegacyDisplay=display;return;
    }
    native_legacy_stage=7;display->release();native_legacy_released=1;native_legacy_stage=8;
    native_legacy_display_checkpoint();
}

void native_legacy_pipeline53(unsigned stage) {
    static uint32_t reports;
    if(__sync_fetch_and_add(&reports,1)<40)kprintf("GTSSCANOUT53 pipeline=%u\n",stage);
}
extern "C" void gts_goodix_start54(void);
extern "C" void gts_gpu_start76(void);
static IOTimerEventSource *gts_state_timer52;
static unsigned gts_state_samples52;
static uint64_t perfPreviousUs65,perfPreviousCopies65;
static uint64_t ticksToUs65(uint64_t ticks,uint64_t frequency){return frequency?(ticks/frequency)*1000000+(ticks%frequency)*1000000/frequency:0;}
extern "C" void native_legacy_gop_cache65(unsigned requested,unsigned selected,void *object){
 IOMemoryMap *map=static_cast<IOMemoryMap *>(object);
 kprintf("GTSPERF65 mapping request=%u selected=%x map-options=%x physical=%llx bytes=%llu available=%u\n",requested,selected,map?map->getMapOptions():0,map?(uint64_t)map->getPhysicalAddress():0,map?(uint64_t)map->getLength():0,map!=nullptr);
}

// SM-X910 uses DSI0 on INTF1. Read the firmware-owned DPU without
// changing clocks, timing registers, or the panel. Offsets also appear
// in UniXNU-sheng DisplayTimingProbe.cpp (516a780473a2).
static IOMemoryMap *gtsTimingMap165;
struct GtsTimingSample165 {
    uint32_t enable, status, counterEnable, frame;
};
static GtsTimingSample165 gtsReadTiming165(const volatile uint32_t *intf) {
    return {intf[0x6c/4], intf[0x26c/4], intf[0xa8/4], intf[0xac/4]};
}
// SPDX-License-Identifier: GPL-2.0-or-later
// Firmware already drives ANA38407 at 120 Hz. Only remove the DPU's /2.
static __attribute__((noinline)) bool gtsPanel120Apply169(volatile uint32_t *intf,uint64_t teMillihz) {
    if(teMillihz<118000 || teMillihz>122000 || intf[0x284/4]!=1 ||
       (intf[0x288/4]&0x180000)!=0x180000 || intf[0x294/4]!=1848 ||
       intf[0x2b4/4]!=0x80000002)return false;
    intf[0x2b4/4]=0x80000001;
    OSSynchronizeIO();
    return intf[0x2b4/4]==0x80000001;
}
static __attribute__((noinline)) bool gtsPanel120Rate169(uint32_t before,uint32_t after,uint64_t elapsedUs) {
    return elapsedUs>=900000 && elapsedUs<=1500000 &&
        uint64_t(uint32_t(after-before))*1000000>=110*elapsedUs &&
        uint64_t(uint32_t(after-before))*1000000<=130*elapsedUs;
}
static void gtsPanel120169(uint64_t teMillihz) {
    uint32_t enabled=1;
    PE_parse_boot_argn("gts-panel120",&enabled,sizeof(enabled));
    if(!enabled)return;
    IODeviceMemory *memory=IODeviceMemory::withRange(0x0ae36000,0x1000);
    IOMemoryMap *mapping=memory?memory->map(kIOMapAnywhere|kIOMapInhibitCache):nullptr;
    OSSafeReleaseNULL(memory);
    if(!mapping || !mapping->getVirtualAddress()) { OSSafeReleaseNULL(mapping);return; }
    auto intf=reinterpret_cast<volatile uint32_t *>(mapping->getVirtualAddress());
    const uint32_t old=intf[0x2b4/4];
    const bool applied=gtsPanel120Apply169(intf,teMillihz);
    if(!applied) {
        kprintf("GTSPANEL169 applied=0 te-millihz=%llu autorefresh=%x\n",teMillihz,old);
        mapping->release();return;
    }
    IOSleep(100);
    const uint32_t before=intf[0xac/4];const uint64_t start=probeNowUs();
    IOSleep(1000);
    const uint32_t after=intf[0xac/4];const uint64_t elapsed=probeNowUs()-start;
    const bool active=gtsPanel120Rate169(before,after,elapsed) && intf[0x2b4/4]==0x80000001;
    bool rolledBack=false;
    if(!active && intf[0x2b4/4]==0x80000001) {
        intf[0x2b4/4]=old;OSSynchronizeIO();rolledBack=intf[0x2b4/4]==old;
    }
    kprintf("GTSPANEL169 applied=1 active=%u rollback=%u frames=%u elapsed-us=%llu intf-millihz=%llu autorefresh=%x\n",
        unsigned(active),unsigned(rolledBack),uint32_t(after-before),elapsed,
        elapsed?uint64_t(uint32_t(after-before))*1000000000/elapsed:0,intf[0x2b4/4]);
    mapping->release();
}

// The SM-X910 DTBO identifies GPIO86 as the ANA38407 TE pin.
// This sample never changes pinmux, IRQs, clocks or panel state.
static void gtsPanelTe168(void *,wait_result_t) {
    constexpr uint64_t TePin=0x0f100000+86*0x1000;
    IODeviceMemory *memory=IODeviceMemory::withRange(TePin,0x1000);
    IOMemoryMap *mapping=memory?memory->map(kIOMapAnywhere|kIOMapInhibitCache):nullptr;
    OSSafeReleaseNULL(memory);
    if(!mapping || !mapping->getVirtualAddress()) {
        OSSafeReleaseNULL(mapping);
        kprintf("GTSTE168 gpio=86 mapped=0\n");
        return;
    }
    auto pin=reinterpret_cast<const volatile uint32_t *>(mapping->getVirtualAddress());
    const unsigned ctl=pin[0];
    uint64_t lastEdge=0,min=UINT64_MAX,max=0,sum=0;
    unsigned pulses=0,stable=0,shortEdges=0;
    bool high=pin[1]&1;
    // Short, bounded polling bursts off the display work loop. The interval
    // limit rejects aliased, stalled, and duplicated samples.
    const uint64_t deadline=probeNowUs()+125000;
    while(probeNowUs()<deadline) {
        const bool next=pin[1]&1;
        if(high && !next) {
            const uint64_t now=probeNowUs();
            if(lastEdge) {
                const uint64_t gap=now-lastEdge;
                if(gap>=7000 && gap<=20000) {
                    if(gap<min)min=gap;
                    if(gap>max)max=gap;
                    sum+=gap;
                    ++stable;
                } else {
                    ++shortEdges;
                }
            }
            lastEdge=now;
            ++pulses;
        }
        high=next;
        IODelay(12);
    }
    // A single missed pulse can look like 60 Hz on a 120 Hz panel. Report
    // the observed edge train, including its spread, for comparison with DPU.
    const bool valid=ctl==pin[0] && stable>=4 && !shortEdges && max-min<=1000;
    mapping->release();
    kprintf("GTSTE168 gpio=86 ctl=%x edges=%u intervals=%u outliers=%u min-us=%llu max-us=%llu valid=%u edge-millihz=%llu\n",
        ctl,pulses,stable,shortEdges,stable?min:0,max,unsigned(valid),
        valid?uint64_t(stable)*1000000000/sum:0);
    if(valid)gtsPanel120169(uint64_t(stable)*1000000000/sum);
}

static void gtsLogTiming165() {
    if(!gtsTimingMap165) {
        IODeviceMemory *memory=IODeviceMemory::withRange(0x0ae36000,0x1000);
        if(memory) {
            gtsTimingMap165=memory->map(kIOMapAnywhere|kIOMapInhibitCache);
            memory->release();
        }
    }
    if(!gtsTimingMap165) {
        kprintf("GTSTIMING165 intf=1 mapped=0\n");
        return;
    }
    auto intf=reinterpret_cast<const volatile uint32_t *>(gtsTimingMap165->getVirtualAddress());
    const auto sample=gtsReadTiming165(intf);
    static bool captured=false;
    if(!captured) {
        captured=true;
        kprintf("GTSTE168 tear select=%x enabled=%x config=%x height=%x initial=%x autorefresh=%x trigger=%x\n",
            intf[0x280/4],intf[0x284/4],intf[0x288/4],intf[0x28c/4],
            intf[0x294/4],intf[0x2b4/4],intf[0x84/4]);
        thread_t thread=THREAD_NULL;
        const kern_return_t status=kernel_thread_start(gtsPanelTe168,nullptr,&thread);
        if(!status)thread_deallocate(thread);
        else kprintf("GTSTE168 thread-error=%x\n",status);
    }
    const uint64_t now=probeNowUs();
    static GtsTimingSample165 previous={};
    static uint64_t previousUs=0;
    const uint64_t span=previousUs?now-previousUs:0;
    const uint32_t frames=sample.frame-previous.frame;
    const bool valid=span && sample.counterEnable==previous.counterEnable &&
        sample.enable==previous.enable && (sample.status&1)==(previous.status&1) &&
        frames && uint64_t(frames)*1000000<=span*240;
    kprintf("GTSTIMING166 intf=1 enable=%x status=%x counters=%x frame=%u delta=%u us=%llu valid=%u intf-millihz=%llu\n",
        sample.enable,sample.status,sample.counterEnable,sample.frame,previousUs?frames:0,span,
        unsigned(valid),valid?uint64_t(frames)*1000000000/span:0);
    previous=sample;
    previousUs=now;
}

extern "C" volatile int32_t native_gts_backlight170[8];
static void gts_state_tick52(OSObject *owner,IOTimerEventSource *timer) {
    if(owner!=activeLegacyDisplay)return;
    kprintf("GTSFRAME52 sample=%u stage=%u clients=%u last-client=%d/%x swaps=%u accepted=%u rejected=%u copy-calls=%u copy-ok=%llu completed=%u frames=%u vsync=%llu guard=%u console=%u\n",
      gts_state_samples52+1,native_legacy_stage,native_legacy_client_calls,native_legacy_client_pid,(unsigned)native_legacy_client_status,
      native_legacy_swap_validation_calls,native_legacy_swap_accepted_count,native_legacy_swap_rejected_count,native_legacy_transfer_calls,
      native_legacy_copy_n,native_legacy_retirement_calls,native_legacy_frame_count,vsyncEvents[1],native_legacy_guard_slot,gts_scanout_console_state52);
    kprintf("GTSBL170 sample=%u stage=%d requests=%d target=%d current=%d errors=%d last=%d\n",
        gts_state_samples52+1,native_gts_backlight170[0],native_gts_backlight170[1],native_gts_backlight170[3],native_gts_backlight170[2],native_gts_backlight170[4],native_gts_backlight170[5]);
    static uint32_t previousRetired=0;
    static uint64_t previousTick=0;
    const uint64_t tick=probeNowUs(), span=previousTick?tick-previousTick:0;
    const uint32_t retired=native_legacy_retirement_calls;
    const uint32_t delta=retired-previousRetired;
    kprintf("GTSCADENCE165 completed=%u delta=%u us=%llu swaps-per-sec-x1000=%llu configured-hz=%u events=%llu refresh-published=%llu\n",
        retired,previousTick?delta:0,span,span?uint64_t(delta)*1000000000/span:0,
        vsyncHz,vsyncEvents[1],vsyncEvents[5]);
    previousRetired=retired;
    previousTick=tick;
    // The panel is active after successful system presentation.
    unsigned observe=1;
    PE_parse_boot_argn("gts-dpu-timing",&observe,sizeof(observe));
    if(observe && delta && activeGOPNub)gtsLogTiming165();
    char words64[256]={};native_legacy_state_words(words64,sizeof(words64));kprintf("GTSPOWER64 pm-stage=%u status=%x ordinal=%u calls=%u %s\n",native_legacy_pm_stage,native_legacy_pm_status,native_legacy_pm_ordinal,native_legacy_pm_calls,words64);
    uint64_t frequency65=0;__asm__ volatile("mrs %0,cntfrq_el0":"=r"(frequency65));
    uint64_t copies65=native_legacy_copy_n,now65=probeNowUs(),elapsed65=perfPreviousUs65?now65-perfPreviousUs65:0;
    uint64_t rate65=elapsed65?(copies65-perfPreviousCopies65)*1000000000/elapsed65:0;
    kprintf("GTSPERF65 sample=%u copies=%llu last-us=%llu mean-us=%llu max-us=%llu bytes-last=%llu interval-copies-per-sec-x1000=%llu interval-us=%llu\n",gts_state_samples52+1,copies65,ticksToUs65(native_legacy_copy_last,frequency65),ticksToUs65(copies65?native_legacy_copy_sum/copies65:0,frequency65),ticksToUs65(native_legacy_copy_max,frequency65),native_legacy_copy_bytes_last,rate65,elapsed65);
    uint64_t sum65=0,max65=0;unsigned count65=0,total65=swapEventCount,first65=total65>64?total65-64:0;
    for(unsigned i=first65;i<total65;++i){const SwapEvent &event65=swapEvents[i%64];if(event65.done>=event65.submitted && event65.done){uint64_t us65=event65.done-event65.submitted;sum65+=us65;if(us65>max65)max65=us65;++count65;}}
    kprintf("GTSPERF65 recent-valid-swaps=%u submit-to-transfer-mean-us=%llu max-us=%llu\n",count65,count65?sum65/count65:0,max65);
    perfPreviousCopies65=copies65;perfPreviousUs65=now65;
    if(++gts_state_samples52<120)timer->setTimeoutMS(30000);
}
static void gts_state_start52(IOService *display) {
    IOWorkLoop *loop=display->getWorkLoop();
    if(!loop || gts_state_timer52)return;
    IOTimerEventSource *timer=IOTimerEventSource::timerEventSource(display,gts_state_tick52);
    if(!timer)return;
    if(loop->addEventSource(timer)!=kIOReturnSuccess) {timer->release();return;}
    gts_state_timer52=timer;timer->setTimeoutMS(30000);
}

extern "C" void gts_dev_keystore_start60(void);
void native_legacy_display_late_probe(void);
void native_legacy_display_late_probe(void) {
    gts_dev_keystore_start60();
    {
        IORegistryEntry *chosen=IORegistryEntry::fromPath("/chosen",gIODTPlane);
        OSData *scale=chosen?OSDynamicCast(OSData,chosen->getProperty("display-scale")):nullptr;
        uint32_t word=0;if(scale && scale->getLength()==4)memcpy(&word,scale->getBytesNoCopy(),4);
        kprintf("GTSCHOSEN51 phase=before-family present=%d bytes=%u scale_word=%u\n",scale!=nullptr,scale?(unsigned)scale->getLength():0,word);
        OSSafeReleaseNULL(chosen);
    }
    kern_return_t family=OSKextLoadKextWithIdentifier("com.apple.iokit.IOMobileGraphicsFamily");
    kprintf("GTSDISPLAY48 family=%d\n",family);
    if(family)return;
    native_legacy_display_probe();
    IOService *display=pendingLegacyDisplay;if(!display)return;pendingLegacyDisplay=nullptr;
    native_legacy_surface_status=OSKextLoadKextWithIdentifier("com.apple.iokit.IOSurface");
    OSDictionary *matching=IOService::nameMatching("IOCoreSurfaceRoot");
    IOService *surface=matching?IOService::waitForMatchingService(matching,5000000000ULL):nullptr;
    native_legacy_surface_found=surface!=nullptr;OSSafeReleaseNULL(surface);OSSafeReleaseNULL(matching);
    PE_Video video={};
    if(!native_legacy_surface_status && native_legacy_surface_found && !PE_current_console(&video)
        && video.v_baseAddr && video.v_width && video.v_height && video.v_depth==32
        && !video.v_rotate && video.v_width<=16384 && video.v_height<=16384
        && video.v_rowBytes>=video.v_width*4 && video.v_rowBytes<=UINT64_MAX/video.v_height) {
        native_legacy_video_base=video.v_baseAddr;native_legacy_video_bytes=video.v_rowBytes*video.v_height;
        // A real firmware framebuffer resource, with addresses and extent
        // obtained from the actual GOP handoff. It has no invented compatible,
        // display list, panel timing, GPU/fence completion or vendor registers.
        native_legacy_stage=4;IOPlatformDevice *nub=new IOPlatformDevice;
        native_legacy_nub=(uintptr_t)nub;bool nubAttached=false,nubStarted=false,attached=false,started=false;
        IORegistryEntry *displayTreeParent=nullptr;bool dtAttached=false;
        IOService *parent=IOService::getResourceService();
        IODeviceMemory *memory=IODeviceMemory::withRange(video.v_baseAddr,video.v_rowBytes*video.v_height);
        OSArray *ranges=OSArray::withCapacity(1);
        if(nub && memory && ranges && parent && nub->init()) {
            ranges->setObject(memory);nub->setDeviceMemory(ranges);nub->setName("NativeGOPFramebuffer");
            nubAttached=nub->attach(parent);if(nubAttached)nubStarted=nub->start(parent);
            if(nubStarted) {
                unsigned phase=0;PE_parse_boot_argn("offline-legacy-phase",&phase,sizeof(phase));
                if(phase==4) {
                    // This is the actually implemented GOP display subsystem,
                    // attached to its real IOPlatformDevice memory resource.
                    // No Apple/vendor compatible or panel timing is supplied.
                    displayTreeParent=IORegistryEntry::fromPath("/arm-io",gIODTPlane);
                    const char type[]="display-subsystem";OSData *data=OSData::withBytes(type,sizeof(type));
                    if(displayTreeParent && data && nub->setProperty("device_type",data)) {
                        nub->setName("gop-display",gIODTPlane);dtAttached=nub->attachToParent(displayTreeParent,gIODTPlane);
                    }
                    OSSafeReleaseNULL(data);native_legacy_dt_attached=dtAttached;
                }
                {
                    SInt32 score=0;native_legacy_probe_match=(phase!=4 || dtAttached) && display->probe(nub,&score)==display;
                    if(native_legacy_probe_match)attached=display->attach(nub);
                    if(attached){native_legacy_stage=5;started=display->start(nub);native_legacy_start_result=started;}
                    if(started && phase==4) {
                        activeLegacyDisplay=display;activeGOPNub=nub;native_legacy_stage=10;
                        gtsRegisterShot159(reinterpret_cast<IOMemoryMap *>(native_legacy_gop_map),video);
                        gtsStartPresenter142(parent,nub);gts_state_start52(display);gts_battery_start167();gts_goodix_start54();gts_backlight_start170();gts_gpu_start76();gts_audio_start170();gts_wifi_start176();
                        OSSafeReleaseNULL(ranges);OSSafeReleaseNULL(memory);
                        finishUnitScalePolicy(true);
                        OSSafeReleaseNULL(displayTreeParent);
                        native_legacy_display_checkpoint();return;
                    }
                }
            }
        }
        native_legacy_stage=6;finishUnitScalePolicy(false);
        if(started)display->stop(nub);if(attached)display->detach(nub);
        if(dtAttached)nub->detachFromParent(displayTreeParent,gIODTPlane);
        if(nubStarted)nub->stop(parent);if(nubAttached)nub->detach(parent);
        OSSafeReleaseNULL(ranges);OSSafeReleaseNULL(memory);OSSafeReleaseNULL(nub);
        OSSafeReleaseNULL(displayTreeParent);
    }
    native_legacy_stage=7;display->release();native_legacy_released=1;native_legacy_stage=8;
    native_legacy_display_checkpoint();
}
}
