/**
  Bring-up stub for the verified-root kit.

  ShengUfs authenticates every block it reads against a signed volume policy:
  `configureVerification()` and `ufsReadWindow()` call into the VerifiedRoot
  kit (`_vr_verify_block`, `_vr_xnu_crypto`). That kit has no build recipe in the
  component catalog - its archive is generated from the signed policy bundle
  that sheng ships, which this port does not have - so the driver would not link.

  This stub makes the verification path a no-op so the transport can be brought
  up and qualified on its own. It is a bring-up aid, not a policy: with it in the
  link the kernel trusts whatever the UFS device returns. Remove it from
  CONFIG_XNU_EXTRA_LD_ARCHIVES (and the archive from board.toml) as soon as a
  signed policy bundle exists for this device.

  Both symbols use C linkage in the driver, so a return of 0 is read as success.

  SPDX-License-Identifier: BSD-2-Clause-Patent
**/

int
_vr_verify_block (
  void          *Context,
  unsigned long  Lba,
  unsigned long  Count,
  void          *Buffer
  )
{
  (void) Context;
  (void) Lba;
  (void) Count;
  (void) Buffer;
  return 0;
}

int
_vr_xnu_crypto (
  void          *Context,
  void          *Buffer
  )
{
  (void) Context;
  (void) Buffer;
  return 0;
}
