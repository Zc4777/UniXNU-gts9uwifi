// SPDX-License-Identifier: BSD-2-Clause-Patent
// Linux v6.12 ufs-qcom.c requires SYS1CLK_1US on controller hardware v4+.
// The qualified SM8550 AXI RCG 0x107 selects GPLL0_MAIN /4 (150 MHz).
struct QcomUtpTimerTrace {
  uint32_t version = 0, before = 0, after = 0, cycles = 0;
};
static QcomUtpTimerTrace gQcomUtpTimer;

template <class Read, class Write>
static const char *configureQcomUtpTimer (uint32_t rcg, Read read, Write write,
                                         QcomUtpTimerTrace &trace)
{
  trace.version = read (0xe4);
  trace.before = trace.after = read (0xc0);
  if ((trace.version >> 28) < 4) return nullptr;
  if (read (0x58) || read (0x78)) return "UTP timer: request outstanding";
  if ((rcg & 0x71fU) != 0x107U) return "UTP timer: unqualified core clock";
  trace.cycles = 150;
  if (trace.before != trace.cycles) write (0xc0, trace.cycles);
  trace.after = read (0xc0);
  return trace.after == trace.cycles ? nullptr : "UTP timer readback";
}
