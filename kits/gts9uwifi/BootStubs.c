#include "GtsRootPolicies.h"
/* Board stubs for the boot-diagnostic symbols the USB console and ShengUfs
 * import.
 *
 * The sheng kit ships BootLog.c / BootProcessProbe.c / BootReset.c, which our
 * device repository does not carry: the two consumers only need the symbols to
 * resolve, and BootProgress.c takes their address (a weak import cannot be
 * addressed, which is why the link failed). These are plain definitions, not
 * weak ones, and they live in their own force-loaded archive so the real files
 * can replace them later without touching any consumer.
 */
typedef unsigned int u32;

volatile unsigned boot_process_passes;
volatile unsigned boot_process_seen;
volatile unsigned boot_process_attempts;
volatile unsigned boot_process_busy;

void boot_process_capture(void);
void boot_process_snapshot(void);
void boot_log_tick(unsigned now);
int boot_reset_bootloader(char *text, unsigned cap);

void boot_process_capture(void)
{
}

void boot_process_snapshot(void)
{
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
