// SPDX-License-Identifier: BSD-2-Clause-Patent
// Bounded root-dictionary bplist merger. Existing objects/references are preserved.
#pragma once
#include <stdint.h>
#include <stddef.h>
#include <string.h>
struct GtsPref66 {const char *key;unsigned value;}; // 0=false, 1=true, 11=integer 11
static uint64_t gp_read66(const uint8_t *p,unsigned n){uint64_t v=0;for(unsigned i=0;i<n;++i)v=(v<<8)|p[i];return v;}
static void gp_write66(uint8_t *p,uint64_t v,unsigned n){for(unsigned i=0;i<n;++i){p[n-1-i]=(uint8_t)v;v>>=8;}}
static int gp_width66(unsigned n){return n==1||n==2||n==4||n==8;}
static int gp_length66(const uint8_t *p,size_t end,size_t at,uint64_t *n,size_t *data){
 if(at>=end)return 0;*n=p[at]&15;*data=at+1;if(*n!=15)return 1;
 if(*data>=end || (p[*data]>>4)!=1 || (p[*data]&15)>3)return 0;
 unsigned w=1u<<(p[*data]&15);++*data;if(w>end-*data)return 0;*n=gp_read66(p+*data,w);*data+=w;return 1;
}
static int gp_key66(const uint8_t *p,size_t end,size_t at,const char *key){
 uint64_t n=0;size_t data=0,len=strlen(key);if(at>=end || !gp_length66(p,end,at,&n,&data)||n!=len)return 0;
 unsigned kind=p[at]>>4;if(kind==5)return n<=end-data && !memcmp(p+data,key,len);
 if(kind!=6 || n>(end-data)/2)return 0;
 for(size_t i=0;i<len;++i)if(p[data+2*i] || p[data+2*i+1]!=(uint8_t)key[i])return 0;return 1;
}
static int gp_value66(const uint8_t *p,size_t end,size_t at,unsigned value){
 if(at>=end)return 0;if(value<2)return p[at]==(value?9:8);
 if((p[at]>>4)!=1 || (p[at]&15)>3)return 0;unsigned n=1u<<(p[at]&15);
 return n<=end-at-1 && gp_read66(p+at+1,n)==value;
}
static size_t gp_header66(uint8_t *out,unsigned kind,uint64_t n){
 if(n<15){out[0]=(uint8_t)((kind<<4)|n);return 1;}
 unsigned width=n<=255?1:2;out[0]=(uint8_t)((kind<<4)|15);out[1]=(uint8_t)(0x10|(width==2));gp_write66(out+2,n,width);return 2+width;
}
static size_t gts_merge_plist66(const uint8_t *p,size_t length,uint8_t *out,size_t cap,const struct GtsPref66 *set,unsigned changes){
 if(!p||!out||p==out||length<40||length>65536||cap<length+8192||changes==0||changes>16||memcmp(p,"bplist00",8))return 0;
 const uint8_t *tr=p+length-32;unsigned ow=tr[6],rw=tr[7];uint64_t objects=gp_read66(tr+8,8),top=gp_read66(tr+16,8),table=gp_read66(tr+24,8);
 if(!gp_width66(ow)||!gp_width66(rw)||!objects||objects>4096||top>=objects||table<8||table>length-32||objects>(length-32-table)/ow)return 0;
 for(uint64_t i=0;i<objects;++i){uint64_t at=gp_read66(p+table+i*ow,ow);if(at<8||at>=table)return 0;}
 size_t root=(size_t)gp_read66(p+table+top*ow,ow),data=0;uint64_t pairs=0;
 if((p[root]>>4)!=13||!gp_length66(p,(size_t)table,root,&pairs,&data)||pairs>256||pairs>((size_t)table-data)/(2*rw))return 0;
 unsigned found=0,seen=0,duplicates=0;uint64_t kept=0;
 for(uint64_t i=0;i<pairs;++i){
  uint64_t kr=gp_read66(p+data+i*rw,rw),vr=gp_read66(p+data+(pairs+i)*rw,rw);if(kr>=objects||vr>=objects)return 0;
  size_t ka=(size_t)gp_read66(p+table+kr*ow,ow),va=(size_t)gp_read66(p+table+vr*ow,ow);int target=-1;
  for(unsigned j=0;j<changes;++j)if(gp_key66(p,(size_t)table,ka,set[j].key)){target=(int)j;break;}
  if(target<0)++kept;else{if(seen&(1u<<target))duplicates=1;seen|=1u<<target;if(gp_value66(p,(size_t)table,va,set[target].value))found|=1u<<target;}
 }
 if(!duplicates && found==((1u<<changes)-1)){memcpy(out,p,length);return length;}
 uint64_t total=objects+changes*2+1;if(rw<8 && total-1>=((uint64_t)1<<(rw*8)))return 0;
 uint64_t need=table+4+(kept+changes)*2*rw+total*8+32;
 for(unsigned j=0;j<changes;++j){size_t n=strlen(set[j].key);if(!n||n>255)return 0;need+=n+6;}
 if(need>cap)return 0;
 uint64_t offsets[33];size_t pos=(size_t)table;memcpy(out,p,pos);
 for(unsigned j=0;j<changes;++j){size_t n=strlen(set[j].key);if(!n||n>255)return 0;
  offsets[j*2]=pos;pos+=gp_header66(out+pos,5,n);memcpy(out+pos,set[j].key,n);pos+=n;
  offsets[j*2+1]=pos;if(set[j].value<2)out[pos++]=(uint8_t)(set[j].value?9:8);else{out[pos++]=0x10;out[pos++]=(uint8_t)set[j].value;}
 }
 offsets[changes*2]=pos;pos+=gp_header66(out+pos,13,kept+changes);
 for(unsigned half=0;half<2;++half){
  for(uint64_t i=0;i<pairs;++i){uint64_t kr=gp_read66(p+data+i*rw,rw);size_t ka=(size_t)gp_read66(p+table+kr*ow,ow);int target=0;
   for(unsigned j=0;j<changes;++j)if(gp_key66(p,(size_t)table,ka,set[j].key)){target=1;break;}
   if(!target){memcpy(out+pos,p+data+(half*pairs+i)*rw,rw);pos+=rw;}
  }
  for(unsigned j=0;j<changes;++j){gp_write66(out+pos,objects+j*2+half,rw);pos+=rw;}
 }
 size_t newtable=pos;unsigned newow=pos<=255?1:pos<=65535?2:4;
 if(total>(cap-pos-32)/newow)return 0;
 for(uint64_t i=0;i<objects;++i){gp_write66(out+pos,gp_read66(p+table+i*ow,ow),newow);pos+=newow;}
 for(unsigned i=0;i<changes*2+1;++i){gp_write66(out+pos,offsets[i],newow);pos+=newow;}
 memset(out+pos,0,32);out[pos+6]=(uint8_t)newow;out[pos+7]=(uint8_t)rw;gp_write66(out+pos+8,total,8);gp_write66(out+pos+16,total-1,8);gp_write66(out+pos+24,newtable,8);return pos+32;
}
