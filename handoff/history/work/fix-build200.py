from pathlib import Path
import shutil

workspace = Path(__file__).resolve().parents[1]
board = Path.home() / 'unixnu-work/UniXNU-gts9uwifi'
legacy = board / 'scripts/build-gts-legacy-display.py'
text = legacy.read_text()
line = " ('        // The two content scans read every pixel again;', '        native_legacy_pipeline53(23);\\n        // The two content scans read every pixel again;'),\n"
if line in text:
    text = text.replace(line, '')
legacy.write_text(text)
runtime = workspace / 'work/gts-runtime200.py'
shutil.copyfile(runtime, board / 'scripts/gts-runtime200.py')
print('Updated200 removed obsolete display trace anchor', flush=True)
