// Kalama QMP v6 RX_INTERFACE_MODE bit6: release inherited TX pull-down.
template<class Read,class Write>
static bool restoreUfsPhyLines(Read read,Write write,uint32_t *before,uint32_t *after)
{
 const unsigned offsets[2]={0x13e0,0x1be0};
 for(unsigned i=0;i<2;++i)before[i]=after[i]=read(offsets[i]);
 if(before[0]==0xffffffffU||before[1]==0xffffffffU)return false;
 for(unsigned i=0;i<2;++i){
   if(before[i]&0x40U)write(offsets[i],before[i]&~0x40U);
   after[i]=read(offsets[i]);
   if(after[i]&0x40U)return false;
 }
 return true;
}
