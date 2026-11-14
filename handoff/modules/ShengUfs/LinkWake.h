// M-PHY TX_FSM_STATE: DISABLED=0, HIBERN8=1. Query both connected TX lanes.
template<class Query, class Exit>
static const char *qualifyUfsWake(Query query, Exit exit)
{
  uint32_t a=0,b=0;
  if(!query(0,a)||!query(1,b)) return "TX FSM query failed";
  if(a==1 && b==1) {
    if(!exit()) return "Hibern8 exit failed";
    if(!query(0,a)||!query(1,b)) return "TX FSM exit verification failed";
  }
  if(a==0 || b==0 || a==1 || b==1 || a>5 || b>5)
    return "TX FSM not active";
  return nullptr;
}
