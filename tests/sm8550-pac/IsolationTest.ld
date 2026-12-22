ENTRY(_start)

PHDRS {
    kernel_rx PT_LOAD FLAGS(5);
    kernel_rw PT_LOAD FLAGS(6);
    user_rx PT_LOAD FLAGS(5);
}

SECTIONS {
    . = 0x40080000;
    kernel_text = .;
    .text : { KEEP(*(.text.start)) *(.text .text.*) *(.rodata*) } :kernel_rx
    . = ALIGN(4096);
    kernel_data = .;
    .data : { *(.data*) } :kernel_rw
    .bss (NOLOAD) : { *(.bss*) } :kernel_rw
    . = ALIGN(4096);
    kernel_end = .;

    . = 0x40100000;
    .user_text : { KEEP(*(.user_text)) } :user_rx
    ASSERT(kernel_end < ADDR(.user_text), "kernel and user probes overlap")
    ASSERT(SIZEOF(.user_text) <= 4096, "the user probe must fit in one page")
}
