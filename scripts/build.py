"""Build the installable SD-card archive using only Python's standard library."""
from pathlib import Path
import hashlib
import json
import zipfile

ROOT=Path(__file__).resolve().parents[1]
PAK=ROOT/'Apps/mlp1/ZramTuner.pak'

def build():
    manifest=json.loads((PAK/'pak.json').read_text(encoding='utf-8'))
    output=ROOT/'dist'/('Zram-Swap-%s-%s.zip' % (manifest['pak_version'],manifest['platform']))
    output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(PAK.rglob('*')):
            if not path.is_file() or '__pycache__' in path.parts or path.suffix=='.pyc':continue
            data=path.read_bytes()
            if path.suffix in ('.py','.sh','.txt','.json'):
                data=data.replace(b'\r\n',b'\n')
            if path.suffix=='.py':compile(data,str(path.relative_to(ROOT)),'exec')
            entry=zipfile.ZipInfo(path.relative_to(ROOT).as_posix())
            entry.create_system=3
            entry.external_attr=(0o100755 if path.suffix=='.sh' else 0o100644)<<16
            archive.writestr(entry,data,compress_type=zipfile.ZIP_DEFLATED)
    checksum=hashlib.sha256(output.read_bytes()).hexdigest()
    (output.parent/'SHA256SUMS').write_bytes((checksum+'  '+output.name+'\n').encode('ascii'))
    print(output.name,output.stat().st_size,'bytes',checksum)
    return output

if __name__=='__main__':build()
