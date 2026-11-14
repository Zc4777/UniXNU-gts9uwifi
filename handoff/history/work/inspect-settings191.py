from pathlib import Path
import json
import plistlib

system = Path.home() / 'unixnu-work/tools/mnt-systemos-v47/root'
for relative in ('Applications/Preferences.app', 'System/Applications/Preferences.app',
                 'System/Library/PrivateFrameworks/Preferences.framework',
                 'System/Library/PreferenceBundles/WiFiSettings.bundle'):
    directory = system / relative
    if not directory.exists():
        continue
    print(relative, flush=True)
    for path in directory.glob('*.plist'):
        try:
            value = plistlib.loads(path.read_bytes())
        except Exception:
            continue
        def visit(item):
            if isinstance(item, dict):
                if any('wifi' in str(child).lower() or 'wi-fi' in str(child).lower()
                       for child in item.values() if isinstance(child, str)):
                    print(path.name, json.dumps(item, default=str, ensure_ascii=False)[:2600])
                for child in item.values():
                    visit(child)
            elif isinstance(item, list):
                for child in item:
                    visit(child)
        visit(value)
