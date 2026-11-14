// SPDX-License-Identifier: GPL-2.0-or-later
// Goodix Berlin register/event format: Linux v6.12 and the SM-X910 Samsung16 patch.
// No firmware download or fabricated events. Coordinates use the gts9uwifi DT transform.
#pragma once
#include <stddef.h>
#include <stdint.h>
struct GtsContact54 { unsigned id,x,y; bool down; };
static inline unsigned gts_le16(const uint8_t *p) {return p[0]|unsigned(p[1])<<8;}
static inline uint32_t gts_le32(const uint8_t *p) {return gts_le16(p)|uint32_t(gts_le16(p+2))<<16;}
static inline bool gts_checksum54(const uint8_t *p,size_t n) {
 if(n<2)return false;unsigned sum=0;for(size_t i=0;i<n-2;++i)sum+=p[i];return (sum&65535)==gts_le16(p+n-2);
}
struct GtsLayout54 {uint32_t address;unsigned point;};
static inline bool gts_layout54(const uint8_t *p,size_t n,const uint8_t *pid,GtsLayout54 &out) {
 if(n<34 || n>=1024 || gts_le16(p)!=n || !gts_checksum54(p,n))return false;
 size_t at=32; // length(2), version(16), features(10), fixed parameters(4).
 for(unsigned i=0;i<5;++i){if(at>=n-2)return false;unsigned count=p[at++];if(count>(n-2-at)/2)return false;at+=count*2;}
 // misc's touch_data_addr at +44, head_len +48, point_len +50.
 if(at+52>n-2)return false;uint32_t addr=gts_le32(p+at+44);unsigned head=gts_le16(p+at+48),point=gts_le16(p+at+50);
 if(point==8 && pid[0]=='6' && pid[1]=='9' && pid[2]=='3' && pid[3]=='6')point=16;
 if(!addr || addr>0xffffff55u || head!=8 || (point!=8 && point!=16))return false;
 out={addr,point};return true;
}
// Return -1 for invalid frame, 0 for a non-coordinate Samsung frame, 1 for a full contact snapshot.
static inline int gts_contacts54(const uint8_t *p,size_t size,unsigned point,GtsContact54 out[10],unsigned &count,unsigned *reason=nullptr) {
 if(reason)*reason=0;auto bad=[&](unsigned code){if(reason)*reason=code;return -1;};
 count=0;if(size<8)return bad(1);if(!gts_checksum54(p,8))return bad(2);if(!(p[0]&0x80))return bad(3);if(point!=8 && point!=16)return bad(4);
 unsigned n=p[2]&15;if(n>10 || size<8+n*point+(n?2:0))return bad(5);
 if(n && !gts_checksum54(p+8,n*point+2))return bad(6);
 bool coordinate=n==0 || point==8;unsigned seen=0;
 for(unsigned i=0;i<n;++i){const uint8_t *q=p+8+i*point;unsigned id,x,y;bool down=true;
  if(point==16){if((q[0]&3)!=0)continue;coordinate=true;id=(q[0]>>2)&15;down=(q[0]>>6)!=3;x=unsigned(q[1])*16+(q[3]>>4);y=unsigned(q[2])*16+(q[3]&15);}
  else {if((q[0]&15)==1 || (q[0]&15)==3)continue;id=q[0]>>4;x=gts_le16(q+2);y=gts_le16(q+4);}
  if(id>=10)return bad(7);if(seen&(1u<<id))return bad(8);if(down&&(x>=1848 || y>=2960))return bad(9);
  seen|=1u<<id;
  if(down)out[count++]={id,y,1847-x,true}; // invert original X before swap, as Linux touchscreen core.
 }
 return coordinate?1:0;
}
// Open-drain callback contract: release=true only disables output; low never drives high.
struct GtsBitBus54 {
 void *ctx;void (*line)(void *,unsigned,bool);bool (*get)(void *,unsigned);void (*delay)(void *,unsigned);uint64_t (*now)(void *);
 uint64_t deadline;int error;
 void wait(){delay(ctx,2);}
 bool high(){line(ctx,1,true);while(!get(ctx,1)){if(now(ctx)>=deadline){error=-2;return false;}delay(ctx,1);}return true;}
 bool start(){line(ctx,0,true);if(!high())return false;wait();if(!get(ctx,0)){error=-3;return false;}line(ctx,0,false);wait();line(ctx,1,false);return true;}
 void stop(){line(ctx,1,false);line(ctx,0,false);wait();if(high()){wait();line(ctx,0,true);wait();}else line(ctx,0,true);}
 bool put(unsigned v){for(unsigned mask=128;mask;mask>>=1){line(ctx,0,(v&mask)!=0);wait();if(!high())return false;wait();line(ctx,1,false);}line(ctx,0,true);wait();if(!high())return false;wait();bool ack=!get(ctx,0);line(ctx,1,false);if(!ack)error=-4;return ack;}
 bool take(uint8_t &v,bool last){v=0;line(ctx,0,true);for(unsigned i=0;i<8;++i){wait();if(!high())return false;wait();v=uint8_t((v<<1)|get(ctx,0));line(ctx,1,false);}line(ctx,0,last);wait();if(!high())return false;wait();line(ctx,1,false);line(ctx,0,true);return true;}
 bool transfer(unsigned slave,const uint8_t *prefix,size_t prefixBytes,uint8_t *p,size_t n,bool read,uint64_t timeout){
  error=0;if(slave>127 || !prefixBytes || !n || n>256){error=-5;return false;}
  deadline=now(ctx)+timeout;
  if(!start())return false;
  bool ok=put(slave<<1);
  for(size_t i=0;ok && i<prefixBytes;++i)ok=put(prefix[i]);
  if(ok && read)ok=start()&&put((slave<<1)|1);
  for(size_t i=0;ok && i<n;++i)ok=read?take(p[i],i+1==n):put(p[i]);
  stop();return ok && !error;
 }
 bool access(uint32_t addr,uint8_t *p,size_t n,bool read){
  uint8_t prefix[]={uint8_t(addr>>24),uint8_t(addr>>16),uint8_t(addr>>8),uint8_t(addr)};
  return transfer(0x5d,prefix,sizeof(prefix),p,n,read,200000);
 }
};


