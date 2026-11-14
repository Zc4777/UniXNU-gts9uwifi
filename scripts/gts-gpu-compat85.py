"""Board overlay: match owned CPU aliases before either GPU stream can see a buffer."""
def context85(text):
 needle='    for(unsigned i=0;!status && i<GpuBufferCount;++i)\n        status=buffers_[i].allocate(kBytes[i],report->output_bits,true,kBytes[i]);'
 assert text.count(needle)==1
 text=text.replace(needle,'''    for(unsigned i=0;!status && i<GpuBufferCount;++i) {
        status=buffers_[i].allocate(kBytes[i],report->output_bits,true,kBytes[i]);
        if(!status)status=buffers_[i].makeWriteCombined();
        if(!status && !NativeAdrenoPagesUncached(buffers_[i].spans(),buffers_[i].spanCount()))status=kIOReturnUnsupported;
    }''')
 return text
