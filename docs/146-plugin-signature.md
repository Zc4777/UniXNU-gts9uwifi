

Local gts9uwifi v146 corrects the actual145 AMFI refusal: MH_BUNDLE had an empty XML/DER entitlements blob. Remove the old signature and sign with no entitlements input. Strict verification requires slots5/7 absent and validates every code page;old-empty and damaged-page controls fail. File-backed sections are unchanged. Kernel145 and all other userspace are byte-identical;only addon plugin bytes and its owner trust hash change. AMFI remains enabled. Hardware loading/device creation/desktop rendering remain pending.
