// SPDX-License-Identifier: BSD-2-Clause-Patent
// Root queue takeover; shared with the host fault-injection harness.
static uint32_t gQueueIsAfterAck;
static bool hostWaitRegister (unsigned offset, uint32_t mask, uint32_t value)
{
  uint64_t deadline;
  clock_interval_to_deadline (100, kMillisecondScale, &deadline);
  do {
    if ((read32 (gHost.hc, offset) & mask) == value) return true;
    IODelay (10);
  } while (mach_absolute_time () < deadline);
  return false;
}

static bool hostStopQueue (const char **why)
{
  // Confirm the firmware has no active transfer/task before changing its
  // request list or the storage stream's SMMU routing.
  if (!(read32 (gHost.hc, 0x34) & 1) || (read32 (gHost.hc, 0x30) & 0x0f) != 0x0f) {
    recordTransport (kIOReturnNotReady, 15);
    *why = "controller not ready for takeover";
    return false;
  }
  if (read32 (gHost.hc, 0x58) || read32 (gHost.hc, 0x78)) {
    recordTransport (kIOReturnBusy, 15);
    *why = "firmware request outstanding";
    return false;
  }
  if (read32 (gHost.hc, 0x20) & kUfsFatalStatus) {
    recordTransport (kIOReturnIOError, 15);
    *why = "firmware controller error";
    return false;
  }
  hostWrite (0x24, 0);
  hostWrite (0x80, 0);
  if (!hostWaitRegister (0x80, 1, 0)) {
    *why = "task list stop";
    return false;
  }
  hostWrite (0x60, 0);
  if (!hostWaitRegister (0x60, 1, 0)) {
    recordTransport (kIOReturnTimeout, 15);
    *why = "request list stop";
    return false;
  }
  return true;
}

static bool hostStartQueue (const char **why)
{
  hostWrite (0x50, static_cast<uint32_t> (gHost.phys));
  hostWrite (0x54, static_cast<uint32_t> (gHost.phys >> 32));
  if (read32 (gHost.hc, 0x50) != uint32_t (gHost.phys) ||
      read32 (gHost.hc, 0x54) != uint32_t (gHost.phys >> 32)) {
    recordTransport (kIOReturnIOError, 15);
    *why = "request list address";
    return false;
  }
  const uint64_t taskPhys = gHost.phys + kTaskOffset;
  hostWrite (0x70, static_cast<uint32_t> (taskPhys));
  hostWrite (0x74, static_cast<uint32_t> (taskPhys >> 32));
  if (read32 (gHost.hc, 0x70) != uint32_t(taskPhys) ||
      read32 (gHost.hc, 0x74) != uint32_t(taskPhys >> 32)) {
    *why = "task list address";
    return false;
  }
  // Single-slot polling must not inherit firmware completion aggregation.
  hostWrite (0x4c, 0);
  if (read32 (gHost.hc, 0x4c) & 0x80000000U) {
    *why = "completion aggregation still enabled";
    return false;
  }
  kprintf ("UFSCOMP14 utrdI=1 aggregation=%08x ie=%08x\n",
           read32 (gHost.hc, 0x4c), read32 (gHost.hc, 0x24));
  gRootDiagnostic.isBefore = read32 (gHost.hc, 0x20);
  hostWrite (0x20, gRootDiagnostic.isBefore);
  gQueueIsAfterAck = read32 (gHost.hc, 0x20);
  hostWrite (0x80, 1);
  if (!hostWaitRegister (0x80, 1, 1)) {
    *why = "task list start";
    return false;
  }
  kprintf ("UFSQUE18 owned-task=%llx trs=%08x tdb=%08x\n",
           taskPhys, read32(gHost.hc, 0x80), read32(gHost.hc, 0x78));
  hostWrite (0x60, 1);
  if (!hostWaitRegister (0x60, 1, 1) || !hostWaitRegister (0x30, 3, 3)) {
    recordTransport (kIOReturnTimeout, 15);
    *why = "request list ready";
    return false;
  }
  return true;
}
