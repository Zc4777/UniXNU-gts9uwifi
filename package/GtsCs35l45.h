// SPDX-License-Identifier: GPL-2.0-only
// CS35L45 register programs; runner API from UniXNU (BSD-2-Clause-Patent).
#ifndef GTS_CS35L45_H
#define GTS_CS35L45_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif

#define CS35_DEVID 0x0000000u
#define CS35_REVID 0x0000004u
#define CS35_GLOBAL_ENABLES 0x0002014u
#define CS35_BLOCK_ENABLES 0x0002018u
#define CS35_BLOCK_ENABLES2 0x000201Cu
#define CS35_GPIO_PAD_CONTROL 0x000242Cu
#define CS35_REFCLK_INPUT 0x0002C04u
#define CS35_GLOBAL_SAMPLE_RATE 0x0002C0Cu
#define CS35_FS_MON_0 0x0002D10u
#define CS35_BST_IPK_CTL 0x0003808u
#define CS35_BST_RSVD_1 0x0003850u
#define CS35_ASP_ENABLES1 0x0004800u
#define CS35_ASP_CONTROL2 0x0004808u
#define CS35_ASP_CONTROL3 0x000480Cu
#define CS35_ASP_FRAME_CONTROL5 0x0004820u
#define CS35_ASP_DATA_CONTROL5 0x0004840u
#define CS35_DACPCM1_INPUT 0x0004C00u
#define CS35_AMP_CTRL 0x0007000u
#define CS35_VPBR_CONFIG 0x0006404u
#define CS35_AMP_GAIN 0x0007800u
#define CS35_TST_DAC_MSM_CONFIG 0x0007404u
#define CS35_ALIVE_DCIN_WD 0x0007424u
#define CS35_IRQ1_EINT_1 0x000e010u
#define CS35_IRQ1_EINT_3 0x000e018u
#define CS35_IRQ1_EINT_18 0x000e054u
#define CS35_ASP_EN (1u << 27)
#define CS35_IRQ1_MASK_1 0x0010110u
#define CS35_IRQ1_MASK_2 0x0010114u
#define CS35_IRQ1_MASK_3 0x0010118u
#define CS35_TEST_KEY 0x0000040u

#define CS35_EINT3_PLL_LOCK 0x00000002u
#define CS35_EINT3_PLL_UNLOCK 0x00000010u
#define CS35_EINT1_ERRORS 0xa0020180u /* AMP short, battery UVLO, temperature, boost short/UVP */
#define CS35_EINT3_ERRORS (1u << 25)  /* amplifier calibration */
#define CS35_EINT18_ERRORS 0x00018000u /* low-voltage UVLO/global error */

#define CS35_AMPS 4
#define CS35_GAIN_DB 18u                 /* the board's playback gain */

enum {Cs35Write = 1, Cs35Update = 2, Cs35Read = 3, Cs35DelayMs = 4};
typedef struct {uint8_t op; uint32_t reg, mask, value;} Cs35Step;

/* Programs: identify and configure one amplifier for the given ASP RX1 slot; power the amplifier up or down; read its interrupt status
 * (EINT1, EINT3 and EINT18); diagnostic reads do not acknowledge or release faults. Each returns the step count and writes at most CS35_MAX_STEPS steps. */
#define CS35_MAX_STEPS 80
unsigned cs35_init_program(Cs35Step *out, unsigned slot);
unsigned cs35_power_up_program(Cs35Step *out);
unsigned cs35_power_down_program(Cs35Step *out);
unsigned cs35_status_program(Cs35Step *out);
/* Addresses30/31 receive the left channel,32/33 the right channel. */
static inline unsigned cs35_slot(unsigned amp) {return amp < 2 ? 0u : 1u;}

/* The runner. */
typedef struct {
    const Cs35Step *steps;
    unsigned count, index;
    uint8_t phase;                   /* 0 next step, 1 read of a read-modify-write in flight, 2 write in flight, 3 read in flight,
                                        4 the write of a read-modify-write is next */
    uint32_t pending;                /* that write's value */
    uint32_t reads[4];               /* values of Cs35Read steps, in order */
    unsigned read_count;
} Cs35Run;
enum {Cs35Transfer = 1, Cs35Wait = 2, Cs35Finished = 3};
typedef struct {
    uint8_t bytes[8];
    uint32_t length;                 /* bytes to write */
    uint32_t read_length;            /* 0 or 4: then a read follows the write */
    uint32_t delay_ms;               /* Cs35Wait */
} Cs35Action;
void cs35_run_start(Cs35Run *r, const Cs35Step *steps, unsigned count);
/* What to do next: Cs35Transfer (perform a, then call cs35_run_result), Cs35Wait (wait a.delay_ms, then call cs35_run_next again) or
 * Cs35Finished. */
int cs35_run_next(Cs35Run *r, Cs35Action *a);
/* The transfer finished; value: the 32-bit value read (when one was read). */
void cs35_run_result(Cs35Run *r, uint32_t value);
/* A value read on the wire (first byte in bits 7:0) as the register value. */
static inline uint32_t cs35_wire_value(uint32_t rx) {return (rx >> 24) | ((rx >> 8) & 0xff00u) | ((rx << 8) & 0xff0000u) | (rx << 24);}

#ifdef __cplusplus
}
#endif
#endif
