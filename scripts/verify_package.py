"""Verify the committed install ZIP against source without recompressing it."""
from pathlib import Path
import hashlib
import json
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PAK = ROOT / 'Apps/mlp1/ZramTuner.pak'


def verify():
    manifest = json.loads((PAK / 'pak.json').read_text(encoding='utf-8'))
    package = ROOT / 'dist' / ('Zram-Swap-%s-%s.zip' % (manifest['pak_version'], manifest['platform']))
    expected = {}
    for path in PAK.rglob('*'):
        if not path.is_file() or '__pycache__' in path.parts or path.suffix == '.pyc':
            continue
        data = path.read_bytes()
        if path.suffix in ('.py', '.sh', '.txt', '.json'):
            data = data.replace(b'\r\n', b'\n')
        expected[path.relative_to(ROOT).as_posix()] = (data, 0o755 if path.suffix == '.sh' else 0o644)
    with zipfile.ZipFile(package) as archive:
        entries = archive.infolist()
        names = [entry.filename for entry in entries]
        if len(names) != len(set(names)) or set(names) != set(expected):
            raise ValueError('ZIP has missing, unexpected, or duplicate paths')
        for entry in entries:
            data, mode = expected[entry.filename]
            if archive.read(entry) != data:
                raise ValueError('ZIP content differs: ' + entry.filename)
            if entry.create_system != 3 or (entry.external_attr >> 16) & 0o777 != mode:
                raise ValueError('ZIP permissions differ: ' + entry.filename)
    checksum = hashlib.sha256(package.read_bytes()).hexdigest()
    checksum_file = package.parent / 'SHA256SUMS'
    if checksum_file.read_text(encoding='ascii').strip() != checksum + '  ' + package.name:
        raise ValueError('SHA256SUMS does not match the package')
    print('Verified %d files, paths, permissions, CRCs, and SHA256: %s' % (len(expected), checksum))


if __name__ == '__main__':
    verify()
