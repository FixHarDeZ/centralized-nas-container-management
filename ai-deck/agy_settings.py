"""Merge the desk's needs into ~/.gemini/antigravity-cli/settings.json.

    python3 agy_settings.py /work [/workspaces ...]

Run by both entrypoints on every start. Two keys, nothing else touched:

- `trustedWorkspaces` gains each directory given. Without it agy opens on a
  "Do you trust the contents of this project?" screen, and a headless
  `agy -p` in an untrusted folder has nobody to answer it.
- `statusLine` points at /opt/ai-deck/agy-statusline.sh, unless the desk has
  set a status line of its own (from /statusline or /config).

The home volume keeps the file between deploys; a file agy cannot parse is
left alone rather than replaced, so a hand edit is never wiped.
"""
import json
import os
from pathlib import Path
import sys
import tempfile

STATUSLINE = '/opt/ai-deck/agy-statusline.sh'


def merge(current, workspaces):
    trusted = current.get('trustedWorkspaces')
    if not isinstance(trusted, list):
        trusted = []
    for folder in workspaces:
        if folder not in trusted:
            trusted.append(folder)
    current['trustedWorkspaces'] = trusted
    if not isinstance(current.get('statusLine'), dict):
        current['statusLine'] = {'type': 'command', 'command': STATUSLINE}
    return current


def main(argv):
    path = Path(os.environ.get('AGY_SETTINGS_FILE',
                               str(Path.home() / '.gemini/antigravity-cli/settings.json')))
    try:
        current = json.loads(path.read_text()) if path.exists() else {}
    except (OSError, ValueError):
        print(f'agy: leaving unreadable {path} alone', file=sys.stderr)
        return 0
    if not isinstance(current, dict):
        print(f'agy: leaving unexpected {path} alone', file=sys.stderr)
        return 0
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', dir=path.parent, prefix='.settings-', delete=False) as out:
        json.dump(merge(current, argv), out, indent=2)
    os.replace(out.name, path)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
