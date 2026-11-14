// SPDX-License-Identifier: BSD-2-Clause-Patent
// SM8550 gcc-sm8550.c: symbol mux bits[1:0], PHY=0, BI_TCXO=2.
// Call only after PCS_READY. Do not retune/reset the inherited PHY.
template<class Read, class Write>
static bool restoreUfsSymbolClocks(Read read, Write write,
                                   uint32_t (&before)[3], uint32_t (&after)[3])
{
  const unsigned offsets[3]={0x54,0x64,0xe0}; // TX0, RX0, RX1, relative GCC+77000
  // Qualify every mux before making any change. Reject reserved parents.
  for(unsigned i=0;i<3;++i) {
    before[i]=after[i]=read(offsets[i]);
    if(before[i]==0xffffffffU || ((before[i]&3U)!=0 && (before[i]&3U)!=2)) return false;
  }
  for(unsigned i=0;i<3;++i) {
    if((before[i]&3U)==2) write(offsets[i],before[i]&~3U);
    after[i]=read(offsets[i]);
    if(after[i]!=(before[i]&~3U)) return false;
  }
  return true;
}
