"""Independent takeover audit. Never import or run any program from the original lane."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import argparse
import json
import os
import re
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
SOURCE = ROOT / 'work/e27/lanes/open-hunting-log/open-hunting-log-0001.patch'
TARGET = 'data/original-client/e27-open-hunting-log/'
PATCH = 'open-hunting-log-0002.patch'
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / 'tools/job_audit'))
from local_excel import read_sheet


def must(ok, why):
    if not ok:
        raise ValueError(why)


def dump(data):
    return json.dumps(data, ensure_ascii=False, indent=1) + '\n'


def extract(text, filename):
    start = '+++ b/' + TARGET + filename + '\n'
    must(text.count(start) == 1, filename)
    body = text.split(start)[1].split('\ndiff --git ', 1)[0].rstrip('\n').split('\n')
    must(body.pop(0) == '@@ -0,0 +1,' + str(len(body)) + ' @@' and all(s.startswith('+') for s in body), 'hunk')
    return '\n'.join(line[1:] for line in body) + '\n'


def addition(name, content):
    path = TARGET + name
    lines = content.removesuffix('\n').split('\n')
    return '\n'.join([f'diff --git a/{path} b/{path}', 'new file mode 100644', '--- /dev/null',
                      '+++ b/' + path, f'@@ -0,0 +1,{len(lines)} @@', *('+' + line for line in lines)]) + '\n'


def collect():
    snapshot = SOURCE.read_text(encoding='utf8')
    original = json.loads(extract(snapshot, 'hunting-log.json'))
    reg = json.loads(extract(snapshot, 'register.json'))
    must(reg['sharedListsTouched'] == [] and reg['lane'] == 'open-hunting-log', 'registration drift')
    exd = Path(os.environ.get('EXD_ROOT', ROOT.parent / 'FINAL FANTASY XIV TC/素材提取/named_tables/exd'))
    notes, raw, name = (read_sheet(exd, key).rows for key in ('MonsterNote', 'MonsterNoteTarget', 'BNpcName'))
    zeros = {i for i, t in raw.items() if t['Column1'] == 0}
    blank = {i for i, t in raw.items() if not name[t['Column1']]['Column0'].strip()}
    must(zeros == blank and len(blank) == 209 and {0, 484, 780, 783, 822} <= blank, 'empty set drift')
    old = {t['monsterNoteTargetId']: t for t in original['targets']}
    must(len(raw) == 850 and set(old) == set(raw) - {0} and len(original['targets']) == 849, 'original inventory')
    for ident, item in old.items():
        native_id = raw[ident]['Column1']
        must(item['bnpcNameId'] == native_id and item['bnpcNameTc'] == name[native_id]['Column0'], 'original link drift')
    refs = Counter(r[f'Column{col}'] for r in notes.values() for col in range(2,6) if r[f'Column{col}'])
    must(len(notes) == 600 and len(refs) == 362 and sum(refs.values()) == 666 and
         not refs.keys() & blank and refs.keys() <= old.keys(), 'invalid referenced target')
    result = deepcopy(original)
    result['consumerPolicy'] = dict(enabled=False, excludedEmptyTargets=len(blank)-1,
                                    inferredOnly=['MonsterNote.Column1','MonsterNote.Column6-9'],
                                    awardExp=False, creditKills=False, unlock=False)
    result['targets'] = [obj for obj in result['targets'] if obj['monsterNoteTargetId'] not in blank]
    must(len(result['targets']) == 641, 'filtered size')
    pages = set()
    counts = {}
    for group in result['groups']:
        before = group['pagesFullySpawnable']
        after = active = 0
        for page in group['pages']:
            key = page['rowId']
            must(key not in pages, 'duplicate page')
            pages.add(key)
            expected = [notes[key][f'Column{c}'] for c in range(2,6) if notes[key][f'Column{c}']]
            must(expected == [t['monsterNoteTargetId'] for t in page['targets']], 'page reference')
            for entry in page['targets']:
                target = old[entry['monsterNoteTargetId']]
                must(entry['bnpcNameId'] > 0 and entry['bnpcNameTc'].strip() and
                     all(entry[k] == target[k] for k in ('bnpcNameId', 'bnpcNameTc')), 'bad page identity')
            if expected:
                active += 1
                after += int(all(old[i]['spawnTerritories'] for i in expected))
        must(before - after == 50 - active, 'coverage drift')
        group['pagesFullySpawnable'] = after
        counts[group['rowBase']] = dict(active=active, before=before, after=after)
    must(pages == notes.keys() and sum(g['active'] for g in counts.values()) == 540, 'page coverage')
    # Only the two local replacement templates are loaded. The old lane contributes JSON only.
    audit = runpy.run_path(str(HERE / 'checker.py.in'))['audit']
    refresh = runpy.run_path(str(HERE / 'builder.py.in'))['refresh']
    audit(result, notes, raw, name)
    must(refresh(deepcopy(result), exd) == result, 'builder not idempotent')
    for case in ('zero-id', 'blank-name', 'mismatched-id', 'dangling', 'extra-empty', 'empty-credit'):
        bad = deepcopy(result)
        slot = bad['groups'][0]['pages'][0]['targets'][0]
        if case == 'zero-id':
            bad['targets'][0]['bnpcNameId'] = 0
        if case == 'blank-name':
            slot['bnpcNameTc'] = ' '
        if case == 'mismatched-id':
            slot['bnpcNameId'] += 1
        if case == 'dangling':
            slot['monsterNoteTargetId'] = 822
        if case == 'extra-empty':
            bad['targets'].append(old[484])
        if case == 'empty-credit':
            bad['groups'][-1]['pagesFullySpawnable'] += 1
        try:
            audit(bad, notes, raw, name)
        except ValueError:
            continue
        raise ValueError('accepted negative: ' + case)
    content = {'build_hunting_log.py':(HERE/'builder.py.in').read_text(encoding='utf8'),
               'check_hunting_log.py':(HERE/'checker.py.in').read_text(encoding='utf8'),
               'register.json':extract(snapshot, 'register.json'), 'hunting-log.json':dump(result)}
    patch = ''.join(addition(k, v) for k,v in content.items())
    must(all(extract(patch, k) == v for k,v in content.items()) and not re.search(r'[A-Za-z]:[\\/]', patch), 'output drift')
    report = dict(originalSha256LF=sha256(snapshot.encode()).hexdigest(), replacementSha256LF=sha256(patch.encode()).hexdigest(),
                  originalCount=len(old), kept=len(result['targets']), excludedIds=sorted(blank-{0}),
                  references=sum(refs.values()), distinctReferenced=len(refs), emptyReferenced=0,
                  coverage=counts, negativeCases=6, registered=False, live=False)
    return patch, report


def run(generate):
    patch, report = collect()
    data = {PATCH:patch, 'audit.json':dump(report), 'SHA256SUMS':report['replacementSha256LF']+'  '+PATCH+'\n'}
    env = {k:v for k,v in os.environ.items() if not k.upper().startswith('GIT_')}
    env.update(GIT_CEILING_DIRECTORIES=str(HERE.parent), GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1')
    subprocess.run(['git','apply','--no-index','--check','-'], input=patch.encode(), cwd=HERE, env=env, check=True)
    for name, text in data.items():
        path = HERE / name
        must(path.resolve() == path and (not path.exists() or path.stat().st_nlink == 1), name)
        if generate:
            path.write_bytes(text.encode())
        must(path.read_text(encoding='utf8') == text, name)
    print(report['replacementSha256LF'], report['coverage'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--generate', action='store_true')
    run(parser.parse_args().generate)
