/* SPDX-License-Identifier: BSD-2-Clause */
/* Assembly-only probe. The object is never linked or executed. */

#include "Arm64PacKeys.inc"

.text
.p2align 2
.globl _sm8550_pac_compile_probe
_sm8550_pac_compile_probe:
    arm64_pac_require_features 1f, x2, x3
    arm64_pac_install_keys x0, x1
1:
    brk #0
