// SPDX-License-Identifier: BSD-2-Clause-Patent
// UIC command handshake; shared with the register fault-injection test.
struct UicCommandTrace {
  uint32_t opcode, before, afterAck, completion, result, value, outcome;
};
static UicCommandTrace gUicCommandTrace[16];
static unsigned gUicCommandCount;
static uint32_t gUicLastValue;

static bool hostUic (uint8_t opcode, uint32_t arg1, uint32_t arg2, uint32_t arg3, uint32_t *result)
{
  const uint32_t kUicComplete = 0x400U;
  const uint32_t kUicReady = 0x8U;
  UicCommandTrace sample = {};
  sample.opcode = opcode;
  sample.result = *result = 0xffffffffU;
  gUicLastValue = 0;
  auto finish = [&](uint32_t outcome, bool completed) {
    sample.outcome = outcome;
    if (gUicCommandCount < sizeof (gUicCommandTrace) / sizeof (gUicCommandTrace[0])) {
      gUicCommandTrace[gUicCommandCount++] = sample;
    }
    return completed;
  };
  if (gHost.poisoned) return finish (1, false);
  if (!hostWaitRegister (0x30, kUicReady, kUicReady)) return finish (2, false);
  sample.before = read32 (gHost.hc, 0x20);
  // UIC_ERROR is a separate error indication, never command completion. Clear
  // only stale completion here; preserve error status for the fault snapshot.
  hostWrite (0x20, kUicComplete);
  sample.afterAck = read32 (gHost.hc, 0x20);
  if (sample.afterAck & kUicComplete) return finish (3, false);
  hostWrite (0x94, arg1);
  hostWrite (0x98, arg2);
  hostWrite (0x9c, arg3);
  hostWrite (0x90, opcode);
  uint64_t deadline;
  clock_interval_to_deadline (500, kMillisecondScale, &deadline);
  do {
    sample.completion = read32 (gHost.hc, 0x20);
    if (sample.completion & kUicComplete) {
      // Capture both reply arguments before acknowledging this completion.
      sample.result = *result = read32 (gHost.hc, 0x98) & 0xffU;
      sample.value = gUicLastValue = read32 (gHost.hc, 0x9c);
      hostWrite (0x20, kUicComplete);
      return finish (4, true);
    }
    IODelay (10);
  } while (mach_absolute_time () < deadline);
  // An issued command may still complete later. Do not submit a new command
  // over it or adopt a late completion as the next command's result.
  gHost.poisoned = true;
  return finish (5, false);
}
