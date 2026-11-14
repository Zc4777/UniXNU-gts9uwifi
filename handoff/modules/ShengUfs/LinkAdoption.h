// SPDX-License-Identifier: BSD-2-Clause-Patent
// Firmware readiness is only a candidate for adoption; DME replies qualify it.
static bool firmwareLinkCandidate (uint32_t hce, uint32_t hcs)
{
  return (hce & 1U) && (hcs & 0xfU) == 0xfU;
}
static bool firmwareRequestsIdle (uint32_t transfer, uint32_t task)
{
  return transfer == 0 && task == 0;
}
static bool validLinkReplies (bool txOk, uint32_t tx, bool rxOk, uint32_t rx,
                              bool powerOk, uint32_t power, bool gearOk, uint32_t gear)
{
  const uint32_t txPower = (power >> 4) & 0xfU, rxPower = power & 0xfU;
  return txOk && rxOk && powerOk && gearOk && tx > 0 && tx <= 2 && rx > 0 && rx <= 2 &&
         gear > 0 && gear <= 5 &&
         (txPower == 1 || txPower == 2 || txPower == 4 || txPower == 5) &&
         (rxPower == 1 || rxPower == 2 || rxPower == 4 || rxPower == 5);
}
