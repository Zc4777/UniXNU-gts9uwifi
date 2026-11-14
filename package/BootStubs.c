#include "GtsRootPolicies.h"
/* Board stubs for the boot-diagnostic symbols the USB console and ShengUfs
 * import.
 *
 * The sheng kit ships BootLog.c / BootProcessProbe.c / BootUiTrace.c /
 * BootReset.c, which our device repository does not carry. BootProgress.c (and
 * the USB console) take the *address* of these, and a Mach-O weak import cannot
 * be addressed, so the kernel link fails unless something defines them. Plain
 * definitions here; they live in their own force-loaded archive so the real
 * files can replace them later without touching any consumer.
 *
 * Types and names are copied from package/BootProgress.c's extern block.
 */

/* Verified-root material ShengUfs reads: no policies in this image, and a zero
 * key (the transport never gets far enough to verify anything). */

/* Remaining overlay counters for features not yet linked. Cache-maintenance
 * counters are now supplied by the official NativeAdrenoCpu implementation. */
volatile unsigned long long native_adreno_audit_ticks;
volatile unsigned int native_adreno_audit_attr;

void boot_process_capture(void);
void boot_process_snapshot(void);
void boot_log_tick(unsigned now);
void boot_ui_trace_snapshot(unsigned now);
unsigned boot_ui_trace_role_rows(unsigned role, char rows[][120], unsigned max, unsigned now);
int boot_reset_bootloader(char *text, unsigned cap);
void boot_progress_persist(const char *line, unsigned colour);
void boot_progress_poll(void);

void boot_progress_poll(void)
{
}

/* This is the board's only window into a refused USB console: the module calls
 * it with "QCOM USB REFUSED error=N ..." because the console it would have
 * reported on is the one that failed. The panel overlay is not built here, so
 * the line goes to the kernel console instead and shows up on the video
 * console this port already carries. */
extern int printf(const char *fmt, ...);

/* USB cold-start stage and last failed step, read by the UFS panic page. */
volatile unsigned gts_usb_stage;
volatile unsigned gts_usb_init_stage;
volatile unsigned gts_usb_error;

static char boot_progress_saved[192];
static unsigned int boot_progress_saved_valid;

void boot_progress_persist(const char *line, unsigned colour)
{
	unsigned int i = 0;
	(void)colour;
	if (line) {
		printf("[BOARD] %s\n", line);
		while (line[i] && i + 1 < sizeof(boot_progress_saved)) {
			boot_progress_saved[i] = line[i];
			i++;
		}
		boot_progress_saved[i] = 0;
		boot_progress_saved_valid = 1;
	}
}

/* The line above is printed long before bsd_init clears the screen; print the
 * saved copy again at the top of the post-boot log so it can actually be read. */
void boot_progress_replay(void)
{
	if (boot_progress_saved_valid) {
		printf("[BOARD] * %s\n", boot_progress_saved);
	} else {
		printf("[BOARD] * (no saved USB line)\n");
	}
}



void boot_log_tick(unsigned now)
{
	(void)now;
}



int boot_reset_bootloader(char *text, unsigned cap)
{
	(void)text;
	(void)cap;
	return -1;
}

/* ------------------------------------------------------------------------- *
 * SM8550 USB cold start.
 *
 * QcomXnuUsbDebug assumes the firmware left DWC3 powered, clocked, in device
 * mode. Samsung's ABL does not do that for a self-built UEFI (its Usb* DXE
 * needs SCM, see docs/19), so power the controller here, before the module's
 * inherited-state check. The register sequence is ported from sheng's
 * QcomDwc3.cpp (SM8550): GDSC -> five branch clocks + core/PHY resets ->
 * eUSB2 PHY table -> QSCRATCH UTMI/VBUS -> GCTL device role.
 * ------------------------------------------------------------------------- */

#define GTS_GCC_BASE   0x00100000UL
#define GTS_DWC3_BASE  0x0a600000UL
#define GTS_PHY_BASE   0x088e3000UL
#define GTS_TCSR_BASE  0x01fd5000UL

