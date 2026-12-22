/* SPDX-License-Identifier: BSD-2-Clause */
/* Bare-metal register and exception-boundary test for QEMU's virt machine. */

.include "Arm64PacKeys.inc"

.equ page, 4096
.equ page_desc, 0x703             /* Normal write-back memory, inner shareable, AF=1. */
.equ el1_read_only, 0x80
.equ el0_read_only, 0xc0
.equ pxn, 1 << 53
.equ uxn, 1 << 54
.equ sctlr_m, 1
.equ sctlr_enia, 1 << 31
.equ sctlr_enib, 1 << 30
.equ sctlr_enda, 1 << 27
.equ sctlr_endb, 1 << 13

.section .text.start, "ax"
.global _start
_start:
    msr daifset, #0xf
    mrs x0, CurrentEL
    cmp x0, #4
    b.ne failure_el
    arm64_pac_require_features failure_features, x0, x1
    msr spsel, #1
    adr x0, stack_end
    mov sp, x0
    adr x0, vectors
    msr vbar_el1, x0

    adr x0, level1
    adr x1, level2
    orr x2, x1, #3
    str x2, [x0, #8]              /* Map the first 2 MiB of the 0x40000000 RAM region. */
    adr x2, level3
    orr x3, x2, #3
    str x3, [x1]

    adr x3, kernel_text
    adr x4, kernel_end
    adr x5, kernel_data
map_kernel:
    cmp x3, x5
    b.hs map_writable
    orr x6, x3, #el1_read_only
    orr x6, x6, #uxn
    b map_entry
map_writable:
    orr x6, x3, #pxn
    orr x6, x6, #uxn
map_entry:
    mov x7, #page_desc
    orr x6, x6, x7
    ubfx x7, x3, #12, #9
    str x6, [x2, x7, lsl #3]
    add x3, x3, #page
    cmp x3, x4
    b.lo map_kernel

    ldr x3, =user_probe
    mov x6, #(page_desc | el0_read_only)
    orr x6, x6, x3
    orr x6, x6, #pxn
    ubfx x7, x3, #12, #9
    str x6, [x2, x7, lsl #3]

    msr ttbr0_el1, x0
    mov x1, #0xff
    msr mair_el1, x1
    ldr x1, =0x200803520          /* 32-bit VA, WBWA, 4 KiB, TTBR1 walks disabled. */
    msr tcr_el1, x1
    dsb ishst
    isb

    adr x0, kernel_keys
    arm64_pac_install_keys x0, x1
    mrs x0, sctlr_el1
    ldr x1, =(sctlr_m | sctlr_enia | sctlr_enib | sctlr_enda | sctlr_endb)
    orr x0, x0, x1
    msr sctlr_el1, x0
    isb

    ldr x6, =user_probe
    mov x7, #42
    adr x8, kernel_signatures
    bl signed_values
    stp x1, x2, [x8]
    stp x3, x4, [x8, #16]
    str x5, [x8, #32]

return_to_user:
    ldr x0, =user_probe
    msr elr_el1, x0
    mov x0, #0x3c0                /* EL0t and masked exceptions for the fixture. */
    msr spsr_el1, x0
    adr x0, round
    ldr w1, [x0]
    adr x0, user_a_keys
    cbz w1, 1f
    cmp w1, #2
    b.eq 1f
    adr x0, user_b_keys
1:
    arm64_pac_install_keys x0, x1
    mov x0, xzr
    mov x1, xzr
    mov x8, xzr
    eret

.macro vector target
    b \target
    .balign 128
.endm

.section .text, "ax"
.balign 2048
vectors:
    .rept 8
        vector failure_exception
    .endr
    vector user_svc
    .rept 7
        vector failure_exception
    .endr

user_svc:
    adr x9, kernel_keys
    arm64_pac_install_keys x9, x10
    mrs x9, esr_el1
    lsr x9, x9, #26
    cmp x9, #0x15
    b.ne failure_exception
    cbnz x0, failure_auth
    adr x8, user_signatures
    stp x1, x2, [x8, #40]
    stp x3, x4, [x8, #56]
    str x5, [x8, #72]

    ldr x6, =user_probe
    mov x7, #42
    bl signed_values
    adr x8, kernel_signatures
    ldp x9, x10, [x8]
    cmp x9, x1
    b.ne failure_kernel
    cmp x10, x2
    b.ne failure_kernel
    ldp x9, x10, [x8, #16]
    cmp x9, x3
    b.ne failure_kernel
    cmp x10, x4
    b.ne failure_kernel
    ldr x9, [x8, #32]
    cmp x9, x5
    b.ne failure_kernel

    adr x11, round
    ldr w12, [x11]
    adr x8, user_signatures
    add x9, x8, #40
    mov x10, #5
    cbnz w12, check_domains
save_domain_a:
    ldr x13, [x9], #8
    str x13, [x8], #8
    subs x10, x10, #1
    b.ne save_domain_a
    b advance_round

check_domains:
    adr x14, kernel_signatures
1:
    ldr x13, [x9], #8
    ldr x15, [x14], #8
    cmp x13, x15
    b.eq failure_domain
    ldr x15, [x8], #8
    cmp w12, #2
    b.eq check_restored_a
    cmp x13, x15
    b.eq failure_domain
    b 2f
check_restored_a:
    cmp x13, x15
    b.ne failure_domain
2:
    subs x10, x10, #1
    b.ne 1b
    cmp w12, #2
    b.eq success
advance_round:
    add w12, w12, #1
    str w12, [x11]
    b return_to_user

signed_values:
    mov x1, x6
    mov x2, x6
    mov x3, x6
    mov x4, x6
    pacia x1, x7
    pacib x2, x7
    pacda x3, x7
    pacdb x4, x7
    pacga x5, x6, x7
    ret

failure_el:
    adr x1, error_el
    b failure
failure_features:
    adr x1, error_features
    b failure
failure_exception:
    adr x1, error_exception
    b failure
failure_auth:
    adr x1, error_auth
    b failure
failure_kernel:
    adr x1, error_kernel
    b failure
failure_domain:
    adr x1, error_domain
failure:
    mov x0, #4                    /* semihosting SYS_WRITE0 */
    hlt #0xf000
    adr x1, failed_exit
    b exit_test
success:
    adr x1, passed
    mov x0, #4
    hlt #0xf000
    adr x1, passed_exit
exit_test:
    mov x0, #0x20                 /* semihosting SYS_EXIT_EXTENDED */
    hlt #0xf000
    b .
.ltorg

.section .user_text, "ax"
.balign 4096
user_probe:
    adr x6, user_probe
    mov x7, #42
    mov x1, x6
    mov x2, x6
    mov x3, x6
    mov x4, x6
    pacia x1, x7
    pacib x2, x7
    pacda x3, x7
    pacdb x4, x7
    pacga x5, x6, x7
    mov x0, #1
    mov x8, x1
    autia x8, x7
    cmp x8, x6
    b.ne 1f
    mov x8, x2
    autib x8, x7
    cmp x8, x6
    b.ne 1f
    mov x8, x3
    autda x8, x7
    cmp x8, x6
    b.ne 1f
    mov x8, x4
    autdb x8, x7
    cmp x8, x6
    b.ne 1f
    mov x0, xzr
1:
    svc #0
    b .

.section .rodata
passed:          .asciz "PASS: EL1 and two EL0 contexts restored all five isolated PAC keys\n"
error_el:        .asciz "FAIL: expected EL1 at entry\n"
error_features:  .asciz "FAIL: CPU requires address and generic PAC\n"
error_exception: .asciz "FAIL: unexpected exception\n"
error_auth:      .asciz "FAIL: an EL0 pointer failed authentication in its own context\n"
error_kernel:    .asciz "FAIL: EL1 keys changed after returning from EL0\n"
error_domain:    .asciz "FAIL: an EL0 key was shared or changed during round-trip\n"
.balign 8
passed_exit:     .quad 0x20026, 0
failed_exit:     .quad 0x20026, 1

.section .data, "aw"
.balign 16
/* Deterministic fixtures for this executable only. */
kernel_keys: .quad 1, 2, 3, 4, 5, 6, 7, 8, 9, 10
user_a_keys: .quad 11, 12, 13, 14, 15, 16, 17, 18, 19, 20
user_b_keys: .quad 21, 22, 23, 24, 25, 26, 27, 28, 29, 30
round: .word 0
.balign 8
kernel_signatures: .zero 40
user_signatures: .zero 80

.section .bss, "aw", %nobits
.balign 4096
level1: .zero 4096
level2: .zero 4096
level3: .zero 4096
.balign 16
    .zero 4096
stack_end:
