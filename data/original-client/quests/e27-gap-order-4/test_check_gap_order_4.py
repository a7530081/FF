"""Tests of the gap-order-4 checker: the shipped folder passes, deliberate corruptions are caught (negative tests).

Usage:  python -I -B -X utf8 test_check_gap_order_4.py [repo_root]
Plain asserts, no pytest. Works on a temporary copy of this folder; writes nothing into the repo.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
CHECK = os.path.join(HERE, 'check_gap_order_4.py')
FILES = [f for f in os.listdir(HERE) if f.endswith('.json')] + ['scenes']


def run(lane):
    p = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', CHECK, ROOT, lane], capture_output=True, text=True, encoding='utf-8')
    return p.returncode, p.stdout + p.stderr


def fresh():
    d = tempfile.mkdtemp(prefix='gap4-')
    for f in FILES:
        src = os.path.join(HERE, f)
        if os.path.isdir(src):
            shutil.copytree(src, os.path.join(d, f))
        else:
            shutil.copy(src, os.path.join(d, f))
    return d


def edit(lane, rel, fn):
    p = os.path.join(lane, rel)
    with open(p, encoding='utf-8') as f:
        doc = json.load(f)
    fn(doc)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)


def expect_issue(rel, fn, needle):
    lane = fresh()
    try:
        edit(lane, rel, fn)
        rc, out = run(lane)
        assert rc == 1 and needle in out, (rel, needle, rc, out[-600:])
    finally:
        shutil.rmtree(lane, ignore_errors=True)


def main():
    lane = fresh()
    try:
        rc, out = run(lane)
        assert rc == 0, out
        assert 'issues: 0' in out, out
    finally:
        shutil.rmtree(lane, ignore_errors=True)

    # 1. a scene number that is not in the decoded script
    def bad_scene(doc):
        c = next(c for c in doc['e27gap4']['changes'] if c['actorId'] == 1000514)
        c['after']['scenes'] = [99]
    expect_issue('65665.json', bad_scene, 'not in the decoded script')

    # 2. a speaker-key claim the script does not carry
    def bad_key(doc):
        doc['e27gap4']['checks']['keys']['10'] = 'KIKOKUA'
    expect_issue('65665.json', bad_key, 'does not carry speaker key')

    # 3. a key list claimed as exclusive that is not
    def bad_only(doc):
        doc['e27gap4']['checks']['only']['ALESTAN'] = [2]
    expect_issue('65665.json', bad_only, 'speaker key ALESTAN')

    # 4. an undocumented interaction change in the quest definition
    def sneaky(doc):
        st = next(s for s in doc['steps'] if s['seq'] == 255)
        st['interactions'][0]['headScene'] = 77
    expect_issue('65665.json', sneaky, 'changed without a documented change')

    # 5. a scene map binding that breaks the ascending order of one actor (ALESTAN seq 5 before seq 1)
    def swap(doc):
        for it in doc['interactions']:
            if it['actor']['id'] == 1000465 and it['sequence'] == 5:
                it['headScene'] = 1
    expect_issue('scenes/65665.json', swap, 'ascending')

    # 6. a wrong actor name in the change record (checked against the ENpcResident sheet when the install tables are readable)
    def bad_name(doc):
        for c in doc['e27gap4']['changes']:
            if c['actorId'] == 1000512:
                c['actorName'] = '膽怯的鬼哭隊隊員X'
    lane = fresh()
    try:
        edit(lane, '65665.json', bad_name)
        rc, out = run(lane)
        if 'sheet not read' in out:
            print('SKIP name test: install tables not readable')
        else:
            assert rc == 1 and 'ENpcResident 1000512' in out, out
    finally:
        shutil.rmtree(lane, ignore_errors=True)

    # 7. gates not matching the recomputed order-dp steps
    def bad_gate(doc):
        doc['gates'].append('steps [9] are mapped by order alone (order-dp): measure in the client first')
    expect_issue('65888.json', bad_gate, 'differ from recomputed')

    # 8. the register must stay inert
    def not_inert(doc):
        doc['enabled'] = True
    expect_issue('register.json', not_inert, 'not inert')

    # 9. a join claim whose speaker keys do not resolve to the actor's name
    def bad_join(doc):
        c = next(c for c in doc['e27gap4']['changes'] if c['actorId'] == 1002310)
        c['actorName'] = '可可比格'
    expect_issue('65888.json', bad_join, 'join binding')

    # 10. equivalence claim on a scene that is neither empty nor duplicated
    def bad_equiv(doc):
        doc['e27gap4']['checks']['empty'].append(2)
    expect_issue('65872.json', bad_equiv, 'not an empty handler')
    # 11. a non-empty scene bound to two interactions (scene 18 again in the seq 3 chain of 65665)
    def dup(doc):
        two = next(i for i in doc['interactions'] if i['sequence'] == 2 and i['actor']['id'] == 1000740)
        three = next(i for i in doc['interactions'] if i['sequence'] == 3 and i['actor']['id'] == 1000740)
        three['scenes'].insert(0, json.loads(json.dumps(two['scenes'][0])))
    expect_issue('scenes/65665.json', dup, 'must be exactly one')

    # 12. used and unused scenes must partition the script
    def lose(doc):
        doc['unusedScenes'] = doc['unusedScenes'][1:]
    expect_issue('scenes/65888.json', lose, 'partition')

    # 13. a shipped file that is not what the generator rebuilds
    def drift(doc):
        doc['e27gap4']['liveQuestions'].append('extra')
    expect_issue('66246.json', drift, 'rebuild: 66246.json differs')
    print('all gap-order-4 checker tests passed')


if __name__ == '__main__':
    main()
