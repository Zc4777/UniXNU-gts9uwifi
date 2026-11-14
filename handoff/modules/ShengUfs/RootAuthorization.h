// SPDX-License-Identifier: BSD-2-Clause-Patent
#pragma once
// Query only media matched to the mounted device's BSD major/minor. A second
// match is ambiguous. Authorization comes solely from the signed UFS ancestor.
template<class Ops>
static bool ufsAuthorizeMountedMedia(Ops &ops, unsigned &matches, unsigned &depth)
{
  matches = depth = 0;
  bool authorized = false;
  while (auto media = ops.next()) {
    if (++matches != 1) return false;
    const char *uuid = ops.uuid(media);
    if (!uuid) continue;
    for (auto provider = media; provider && depth < 64; provider = ops.parent(provider)) {
      ++depth;
      const int result = ops.authenticate(provider, uuid);
      if (result >= 0) { authorized = result == 1; break; }
    }
  }
  return ops.valid() && matches == 1 && authorized;
}
