// SM8550 ICE clock: FORCE_MEM_CORE_ON bit14 and branch enable bit0.
template<class Read, class Write>
static bool enableUfsMemCore(Read read, Write write, uint32_t &before, uint32_t &after)
{
  before = read(0x74);
  if (before == 0xffffffffU) {after = before; return false;}
  const uint32_t required = (1U << 14) | 1U;
  if ((before & required) != required) write(0x74, before | required);
  after = read(0x74);
  return (after & required) == required;
}
