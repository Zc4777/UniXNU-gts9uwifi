/* SPDX-License-Identifier: BSD-2-Clause */

/* Refuse CPUs without both address and generic pointer authentication. */
.macro arm64_pac_require_features failed, isar, scratch
    mrs \isar, id_aa64isar1_el1
    tst \isar, #0xff0              /* APA or API */
    b.ne .Laddress_pac\@
    mrs \scratch, id_aa64isar2_el1
    tst \scratch, #0xf000          /* APA3 */
    b.eq \failed
.Laddress_pac\@:
    tst \isar, #0xff000000         /* GPA or GPI */
    b.ne .Lgeneric_pac\@
    mrs \scratch, id_aa64isar2_el1
    tst \scratch, #0xf00           /* GPA3 */
    b.eq \failed
.Lgeneric_pac\@:
.endm

/*
 * Install the five architectural keys from a privileged, 16-byte aligned
 * array of (low, high) 64-bit words ordered IA, IB, DA, DB, GA.
 *
 * Use this only at an exception boundary or during early CPU initialization.
 * Callers must mask exceptions, keep the mapping resident, and avoid any
 * PAC-dependent instruction until the complete register set is installed.
 * Before returning to EL0 they must restore both operands from the user
 * context. The scratch register is cleared here before any subsequent code.
 */
.macro arm64_pac_install_keys base, scratch
    .ifc \base,\scratch
        .error "PAC key address and scratch registers must differ"
    .endif
    ldr \scratch, [\base, #0]
    msr apiakeylo_el1, \scratch
    ldr \scratch, [\base, #8]
    msr apiakeyhi_el1, \scratch
    ldr \scratch, [\base, #16]
    msr apibkeylo_el1, \scratch
    ldr \scratch, [\base, #24]
    msr apibkeyhi_el1, \scratch
    ldr \scratch, [\base, #32]
    msr apdakeylo_el1, \scratch
    ldr \scratch, [\base, #40]
    msr apdakeyhi_el1, \scratch
    ldr \scratch, [\base, #48]
    msr apdbkeylo_el1, \scratch
    ldr \scratch, [\base, #56]
    msr apdbkeyhi_el1, \scratch
    ldr \scratch, [\base, #64]
    msr apgakeylo_el1, \scratch
    ldr \scratch, [\base, #72]
    msr apgakeyhi_el1, \scratch
    mov \scratch, xzr
    isb
.endm
