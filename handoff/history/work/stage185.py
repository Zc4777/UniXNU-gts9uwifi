from pathlib import Path
import shutil

workspace = Path(__file__).resolve().parents[1]
previous = workspace / 'work/wifi184'
out = workspace / 'work/wifi185'
package = Path.home() / 'unixnu-work/UniXNU-gts9uwifi/package'
for name in ('kernel', 'metadata', 'sources'):
    (out / name).mkdir(parents=True, exist_ok=True)
for name in ('payload.img', 'checks.json', 'unixnu.toml'):
    shutil.copyfile(previous / 'metadata' / name, out / 'metadata' / name)
shutil.copyfile(previous / 'firmware.json', out / 'firmware.json')

source = (workspace / 'work/GtsWifiDma178.cpp').read_text()
source = source.replace('extern "C" unsigned int pmap_cache_attributes(ppnum_t);',
                        'extern "C" unsigned int pmap_cache_attributes(ppnum_t);\n'
                        'extern "C" uint64_t kvtophys(vm_offset_t);')
source = source.replace('constexpr size_t Registers=0x100000,Bytes=128u<<20,TablePages=66;', '''constexpr size_t Registers = 0x100000, Bytes = 128u << 20, TablePages = 66;
constexpr size_t SmmuPage = 4096, TableBytes = TablePages * SmmuPage;
constexpr uint64_t PhysicalLimit = 1ull << 36;''')
point = 'int barrier(void *)'
assert source.count(point) == 1
source = source.replace(point, '''// The CPU view and device IOVA are contiguous. The wired backing pages need
// not be adjacent, so coalesce only the physical runs that actually are.
int buildDmaTables(IOBufferMemoryDescriptor *buffer, IOBufferMemoryDescriptor *tables) {
 const uintptr_t va = reinterpret_cast<uintptr_t>(buffer->getBytesNoCopy());
 const uintptr_t tableVa = reinterpret_cast<uintptr_t>(tables->getBytesNoCopy());
 const uint64_t tablePa = kvtophys(tableVa);
 if (!tablePa || (tablePa & (SmmuPage - 1)) || tablePa > PhysicalLimit - TableBytes) {
  kprintf("GTSWIFI185 invalid-table-pa=%llx\\n", tablePa);
  return -8;
 }
 for (size_t off = 0; off < TableBytes; off += SmmuPage) {
  if (kvtophys(tableVa + off) != tablePa + off) {
   kprintf("GTSWIFI185 noncontiguous-table-offset=%llu\\n", (uint64_t)off);
   return -8;
  }
 }
 constexpr size_t rangeBytes = (Bytes / SmmuPage) * sizeof(ArmSmmu4KRange);
 auto *ranges = static_cast<ArmSmmu4KRange *>(IOMallocData(rangeBytes));
 if (!ranges) return -7;
 size_t count = 0;
 int status = 0;
 for (size_t off = 0; off < Bytes; off += SmmuPage) {
  const uint64_t pa = kvtophys(va + off);
  if (!pa || (pa & (SmmuPage - 1)) || pa > PhysicalLimit - SmmuPage) {
   kprintf("GTSWIFI185 invalid-arena-pa=%llx offset=%llu\\n", pa, (uint64_t)off);
   status = -8;
   break;
  }
  const unsigned attr = pmap_cache_attributes(ppnum_t(pa >> PAGE_SHIFT));
  if (attr != VM_WIMG_WCOMB) {
   kprintf("GTSWIFI185 dma-cache-refused offset=%llu attr=%x expected=%x\\n",
           (uint64_t)off, attr, VM_WIMG_WCOMB);
   status = -9;
   break;
  }
  if (count && ranges[count - 1].physical + ranges[count - 1].bytes == pa) {
   ranges[count - 1].bytes += SmmuPage;
  } else {
   ranges[count++] = {IOVA + off, pa, SmmuPage, ArmSmmu4KRead | ArmSmmu4KWrite, 0, 3};
  }
 }
 if (!status) {
  tc = {32, 36, tablePa, Bytes / SmmuPage};
  const int result = ArmSmmu4KBuild(&tc, ranges, count, reinterpret_cast<uint64_t *>(tableVa), TablePages, &tr);
  kprintf("GTSWIFI185 dma-map result=%d runs=%llu pages=%llu table-pa=%llx\\n",
          result, (uint64_t)count, (uint64_t)tr.leaf_pages, tablePa);
  if (result) status = -10 - result;
 }
 IOFreeData(ranges, rangeBytes);
 return status;
}
int barrier(void *)''')
start = source.index(' // This lock also serializes')
end = source.index(' // All handlers precede context activation', start)
source = source[:start] + ''' // Non-pageable IOKit buffers keep the pages wired. The table walker still
 // requires a small, contiguous physical pool within the SMMU's address size.
 const IOOptionBits options = IOOptionBits(kIODirectionInOut) | IOOptionBits(kIOMemoryMapperNone);
 auto *newArena = IOBufferMemoryDescriptor::inTaskWithOptions(
     kernel_task, options | kIOMapWriteCombineCache, Bytes, PAGE_SIZE);
 auto *newPool = IOBufferMemoryDescriptor::inTaskWithPhysicalMask(
     kernel_task, options | kIOMemoryPhysicallyContiguous, TableBytes,
     (PhysicalLimit - 1) & ~uint64_t(PAGE_MASK));
 int rc = newArena && newPool ? buildDmaTables(newArena, newPool) : -7;
 if (rc) {
  OSSafeReleaseNULL(newArena);
  OSSafeReleaseNULL(newPool);
  return rc;
 }
 bzero(newArena->getBytesNoCopy(), Bytes);
 clean(newPool->getBytesNoCopy(), TableBytes);

 // Serialize SMMU register programming with audio. No I/O is exposed yet.
 AppsSmmuLock guard;
 rc = guard.ready() ? gtsWifiLease178(read, readq, &lease) : -1;
 kprintf("GTSWIFI178 dma-select=%d cr0=%x id=%x/%x/%x slot=%u bank=%u asid=%u\\n",
         rc, lease.cr0, lease.id0, lease.id1, lease.id2, lease.slot, lease.bank, lease.asid);
 if (rc) {
  OSSafeReleaseNULL(newArena);
  OSSafeReleaseNULL(newPool);
  return rc;
 }
 arena = newArena;
 pool = newPool;
''' + source[end:]
source = source.replace('iova=%llx pa=%llx bytes=', 'iova=%llx bytes=').replace('IOVA,pa,(uint64_t)Bytes', 'IOVA,(uint64_t)Bytes')
(package / 'GtsWifiDma178.cpp').write_text(source)
shutil.copyfile(package / 'GtsWifiDma178.cpp', out / 'sources/GtsWifiDma178.cpp')
