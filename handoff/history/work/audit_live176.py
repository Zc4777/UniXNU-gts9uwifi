from pathlib import Path
import re,json
C=Path(__file__).resolve().parents[1];root=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-12/f-tab-s9-ultra-wifi/work/serial-gpu-live158');raw=(root/'raw.bin').read_bytes()
matches=list(re.finditer(rb'Darwin Kernel Version',raw))
start=matches[-1].start() if matches else max(0,len(raw)-180000)
data=raw[start:].decode('utf-8','replace');(C/'work/current-boot176.txt').write_text(data)
out=C/'outputs';(out/'v176当前启动日志.txt').write_text(data)
pattern=re.compile(r'GTSWIFI|GTSGPU|GTSGMU|GTSUSER|GTS.*(?:fail|refus|error|timeout)|GTSPROGRESS61 sample|GTSCADENCE|GTSPERF65|GTSFRAME52|panic|GPU|Adreno|METAL|GTSVOTE|GTSPOWER8|GTSBW|GTS.*(?:CACHE|ADDON|PLUGIN|DRIVER|ABI)',re.I)
rows=[l for l in data.splitlines() if pattern.search(l)]
print('RAW_BYTES',len(raw),'START',start,'BOOT_BYTES',len(raw)-start,'MATCHES',len(rows))
print('\n'.join(rows[:240]))
print('TAIL_FILTERED\n'+'\n'.join(rows[-35:]))
