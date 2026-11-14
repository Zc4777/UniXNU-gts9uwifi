// SPDX-License-Identifier: GPL-2.0-only
// Cirrus CS35L45 patch: Copyright 2019-2022 Cirrus Logic, Inc.
// Wire runner below: UniXNU contributors, BSD-2-Clause-Patent.
#include "GtsCs35l45.h"
typedef struct {Cs35Step *p;unsigned n;} P;
static void w(P *p,uint32_t reg,uint32_t value){p->p[p->n++]=(Cs35Step){Cs35Write,reg,0,value};}
static void u(P *p,uint32_t reg,uint32_t mask,uint32_t value){p->p[p->n++]=(Cs35Step){Cs35Update,reg,mask,value&mask};}
static void r(P *p,uint32_t reg){p->p[p->n++]=(Cs35Step){Cs35Read,reg,0,0};}
static void d(P *p,uint32_t ms){p->p[p->n++]=(Cs35Step){Cs35DelayMs,0,0,ms};}
unsigned cs35_init_program(Cs35Step *out,unsigned slot){P p={out,0};
 w(&p,0x2014,0);u(&p,0x2018,1,0);
 w(&p,0x00000040,0x00000055);
 w(&p,0x00000040,0x000000AA);
 w(&p,0x00000044,0x00000055);
 w(&p,0x00000044,0x000000AA);
 w(&p,0x00006480,0x0830500A);
 w(&p,0x00007C60,0x1000850B);
 w(&p,0x0000382C,0x007000D0);
 w(&p,0x00006404,0x0001B636);
 w(&p,0x00002C08,0x00000009);
 w(&p,0x00006850,0x0A30FFC4);
 w(&p,0x00003820,0x00040100);
 w(&p,0x00003824,0x00000000);
 w(&p,0x00007CFC,0x62870004);
 w(&p,0x00007C60,0x1001850B);
 w(&p,0x00000040,0x00000000);
 w(&p,0x00000044,0x00000000);
 w(&p,0x00003808,0xF0000003);
 w(&p,0x0000380C,0x08710220);
 w(&p,0x00002034,0x00200000);

 u(&p,0x480c,3,3);u(&p,0x4808,0xff000755,16u<<24|2u<<8);
 u(&p,0x4840,0x3f,16);u(&p,0x2c0c,0x1f,3);
 u(&p,0x2c04,0x800,0x800);u(&p,0x2c04,0x7e0,0x1b<<5);
 u(&p,0x2c04,0x10,0);u(&p,0x2c04,7,0);u(&p,0x2c04,0x800,0);u(&p,0x2c04,0x10,0x10);
 u(&p,0x4820,0x3f3f,0x100);u(&p,0x4c00,0x7f,slot?9:8);
 u(&p,0x7800,0x300,0);u(&p,0x7000,0x7ff,0x7a0); // 10 dBV analog, -12 dB digital
 return p.n;
}
unsigned cs35_power_up_program(Cs35Step *out){P p={out,0};
 u(&p,CS35_BLOCK_ENABLES2,CS35_ASP_EN,CS35_ASP_EN);u(&p,0x4800,3u<<16,3u<<16);u(&p,0x2018,0x30,0x20);w(&p,0x2014,1);d(&p,5);r(&p,0xe018);return p.n;
}
unsigned cs35_power_down_program(Cs35Step *out){P p={out,0};
 u(&p,0x2018,1,0);d(&p,3);w(&p,0x2014,0);u(&p,0x4800,3u<<16,0);u(&p,CS35_BLOCK_ENABLES2,CS35_ASP_EN,0);return p.n;
}
unsigned cs35_status_program(Cs35Step *out){P p={out,0};r(&p,CS35_IRQ1_EINT_1);r(&p,CS35_IRQ1_EINT_3);r(&p,CS35_IRQ1_EINT_18);return p.n;}
void cs35_run_start(Cs35Run *r, const Cs35Step *steps, unsigned count)
{
    r->steps = steps; r->count = count; r->index = 0; r->phase = 0; r->read_count = 0; r->pending = 0;
    for (unsigned i = 0; i < 4; ++i) r->reads[i] = 0;
}

static void be32(uint8_t *b, uint32_t v) {b[0] = (uint8_t)(v >> 24); b[1] = (uint8_t)(v >> 16); b[2] = (uint8_t)(v >> 8); b[3] = (uint8_t)v;}

int cs35_run_next(Cs35Run *r, Cs35Action *a)
{
    a->length = a->read_length = a->delay_ms = 0;
    if (r->index >= r->count) return Cs35Finished;
    const Cs35Step *s = &r->steps[r->index];
    if (r->phase == 4) {   /* the write half of a read-modify-write */
        be32(a->bytes, s->reg); be32(a->bytes + 4, r->pending); a->length = 8;
        r->phase = 2;
        return Cs35Transfer;
    }
    switch (s->op) {
    case Cs35DelayMs:
        a->delay_ms = s->value;
        r->index++;
        return Cs35Wait;
    case Cs35Write:
        be32(a->bytes, s->reg); be32(a->bytes + 4, s->value); a->length = 8;
        r->phase = 2;
        return Cs35Transfer;
    case Cs35Update:
    case Cs35Read:
        be32(a->bytes, s->reg); a->length = 4; a->read_length = 4;
        r->phase = s->op == Cs35Update ? 1 : 3;
        return Cs35Transfer;
    default:
        r->index = r->count;
        return Cs35Finished;
    }
}

void cs35_run_result(Cs35Run *r, uint32_t value)
{
    if (r->index >= r->count) return;
    const Cs35Step *s = &r->steps[r->index];
    if (r->phase == 1) {
        /* The read half of a read-modify-write: the write half is the next transfer, unless the bits are already set. */
        r->pending = (value & ~s->mask) | s->value;
        if (r->pending == value) {r->phase = 0; r->index++;} else r->phase = 4;
        return;
    }
    if (r->phase == 3 && r->read_count < 4) r->reads[r->read_count++] = value;
    r->phase = 0;
    r->index++;
}
