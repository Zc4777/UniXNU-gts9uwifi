// SPDX-License-Identifier: BSD-2-Clause-Patent
// Linux v6.12 ufs-qcom_select_unipro_mode: CFG1 QUNIPRO_SEL and v5 CFG0 G4 select.
struct QcomUniproModeTrace {
  uint32_t version = 0, cfg0Before = 0, cfg0After = 0, cfg1Before = 0, cfg1After = 0;
};
static QcomUniproModeTrace gQcomUniproMode;
template <class Read, class Write>
static const char *configureQcomUniproMode (Read read, Write write, QcomUniproModeTrace &trace, bool adoptFirmware = false)
{
  trace.version = read (0xe4);
  trace.cfg0Before = trace.cfg0After = read (0xd8);
  trace.cfg1Before = trace.cfg1After = read (0xdc);
  if ((trace.version >> 28) != 5) return "QUniPro: unqualified hardware version";
  if (read (0x58) || read (0x78)) return "QUniPro: request outstanding";
  // Mode selection belongs to cold initialization. A live firmware link must
  // keep its mode; the caller still validates DME replies before DMA/NOP.
  if (adoptFirmware) {
    if (!(read (0x34) & 1U) || (read (0x30) & 0xfU) != 0xfU)
      return "QUniPro: inherited controller not ready";
    return nullptr;
  }
  const uint32_t cfg1 = trace.cfg1Before | 1U;
  const uint32_t cfg0 = trace.cfg0Before & ~0x20U;
  if (cfg1 != trace.cfg1Before) write (0xdc, cfg1);
  trace.cfg1After = read (0xdc);
  if (trace.cfg1After != cfg1) return "QUniPro CFG1 readback";
  if (cfg0 != trace.cfg0Before) write (0xd8, cfg0);
  trace.cfg0After = read (0xd8);
  return trace.cfg0After == cfg0 ? nullptr : "QUniPro CFG0 readback";
}