extern void *ml_io_map(unsigned long phys, unsigned long size);
extern void IODelay(unsigned int microseconds);
extern int printf(const char *fmt, ...);

static inline unsigned int gts_rd32(volatile unsigned int *base, unsigned int off)
{
	return base[off / 4];
}

static inline void gts_wr32(volatile unsigned int *base, unsigned int off, unsigned int value)
{
	base[off / 4] = value;
	__asm__ volatile("dsb sy" ::: "memory");
}

static int gts_poll_bits(volatile unsigned int *base, unsigned int off,
    unsigned int mask, unsigned int want, unsigned int tries)
{
	while (tries--) {
		if ((gts_rd32(base, off) & mask) == want) {
			return 1;
		}
		IODelay(1000);
	}
	return 0;
}

static int gts_gdsc(volatile unsigned int *gcc, unsigned int off, unsigned int *last)
{
	unsigned int value = gts_rd32(gcc, off);
	/* SW_COLLAPSE off (bit0), RETAIN_FF_ENABLE on (bit11). */
	gts_wr32(gcc, off, (value & ~1u) | (1u << 11));
	*last = gts_rd32(gcc, off);
	return gts_poll_bits(gcc, off, 0x80000000u, 0x80000000u, 200);
}

static int gts_branch(volatile unsigned int *gcc, unsigned int off)
{
	unsigned int value = gts_rd32(gcc, off);
	gts_wr32(gcc, off, value | 1u);
	return gts_poll_bits(gcc, off, 0x80000000u, 0u, 100);
}

static int gts_rcg(volatile unsigned int *gcc, unsigned int cmd, unsigned int cfg)
{
	volatile unsigned int *base = gcc + cmd / 4;
	if ((base[1] & 0x71fu) == cfg) {
		return 1;
	}
	base[1] = (base[1] & ~0x71fu) | cfg;
	__asm__ volatile("dsb sy" ::: "memory");
	base[0] = base[0] | 1u;
	__asm__ volatile("dsb sy" ::: "memory");
	return gts_poll_bits(gcc, cmd, 1u, 0u, 100);
}

/* phy-snps-eusb2.c init order, 19.2 MHz reference (sheng QcomEusb2Phy.h). */
static const struct {
	unsigned short offset;
	unsigned char mask;
	unsigned char value;
} gts_eusb2_init[] = {
	{ 0x94, 0x02, 0x02 }, { 0x50, 0x02, 0x02 }, { 0x54, 0x09, 0x09 },
	{ 0x130, 0x04, 0x04 }, { 0x98, 0x40, 0x00 }, { 0xb8, 0x01, 0x01 },
	{ 0x54, 0x70, 0x40 }, { 0x5c, 0xff, 0xc8 }, { 0x60, 0x0f, 0x00 },
	{ 0x60, 0xf0, 0x00 }, { 0x58, 0xfe, 0x00 }, { 0x68, 0xfc, 0x20 },
	{ 0x68, 0x03, 0x01 }, { 0x6c, 0x1f, 0x10 }, { 0x70, 0x07, 0x00 },
	{ 0x6c, 0xc0, 0x40 }, { 0x64, 0x10, 0x10 }, { 0x7c, 0x07, 0x00 },
	{ 0x7c, 0x60, 0x40 }, { 0x7c, 0x18, 0x08 }, { 0x78, 0x38, 0x18 },
	{ 0x78, 0xc0, 0x00 }, { 0x64, 0x0c, 0x0c }, { 0x3c, 0x01, 0x01 },
	{ 0x54, 0x02, 0x02 }, { 0x54, 0x04, 0x00 }, { 0x50, 0x02, 0x00 },
	{ 0x64, 0x08, 0x00 }, { 0x94, 0x02, 0x00 },
};