// Reject controller updates during GPIO reads. Checksums and a stable header are both mandatory.
// No status acknowledgement or HID submission is performed here.
template<class Read>
static int gts_snapshot57(Read read,const GtsLayout54 &layout,uint8_t (&ev)[170],GtsContact54 out[10],unsigned &count,unsigned &why,unsigned &retries) {
 count=0;why=0;retries=0;if(layout.point!=8 && layout.point!=16){why=4;return -1;}
 for(unsigned attempt=0;attempt<3;++attempt){retries=attempt;for(unsigned i=0;i<170;++i)ev[i]=0;
  if(!read(layout.address,ev,8+layout.point+2)){why=11;continue;}
  if(!ev[0]){why=0;return 0;}
  if(!gts_checksum54(ev,8)){why=2;continue;}
  if(!(ev[0]&0x80)){why=0;return 0;}
  unsigned n=ev[2]&15;if(n>10){why=5;continue;}
  if(n>1){unsigned offset=8+layout.point+2;if(!read(layout.address+offset,ev+offset,(n-1)*layout.point)){why=11;continue;}}
  int rc=gts_contacts54(ev,sizeof(ev),layout.point,out,count,&why);if(rc<0)continue;
  uint8_t after[8];if(!read(layout.address,after,8)){why=11;continue;}
  bool same=true;for(unsigned i=0;i<8;++i)if(after[i]!=ev[i])same=false;
  if(!same || !gts_checksum54(after,8)){why=10;continue;}
  why=0;return rc;
 }
 count=0;return -1;
}
