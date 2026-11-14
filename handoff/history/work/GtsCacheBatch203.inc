/* Samsung overlay: batch cache barriers across a descriptor's fragmented runs.
 * The page test, cache-line operations and issuing-core closing barrier match
 * NativeAdrenoMaintainPhysicalPages. Each preemption-disabled run is <=64 pages.
 */
IOReturn gtsMaintainPhysicalSpans203(const NativeAdrenoPhysicalSpan *spans,size_t count,
    size_t offset,size_t bytes,NativeAdrenoCacheOperation op)
{
    if(!spans || !count || !bytes || ((offset|bytes)&4095) || offset>SIZE_MAX-bytes ||
        op<NativeAdrenoClean || op>NativeAdrenoInvalidate)return kIOReturnBadArgument;
    const uint64_t began=mach_absolute_time();
    const size_t limit=offset+bytes;
    size_t next=offset,index=0;
    while(next<limit) {
        disable_preemption();
        uint64_t ctr;__asm__ volatile("mrs %0, ctr_el0":"=r"(ctr));
        const size_t line=size_t(4)<<((ctr>>16)&15);
        IOReturn status=line<=4096?kIOReturnSuccess:kIOReturnUnsupported;
        __asm__ volatile("dsb sy":::"memory");
        for(unsigned run=0;run<64 && next<limit && !status;++run,next+=4096) {
            while(index<count && spans[index].offset<=next && next-spans[index].offset>=spans[index].bytes)++index;
            if(index==count){status=kIOReturnBadArgument;break;}
            const auto &span=spans[index];
            if(!span.physical || !span.bytes || ((span.offset|span.physical|span.bytes)&4095) ||
               span.offset>next || span.physical>UINT64_MAX-span.bytes) {
                status=kIOReturnBadArgument;break;
            }
            const uint64_t page=span.physical+(next-span.offset);
            // Same adopted-RAM test as upstream: no cacheable alias is used
            // for the firmware framebuffer or other non-kernel device memory.
            if(!kernelPage(page))continue;
            const vm_offset_t alias=phystokv(page);
            if(!alias){status=kIOReturnUnsupported;break;}
            for(uintptr_t address=alias,end=alias+4096;address<end;address+=line) {
                if(op==NativeAdrenoClean)__asm__ volatile("dc cvac, %0"::"r"(address):"memory");
                else if(op==NativeAdrenoCleanInvalidate)__asm__ volatile("dc civac, %0"::"r"(address):"memory");
                else __asm__ volatile("dc ivac, %0"::"r"(address):"memory");
            }
        }
        __asm__ volatile("dsb sy":::"memory");
        enable_preemption();
        if(status)return status;
    }
    noteMaintenance(began,bytes);
    return kIOReturnSuccess;
}
