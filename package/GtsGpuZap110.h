// SPDX-License-Identifier: BSD-2-Clause-Patent
#pragma once
#include <stdint.h>
#include <stddef.h>
#include "NativeAdrenoSha256.h"
#include "GtsGpuZapAsset110.h"
struct GtsZapPlan110 {uint32_t header_bytes,hash_offset,hash_bytes,load_offset,load_bytes,load_memory,load_base,region_used;};
struct GtsZapResult110 {uint32_t phase,code;int64_t a0;uint64_t a1,metadata_pa;uint32_t metadata_bytes,region_bytes;};
struct GtsZapStorage110 {uint8_t firmware[12088],metadata[4096];};
struct GtsZapIo110 {
 void *cookie;
 int (*healthy)(void *);
 int (*metadata)(void *,const uint8_t *,size_t,uint64_t *);
 int (*region)(void *,const uint8_t *,const GtsZapPlan110 *);
 void (*scm)(void *,uint32_t,uint32_t,uint64_t,uint64_t,uint64_t,int64_t *,uint64_t *);
 void (*progress)(void *,const GtsZapResult110 *);
};
static inline uint32_t gtsZapU32_110(const uint8_t *p){return uint32_t(p[0])|uint32_t(p[1])<<8|uint32_t(p[2])<<16|uint32_t(p[3])<<24;}
static inline unsigned gtsZapDecode110(uint8_t *out,size_t size){
 if(!out || size!=12088 || sizeof(gtsZapEncoded110)!=24177)return 1;
 for(size_t i=0;i<size;++i){unsigned v=0;for(unsigned j=0;j<2;++j){char c=gtsZapEncoded110[i*2+j];int n=c>='0'&&c<='9'?c-'0':c>='a'&&c<='f'?c-'a'+10:-1;if(n<0)return 2;v=(v<<4)|unsigned(n);}out[i]=uint8_t(v);}
 uint8_t hash[32];NativeAdrenoSha256::hash(out,size,hash);for(unsigned i=0;i<32;++i)if(hash[i]!=gtsZapDigest110[i])return 3;return 0;
}
// Strict parser for this Samsung image; every segment is validated before any allocation, SCM or reserved-memory write.
static inline unsigned gtsZapPlan110(const uint8_t *fw,size_t size,GtsZapPlan110 *p){
 if(!fw || !p || size!=12088 || gtsZapU32_110(fw)!=0x464c457f || fw[4]!=1 || fw[5]!=1 || fw[6]!=1)return 1;
 uint32_t at=gtsZapU32_110(fw+28);if(at!=52 || fw[40]!=52 || fw[41] || fw[42]!=32 || fw[43] || fw[44]!=3 || fw[45])return 2;
 auto ph=[&](unsigned i,unsigned field){return gtsZapU32_110(fw+at+i*32+field*4);};
 if(ph(0,0)!=0 || ph(0,1)!=0 || ph(0,4)!=148 || ph(0,6)!=0x07000000)return 3;
 if(ph(1,0)!=1 || ph(1,1)!=0x1000 || ph(1,3)!=0x1000 || ph(1,4)!=0x430 || ph(1,5)!=0x430 || ph(1,6)!=0x08000007)return 4;
 if(ph(2,0)!=0 || ph(2,1)!=0x2000 || ph(2,4)!=0xf38 || ph(2,5)!=0xf38 || ph(2,6)!=0x02000000)return 5;
 *p={148,0x2000,0xf38,0x1000,0x430,0x430,0x1000,0x1000};return 0;
}
static inline unsigned gtsZapRun110(const GtsZapIo110 *io,GtsZapStorage110 *s,GtsZapResult110 *r){
 if(!r)return 1;*r={};r->code=1;
 if(!io || !s || !io->healthy || !io->metadata || !io->region || !io->scm || !io->progress || io->healthy(io->cookie))return r->code;
 r->phase=1;unsigned decoded=gtsZapDecode110(s->firmware,sizeof(s->firmware));if(decoded){r->code=10+decoded;return r->code;}
 GtsZapPlan110 p={};r->phase=2;if(gtsZapPlan110(s->firmware,sizeof(s->firmware),&p)){r->code=2;return r->code;}
 for(unsigned i=0;i<4096;++i)s->metadata[i]=0;
 for(unsigned i=0;i<p.header_bytes;++i)s->metadata[i]=s->firmware[i];
 for(unsigned i=0;i<p.hash_bytes;++i)s->metadata[p.header_bytes+i]=s->firmware[p.hash_offset+i];
 r->phase=3;r->metadata_bytes=p.header_bytes+p.hash_bytes;r->region_bytes=p.region_used;
 if(io->healthy(io->cookie) || io->metadata(io->cookie,s->metadata,4096,&r->metadata_pa) || !r->metadata_pa || (r->metadata_pa&4095) || r->metadata_pa>=(UINT64_C(1)<<40)){r->code=3;return r->code;}
 const uint32_t commands[]={1,2,5};
 for(unsigned i=0;i<3;++i){
  r->phase=4+i*2;
  if(io->healthy(io->cookie)){r->code=4+i*2;return r->code;}
  io->progress(io->cookie,r);
  io->scm(io->cookie,0x42000200u|commands[i],i==0?0x82:i==1?3:1,13,i==0?r->metadata_pa:i==1?UINT64_C(0x9b09a000):0,i==1?p.region_used:0,&r->a0,&r->a1);
  if(r->a0 || r->a1){r->code=4+i*2;return r->code;}
  r->phase=5+i*2;
  if(io->healthy(io->cookie)){r->code=5+i*2;return r->code;}
  if(i==1 && io->region(io->cookie,s->firmware,&p)){r->code=7;return r->code;}
 }
 r->phase=10;r->code=0;return 0;
}
