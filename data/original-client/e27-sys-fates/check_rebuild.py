"""Offline rebuild from the three audited repository builders. No gameplay or raw EXD access."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

BASE = Path(__file__).resolve().parent.parent
ROOT = BASE.parents[1]
BUILDERS = (
    ('fate-1/build_fate_1.py', 'e27-fate-1', '930aa3b8d58d60b45cac917818c694be4789a630ca0d28f0c991317c6b1e4ef5'),
    ('fate-2/build_fate2.py', 'e27-fate-2', '4b373f74fe2d7fbc061f4c4f313ef79badae234b95f1491fad60ef80fd9d8521'),
    ('c5-sys-fates/build_catalog.py', 'e27-sys-fates', 'bc8c6c4e5401f9be5da974a86bbb85bf179cf83eb5e8abd6fd24c94b669eecd0'),
)


def replace_line(source, key, value):
    result, n = re.subn('(?m)^' + key + ' = .*$', lambda _: key + ' = ' + repr(value), source)
    if n != 1:
        raise ValueError('builder changed: ' + key)
    return result


def offline_values(raw):
    doc = json.loads(raw)
    if doc['sources']['rawExd']['path'] != 'Fate_0_tc.exd':
        raise ValueError('non-portable raw evidence path')
    # Retain historical evidence in the catalogue, but never claim these fields were remeasured.
    doc['sources']['rawExd'].pop('sha256')
    for row in doc['fates']:
        row.pop('nameInRawExd')
    return doc


def main():
    scratch = ROOT / 'work/e27/suite/tmp/fate100-102-offline'
    scratch.mkdir(parents=True, exist_ok=True)
    for tid in (134, 135, 137, 138, 139, 180, 148, 152, 153, 154):
        bg = json.loads((BASE / f'spawns/{tid}.json').read_bytes())['territory']['bg']
        if not re.fullmatch('[fs]1f[1-6]', bg):
            raise ValueError('unexpected territory key')
    with tempfile.TemporaryDirectory(dir=scratch) as folder:
        for name, lane, digest in BUILDERS:
            builder = ROOT / 'work/e27/lanes' / name
            raw = builder.read_bytes()
            if hashlib.sha256(raw.replace(b'\r\n', b'\n')).hexdigest() != digest:
                raise ValueError('review new builder before running: ' + name)
            out = Path(folder) / lane
            script = out.with_suffix('.py')
            src = replace_line(raw.decode('utf8'), 'ROOT', str(ROOT))
            src = replace_line(src, 'OUT', str(out))
            if lane == 'e27-sys-fates':
                src = replace_line(src, 'RAW_EXD', 'Fate_0_tc.exd')
                src = replace_line(src, '    raw', None)
            script.write_text(src, encoding='utf8')
            run = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(script)], cwd=folder,
                                 capture_output=True, encoding='utf8', check=False)
            if run.returncode:
                raise RuntimeError(run.stderr or run.stdout)
            expected = {'fates-2x.json' if lane == 'e27-sys-fates' else 'fates.json', 'register.json'}
            if lane == 'e27-fate-1':
                expected.add('packets.json')
            if {f.name for f in out.iterdir()} != expected:
                raise ValueError('unexpected builder output: ' + lane)
            for file in sorted(expected):
                check = (out / file).read_bytes()
                baseline = (BASE / lane / file).read_bytes()
                if file == 'fates-2x.json':
                    if offline_values(check) != offline_values(baseline):
                        raise ValueError('observation rebuild mismatch')
                    print(lane, file, 'PASS except historical rawExd.sha256 and nameInRawExd')
                elif baseline.replace(b'\r\n', b'\n') != check.replace(b'\r\n', b'\n'):
                    raise ValueError('byte mismatch: ' + lane + '/' + file)
                else:
                    print(lane, file, 'PASS identical after LF normalization')


if __name__ == '__main__':
    main()
