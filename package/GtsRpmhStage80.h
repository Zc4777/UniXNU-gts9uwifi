// SPDX-License-Identifier: BSD-2-Clause-Patent
#ifndef GTS_RPMH_STAGE80_H
#define GTS_RPMH_STAGE80_H
#include <stdint.h>
#include <stddef.h>
struct GtsRpmhStageIo80 {void *cookie;int (*read)(void *,uint32_t,uint32_t *);int (*write)(void *,uint32_t,uint32_t);int (*barrier)(void *);};
struct GtsRpmhRequest80 {uint32_t address,corner;};
struct GtsRpmhStageResult80 {unsigned phase,writes,mutated,restored,verified,ownership_lost;uint32_t before[6],readback[6];};
// Only two disabled command slots in active TCS2, exactly stock RPMh3 DRV2.
// No CONTROL/ENABLE/IRQ writes and no trigger exist in this routine.
static constexpr uint32_t gtsRpmhScratchOffsets80[]={0x1274,0x1278,0x127c,0x128c,0x1290,0x1294};
static bool gtsRpmhScratchAllowed80(uint32_t at){for(auto o:gtsRpmhScratchOffsets80)if(at==o)return true;return false;}
static int gtsRpmhIdle80(const GtsRpmhStageIo80 *io){
 const uint32_t offsets[]={0,12,0xd00,0xd04,0xd24,0xd28,0xd2c,0xd20,0xfc4,0xfc8,0xfcc,0xfc0,0x1264,0x1268,0x126c,0x1260};
 // IRQ bit0 belongs to boot firmware; scratch TCS2 IRQ must remain masked. No pending IRQ allowed.
 const uint32_t expected[]={0x30000,0x800c8104,1,0,0,1,0,0,0,1,0,0,0,1,0,0};
 for(unsigned i=0;i<16;++i){uint32_t v;if(io->read(io->cookie,offsets[i],&v) || v!=expected[i])return -1;}
 return io->barrier(io->cookie);
}
static unsigned gtsRpmhStage80(const GtsRpmhStageIo80 *io,const GtsRpmhRequest80 requests[2],GtsRpmhStageResult80 *out){
 if(!io || !requests || !out || !io->read || !io->write || !io->barrier)return 1;
 if(!requests[0].address || !requests[1].address || requests[0].address==requests[1].address || (requests[0].address|requests[1].address)&3)return 1;
 for(unsigned i=0;i<2;++i)if(((requests[i].address>>16)&7)!=3 || !requests[i].corner || requests[i].corner>15)return 1;
 *out={};out->phase=1;if(gtsRpmhIdle80(io))return 2;
 for(unsigned i=0;i<6;++i)if(io->read(io->cookie,gtsRpmhScratchOffsets80[i],&out->before[i]))return 3;
 const uint32_t values[]={0x10108,requests[0].address,requests[0].corner,0x10108,requests[1].address,requests[1].corner};
 unsigned status=0;out->phase=2;
 for(unsigned i=0;i<6;++i){
  if(gtsRpmhIdle80(io)){out->ownership_lost=1;return 2;}
  out->mutated=1;++out->writes;
  if(io->write(io->cookie,gtsRpmhScratchOffsets80[i],values[i])){status=4;break;}
 }
 if(!status && io->barrier(io->cookie))status=4;
 if(!status)for(unsigned i=0;i<6;++i){if(io->read(io->cookie,gtsRpmhScratchOffsets80[i],&out->readback[i])){status=3;break;}if(out->readback[i]!=values[i]){status=5;break;}}
 out->phase=3;
 // Even a failed write may reach hardware. Restore only while ownership and disabled state are still exact.
 if(gtsRpmhIdle80(io)){out->ownership_lost=1;return 2;}
 for(unsigned i=0;i<6;++i){
  if(gtsRpmhIdle80(io)){out->ownership_lost=1;return 2;}
  ++out->writes;if(io->write(io->cookie,gtsRpmhScratchOffsets80[i],out->before[i]))return 6;
 }
 if(io->barrier(io->cookie))return 6;
 for(unsigned i=0;i<6;++i){uint32_t v;if(io->read(io->cookie,gtsRpmhScratchOffsets80[i],&v) || v!=out->before[i])return 6;}
 if(gtsRpmhIdle80(io)){out->ownership_lost=1;return 2;}
 out->restored=1;
 if(status)return status;
 out->phase=4;out->verified=1;return 0;
}
#endif
