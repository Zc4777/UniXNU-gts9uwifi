// SM8550 TCSR UFS/PAD reference gates, offsets within aligned +0x15000 page.
template<class Read,class Write>
static bool enableUfsRefClocks(Read read,Write write,uint32_t *before,uint32_t *after)
{
 const unsigned offsets[2]={0x110,0x104};
 for(unsigned i=0;i<2;++i){before[i]=after[i]=read(offsets[i]);}
 if(before[0]==0xffffffffU||before[1]==0xffffffffU)return false;
 for(unsigned i=0;i<2;++i){
   if(!(before[i]&1))write(offsets[i],before[i]|1U);
   after[i]=read(offsets[i]);
   if(!(after[i]&1))return false;
 }
 return true;
}
