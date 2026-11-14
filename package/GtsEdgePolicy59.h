#pragma once
// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <stdint.h>
struct GtsEdgePolicy59 {
 bool down[256]={},edge[256]={};unsigned begins=0,edgeBegins=0,rejected=0;
 bool mark(unsigned id,unsigned mask,bool touch,int32_t x,int32_t y) {
  if(id>=256){++rejected;return false;}
  if(mask&2u){
   if(touch&&!down[id]){
    down[id]=true;++begins;
    if(x<0||x>65536||y<0||y>65536){edge[id]=false;++rejected;}
    else edge[id]=x<=48*65536/2960||x>=65536-48*65536/2960||y<=48*65536/1848||y>=65536-48*65536/1848;
    if(edge[id])++edgeBegins;
   }
  }
  bool result=edge[id];
  if((mask&2u)&&!touch){down[id]=false;edge[id]=false;}
  return result;
 }
};