void gts_usb_cold_start(void)
{
	volatile unsigned int *gcc, *usb, *phy, *tcsr, *scratch;
	unsigned int value, last = 0, i;

	gcc = (volatile unsigned int *)ml_io_map(GTS_GCC_BASE, 0x40000);
	usb = (volatile unsigned int *)ml_io_map(GTS_DWC3_BASE, 0x100000);
	phy = (volatile unsigned int *)ml_io_map(GTS_PHY_BASE, 0x1000);
	tcsr = (volatile unsigned int *)ml_io_map(GTS_TCSR_BASE, 0x1000);
	if (!gcc || !usb || !phy || !tcsr) {
		printf("[USB] cold start: map failed\n");
		return;
	}
	scratch = usb + 0xf8800 / 4;

	printf("[USB] cold start: gdsc\n");
	if (!gts_gdsc(gcc, 0x50018, &last)) {
		printf("[USB] gdsc 0x50018 failed (%08x)\n", last);
	}
	last = 0;
	if (!gts_gdsc(gcc, 0x39004, &last)) {
		printf("[USB] gdsc 0x39004 failed (%08x)\n", last);
	}

	printf("[USB] cold start: resets/clocks\n");
	gts_wr32(gcc, 0x39000, gts_rd32(gcc, 0x39000) | 1u);
	IODelay(20);
	gts_wr32(gcc, 0x39000, gts_rd32(gcc, 0x39000) & ~1u);
	gts_rcg(gcc, 0x3902c, (1u << 8) | 5u);
	gts_rcg(gcc, 0x39044, 0);
	for (i = 0; i < 5; i++) {
		static const unsigned int branches[5] = { 0x39088, 0x39018, 0x3908c, 0x39024, 0x39028 };
		if (!gts_branch(gcc, branches[i])) {
			printf("[USB] branch %05x still off\n", branches[i]);
		}
	}
	gts_wr32(tcsr, 0x118, gts_rd32(tcsr, 0x118) | 1u);
	gts_wr32(tcsr, 0x108, gts_rd32(tcsr, 0x108) | 1u);
	gts_wr32(gcc, 0x12000, gts_rd32(gcc, 0x12000) | 1u);
	IODelay(150);
	gts_wr32(gcc, 0x12000, gts_rd32(gcc, 0x12000) & ~1u);

	printf("[USB] cold start: eUSB2 phy\n");
	for (i = 0; i < sizeof(gts_eusb2_init) / sizeof(gts_eusb2_init[0]); i++) {
		value = gts_rd32(phy, gts_eusb2_init[i].offset);
		value = (value & ~(unsigned int)gts_eusb2_init[i].mask) | gts_eusb2_init[i].value;
		gts_wr32(phy, gts_eusb2_init[i].offset, value);
	}
	IODelay(2000);

	printf("[USB] cold start: utmi/vbus\n");
	value = scratch[0x8 / 4];
	scratch[0x8 / 4] = value | (1u << 8);
	IODelay(1000);
	scratch[0x8 / 4] = scratch[0x8 / 4] | 1u | (1u << 3);
	IODelay(1000);
	scratch[0x8 / 4] = scratch[0x8 / 4] & ~(1u << 8);
	scratch[0x30 / 4] = scratch[0x30 / 4] | (1u << 24);
	scratch[0x10 / 4] = scratch[0x10 / 4] | (1u << 20) | (1u << 28);
	IODelay(1000);

	/* GCTL.PRTCAPDIR = 2 (device), which is what the qualifier expects. */
	value = gts_rd32(usb, 0xc110);
	gts_wr32(usb, 0xc110, (value & ~(3u << 12)) | (2u << 12));
	IODelay(1000);

	printf("[USB] cold start done: gdscr=%08x cfg=%08x bcr=%08x gctl=%08x id=%08x\n",
	    gts_rd32(gcc, 0x39004), gts_rd32(gcc, 0x39008), gts_rd32(gcc, 0x39000),
	    gts_rd32(usb, 0xc110), gts_rd32(usb, 0xc120));
}

/* armcpu_spi_mask is supplied by the complete upstream ArmCpu driver. */
