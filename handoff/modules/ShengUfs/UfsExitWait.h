// Bounded asynchronous power completion; ordinary UIC completion is separate.
template<class Read, class Expired, class Delay>
static bool waitUfsExit(Read read, Expired expired, Delay delay, uint32_t &seen)
{
  seen=0;
  do {
    const uint32_t status=read(); seen|=status;
    if(status & (0xf0000U | 4U)) return false;
    if(status & 0x20U) return true;
    if(expired()) return false;
    delay();
  } while(true);
}
