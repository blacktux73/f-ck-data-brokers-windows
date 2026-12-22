#!/usr/bin/env python3
"""Build fdb_standalone.py: one file with the whole fuck_data_brokers package embedded.

    python build_standalone.py <path to repo folder> [output file]
"""
import base64
import hashlib
import io
import sys
import zipfile
from pathlib import Path

TEMPLATE = '''#!/usr/bin/env python3
"""Self-contained fuck_data_brokers. One file, no dependencies, no src folder needed.

    python fdb_standalone.py          the menu
    python fdb_standalone.py --help   every command

On first run the embedded package is unpacked to a private cache folder (read-only code, nothing else is
written there). Your own data still lives where the tool always keeps it (~/.fuck_data_brokers, or FDB_HOME)."""
import base64
import io
import os
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

BUILD = '@BUILD@'
PAYLOAD = (
@PAYLOAD@
)


def cache_root():
    base = os.environ.get('LOCALAPPDATA') or os.environ.get('XDG_CACHE_HOME') or str(Path.home() / '.cache')
    return Path(base) / 'fuck_data_brokers_standalone'


def unpack():
    target = cache_root() / BUILD
    if (target / 'fuck_data_brokers' / 'cli.py').is_file():
        return target
    cache_root().mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix='unpack-', dir=str(cache_root())))
    try:
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(''.join(PAYLOAD)))) as archive:
            archive.extractall(staging)
        try:
            staging.rename(target)
        except OSError:
            # Another copy unpacked at the same moment: use theirs.
            if not (target / 'fuck_data_brokers' / 'cli.py').is_file():
                raise
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    # Drop older unpacked builds.
    for old in cache_root().iterdir():
        if old.is_dir() and old.name != BUILD:
            shutil.rmtree(old, ignore_errors=True)
    return target


if __name__ == '__main__':
    sys.path.insert(0, str(unpack()))
    from fuck_data_brokers import main
    sys.exit(main() or 0)
'''


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    repo = Path(sys.argv[1])
    out = Path(sys.argv[2] if len(sys.argv) > 2 else 'fdb_standalone.py')
    package = repo / 'src' / 'fuck_data_brokers'
    if not (package / 'cli.py').is_file():
        sys.exit('No src/fuck_data_brokers/cli.py under ' + str(repo))

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in sorted(package.rglob('*')):
            if path.is_file() and '__pycache__' not in path.parts and path.suffix != '.pyc':
                archive.write(path, Path('fuck_data_brokers', *path.relative_to(package).parts).as_posix())
    raw = buffer.getvalue()
    build = hashlib.sha256(raw).hexdigest()[:12]
    encoded = base64.b64encode(raw).decode('ascii')
    lines = ',\n'.join('    ' + repr(encoded[i:i + 100]) for i in range(0, len(encoded), 100))
    out.write_text(TEMPLATE.replace('@BUILD@', build).replace('@PAYLOAD@', lines), encoding='utf-8', newline='\n')
    print('wrote', out, f'({out.stat().st_size // 1024} KB, build {build})')


if __name__ == '__main__':
    main()
