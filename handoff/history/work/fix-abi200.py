from pathlib import Path

board = Path.home() / 'unixnu-work/UniXNU-gts9uwifi'
path = board / 'package/OriginalAcceleratorABI.h'
text = path.read_text()
if '#define NATIVE_ACCELERATOR_BASE' not in text:
    text += '\n// Full upstream accelerator shares this OS-selected base name.\n#define NATIVE_ACCELERATOR_BASE IOAcceleratorES\n'
path.write_text(text)
print('Selected original iPadOS17 IOAcceleratorES base for upstream accelerator', flush=True)
