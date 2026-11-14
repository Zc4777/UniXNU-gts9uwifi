// SPDX-License-Identifier: BSD-2-Clause-Patent
#pragma once
#include <stdint.h>
// Consumer report 2: bit 0 reserved, Power bit 1, Volume Up bit 2, Volume Down bit 3.
static const uint8_t gts_key_descriptor64[]={
 0x05,0x0c,0x09,0x01,0xa1,0x01,0x85,0x02,0x15,0x00,0x25,0x01,
 0x75,0x01,0x95,0x01,0x81,0x03,
 0x09,0x30,0x09,0xe9,0x09,0xea,0x95,0x03,0x81,0x02,
 0x75,0x04,0x95,0x01,0x81,0x03,0xc0};
struct GtsKeyCore64 {
 uint8_t candidate=0,sent=0;unsigned stable=0;
 bool sample(bool valid,uint8_t pon,uint8_t &mask,bool volumeUp=false) {
  if(!valid){stable=0;return false;}
  mask=((pon&0x80)?2:0)|((pon&0x40)?8:0)|(volumeUp?4:0);
  if(!stable || candidate!=mask){candidate=mask;stable=1;return false;}
  if(stable<2)++stable;
  return candidate!=sent;
 }
 void commit(uint8_t mask){sent=mask;}
};
