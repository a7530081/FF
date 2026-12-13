"""Exercise one clean run and independent proposal/definition mutations in an isolated copy."""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]


def check(directory, *errors):
    run = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(directory / 'check_side_thanalan.py'),
                          '--root', str(ROOT)], capture_output=True, encoding='utf8', check=False)
    if run.returncode != int(bool(errors)) or any('FAIL ' + error not in run.stdout for error in errors):
        raise RuntimeError(run.stderr or run.stdout)
    print('PASS', ', '.join(errors) or 'clean')


def main():
    tmp = ROOT / 'work/e27/suite/tmp/side93-96-local'
    tmp.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=tmp) as temp:
        directory = Path(temp) / 'isolated'
        shutil.copytree(HERE, directory)
        check(directory)
        manifest = directory / 'register.json'
        baseline = manifest.read_bytes()
        data = json.loads(baseline)
        entry = data['proposedRegister'][0]
        data['register'].append(entry)
        data['servedCapabilities'].pop()
        entry['file'] = '../invalid.json'
        data['proposedRegister'].append(data['proposedRegister'][1])
        manifest.write_text(json.dumps(data), encoding='utf8')
        check(directory, 'active registration is forbidden', 'rules or proposal capability snapshot drift',
              'invalid proposal file', 'candidate set changed')
        manifest.write_bytes(baseline)
        qid = entry['questId']
        quest = directory / f'{qid}.json'
        doc = json.loads(quest.read_bytes())
        doc['definition']['gates'].append('negative-test')
        doc['rewards']['gil'] += 1
        doc['definition']['capabilities'].append('unsupported-test-only')
        quest.write_text(json.dumps(doc), encoding='utf8')
        check(directory, f'{qid}: proposed with open gates', f'{qid}: gil/expFactor differ from the extract',
              f'{qid}: capabilities not served')


if __name__ == '__main__':
    main()
