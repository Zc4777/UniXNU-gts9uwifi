// SPDX-License-Identifier: BSD-2-Clause-Patent
#ifndef GTS_RAIL_ADDRESS80_H
#define GTS_RAIL_ADDRESS80_H
#include <stdint.h>
#include <stddef.h>
// Caller first validates the full database with ShengGmuCommandDbInputs. This bounded lookup
// only exports the addresses the original parser already validated and otherwise discarded.
static uint16_t gtsLe16_80(const uint8_t *p){return p[0]|uint16_t(p[1])<<8;}
static uint32_t gtsLe32_80(const uint8_t *p){return gtsLe16_80(p)|uint32_t(gtsLe16_80(p+2))<<16;}
static unsigned gtsRailAddresses80(const uint8_t *data,size_t bytes,uint32_t *mx,uint32_t *cx){
 if(!data || bytes!=0x20000 || !mx || !cx || mx==cx || gtsLe32_80(data)!=1 || gtsLe32_80(data+4)!=0x0c0330db)return 1;
 uint32_t result[2]={};const uint8_t names[2][8]={{'m','x','.','l','v','l',0,0},{'c','x','.','l','v','l',0,0}};
 for(unsigned row=0;row<8;++row){auto r=data+8+16*row;unsigned slave=gtsLe16_80(r);if(!slave)break;
  size_t begin=144+gtsLe16_80(r+2),count=gtsLe16_80(r+6);if(begin>bytes || count>(bytes-begin)/24)return 1;
  for(size_t i=0;i<count;++i){auto entry=data+begin+i*24;
   for(unsigned n=0;n<2;++n){bool match=true;for(unsigned c=0;c<8;++c)if(entry[c]!=names[n][c])match=false;
    if(match){uint32_t a=gtsLe32_80(entry+16);if(result[n] || slave!=3 || !a || (a&3) || ((a>>16)&7)!=3)return 1;result[n]=a;}
   }
  }
 }
 if(!result[0] || !result[1] || result[0]==result[1])return 1;*mx=result[0];*cx=result[1];return 0;
}
#endif
