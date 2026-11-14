"""Batch physical cache operations across scattered GPU memory spans."""

def cpu(source):
    begin=source.index('IOReturn NativeAdrenoMaintainPhysicalPages(')
    end=source.index('/* A user BO',begin)
    return source[:begin]+'''// Maintain a descriptor's pages with one synchronization pair per 64 pages,
 // including across span boundaries. The physical aperture is unchanged.
IOReturn gtsMaintainPhysicalSpans156(const NativeAdrenoPhysicalSpan *spans,size_t count,
    size_t offset,size_t bytes,NativeAdrenoCacheOperation op)
{
    if(!spans || !count || !bytes || ((offset|bytes)&4095) || offset>SIZE_MAX-bytes ||
        op<NativeAdrenoClean || op>NativeAdrenoInvalidate)return kIOReturnBadArgument;
    const uint64_t limit=offset+bytes;
    uint64_t next=offset;
    size_t index=0;
    const uint64_t began=mach_absolute_time();
    while(next<limit) {
        disable_preemption();
        uint64_t ctr;__asm__ volatile("mrs %0, ctr_el0":"=r"(ctr));
        const size_t line=(size_t)4<<((ctr>>16)&15);
        IOReturn status=line<=4096?kIOReturnSuccess:kIOReturnUnsupported;
        __asm__ volatile("dsb sy":::"memory");
        for(unsigned run=0;run<64 && next<limit && !status;++run,next+=4096) {
            while(index<count && spans[index].offset<=next && next-spans[index].offset>=spans[index].bytes)
                ++index;
            if(index==count){status=kIOReturnBadArgument;break;}
            const auto &span=spans[index];
            if(!span.physical || ((span.offset|span.physical|span.bytes)&4095) ||
                span.offset>next || span.physical>UINT64_MAX-span.bytes) {
                status=kIOReturnBadArgument;break;
            }
            const uint64_t page=span.physical+(next-span.offset);
            if(page<gPhysBase || page-gPhysBase>=gPhysSize)continue;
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
IOReturn NativeAdrenoMaintainPhysicalPages(uint64_t physical,size_t bytes,NativeAdrenoCacheOperation op)
{
    const NativeAdrenoPhysicalSpan span{0,physical,bytes};
    return gtsMaintainPhysicalSpans156(&span,1,0,bytes,op);
}
'''+source[end:]

def memory(source):
    begin=source.index('IOReturn NativeAdrenoMemory::maintainImported(')
    end=source.index('\n}',begin)+2
    return source[:begin]+'''IOReturn gtsMaintainPhysicalSpans156(const NativeAdrenoPhysicalSpan *,size_t,size_t,size_t,NativeAdrenoCacheOperation);
IOReturn NativeAdrenoMemory::maintainImported(size_t offset,size_t bytes,NativeAdrenoCacheOperation op)
{
    return gtsMaintainPhysicalSpans156(spans_,span_count_,offset,bytes,op);
}'''+source[end:]
