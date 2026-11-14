// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <cassert>
#include <cstdio>
#include <cstring>
#include <vector>
#include "../RootAuthorization.h"
struct Node { const char *id; Node *parent; int signedWindow; bool online; };
struct Ops {
  std::vector<Node *> media; unsigned at=0; bool stable=true;
  Node *next(){return at<media.size()?media[at++]:nullptr;}
  const char *uuid(Node *n){return n->id && strlen(n->id)==36?n->id:nullptr;}
  Node *parent(Node *n){return n->parent;}
  int authenticate(Node *n,const char *id){if(!n->signedWindow)return -1;return n->online && !strcmp(id,"04769D26-2CA0-4825-B443-E2E5F88300F2")?1:0;}
  bool valid(){return stable;}
};
int main(){
  const char *uuid="04769D26-2CA0-4825-B443-E2E5F88300F2";
  Node window={nullptr,nullptr,1,true}, volume={uuid,&window,0,true};unsigned m,d;
  Ops ok;ok.media={&volume};assert(ufsAuthorizeMountedMedia(ok,m,d)&&m==1&&d==2);
  Ops none;assert(!ufsAuthorizeMountedMedia(none,m,d));
  Ops duplicate;duplicate.media={&volume,&volume};assert(!ufsAuthorizeMountedMedia(duplicate,m,d)&&m==2);
  Node alien={uuid,nullptr,0,true};Ops unrelated;unrelated.media={&alien};assert(!ufsAuthorizeMountedMedia(unrelated,m,d));
  Node wrong={"14769D26-2CA0-4825-B443-E2E5F88300F2",&window,0,true};Ops bad;bad.media={&wrong};assert(!ufsAuthorizeMountedMedia(bad,m,d));
  for(const char *id:{static_cast<const char *>(nullptr),"","short"}){Node invalid={id,&window,0,true};Ops x;x.media={&invalid};assert(!ufsAuthorizeMountedMedia(x,m,d));}
  window.online=false;Ops offline;offline.media={&volume};assert(!ufsAuthorizeMountedMedia(offline,m,d));window.online=true;
  Node cycle={uuid,nullptr,0,true};cycle.parent=&cycle;Ops looping;looping.media={&cycle};assert(!ufsAuthorizeMountedMedia(looping,m,d)&&d==64);
  Ops unstable;unstable.media={&volume};unstable.stable=false;assert(!ufsAuthorizeMountedMedia(unstable,m,d));
  puts("PASS: mounted media binding; wrong UUID, unrelated ancestry, duplicate devices, offline window, missing UUID, cycle and invalid iterator refused");
}
