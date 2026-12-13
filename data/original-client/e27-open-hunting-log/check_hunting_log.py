"""Offline TC identity checker. No fallback to a skipped sheet check."""
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(Path(os.environ.get('REPO_ROOT', HERE.parents[2])) / 'tools/job_audit'))
from local_excel import read_sheet


def check(ok, message):
    if not ok:
        raise ValueError(message)


def audit(data, notes, targets, names):
    policy = data['consumerPolicy']
    check(all(policy.get(k) is False for k in ('enabled', 'creditKills', 'awardExp', 'unlock')), 'must remain disabled')
    check(policy['excludedEmptyTargets'] == len(targets) - 1 - len(data['targets']), 'excluded target count')
    for key in ('MonsterNote.Column1', 'MonsterNote.Column6-9'):
        check(data['columnMeaning'][key].startswith('INFERRED'), key)
    wanted = {}
    for number, raw in targets.items():
        link = raw['Column1']
        if number and link and names[link]['Column0'].strip():
            wanted[number] = (link, names[link]['Column0'])
    actual = {t['monsterNoteTargetId']: t for t in data['targets']}
    check(len(actual) == len(data['targets']) and actual.keys() == wanted.keys(), 'target inventory')
    def verify_name(obj):
        ident = obj['monsterNoteTargetId']
        check(obj['bnpcNameId'] > 0 and bool(obj['bnpcNameTc'].strip()), 'empty name or id')
        check((obj['bnpcNameId'], obj['bnpcNameTc']) == wanted.get(ident), 'target/name mismatch')
    for obj in actual.values():
        verify_name(obj)
    remaining = set(notes)
    check(len(data['groups']) == 12 and len(data['unlockQuests']) == 17, 'group and unlock counts')
    jobs = {g['abbr']:g for g in data['groups'] if 'classJobId' in g}
    unlocks = data['unlockQuests']
    check(len(jobs) == 9 and jobs.keys() == {u['classAbbrFromNativeId'] for u in unlocks}, 'job coverage')
    check(len({u['questId'] for u in unlocks}) == 17 and sum(bool(u['hasUnlockParams']) for u in unlocks) == 8
          and all(u['luaLogMessageMonsterNotePageUnlock'] for u in unlocks), 'unlock evidence')
    for g in data['groups']:
        if 'classJobId' in g:
            raw_values = [page['expInferred'] for page in g['pages']]
            check(g['classJobId']*10000 == g['rowBase'] and g['classJobNameTc'] == g['groupName'], 'class identity')
            check(raw_values == sorted(raw_values), 'raw class column 1 order')
        check(len(g['pages']) == 50, 'page count')
        populated = 0
        for no, p in enumerate(g['pages'], 1):
            check(p['name'] == g['groupName'] + str(no).zfill(2), 'page label')
            check(bool(p['targets']) == ('classJobId' in g or no <= 30), 'page occupancy')
            key = p['rowId']
            remaining.remove(key)
            row = notes[key]
            check(key == no + g['rowBase'] and p['page'] == no and p['name'] == row['Column0'], 'page key')
            check(p['expInferred'] == row['Column1'], 'raw column 1')
            fields = [i for i in range(2, 6) if row[f'Column{i}']]
            check(len(fields) == len(p['targets']), 'page target count')
            for i, t in zip(fields, p['targets']):
                verify_name(t)
                check(t['monsterNoteTargetId'] == row[f'Column{i}'] and 0 < t['kills'] == row[f'Column{i+4}'], 'raw page columns')
            if fields and all(actual[row[f'Column{i}']]['spawnTerritories'] for i in fields):
                populated += 1
        check(populated == g['pagesFullySpawnable'], 'empty or uncovered page credited')
    check(not remaining, 'omitted pages')


if __name__ == '__main__':
    exd = Path(os.environ.get('E27_TC_EXD') or os.environ['EXD_ROOT'])
    reg = json.loads((HERE / 'register.json').read_bytes())
    check(reg.get('enabled') is False and reg.get('register') == [], 'active registration')
    data = json.loads((HERE / 'hunting-log.json').read_bytes())
    sheets = [read_sheet(exd, key).rows for key in ('MonsterNote', 'MonsterNoteTarget', 'BNpcName')]
    audit(data, *sheets)
    # These names span multiple BNpcBase groups. Count each layout instance, not only the last group.
    for name, tid, count in ((420, '138', 8), (91, '148', 44), (317, '141', 16)):
        hits = [t['spawnTerritories'][tid]['count'] for t in data['targets'] if t['bnpcNameId'] == name]
        check(hits == [count] * (2 if name == 91 else 1), 'multi-base ambient count')
    root = Path(os.environ.get('REPO_ROOT', HERE.parents[2]))
    play = {q['questId'] for q in json.loads((root / 'data/original-client/quests/playable.json').read_bytes())['quests']}
    check(all(q['inPlayableJson'] == (q['questId'] in play) for q in data['unlockQuests']), 'unlock inventory drift')
    for flag in ('enabled', 'creditKills', 'awardExp', 'unlock'):
        changed = dict(data, consumerPolicy=dict(data['consumerPolicy'], **{flag: True}))
        try:
            audit(changed, *sheets)
        except ValueError as err:
            check(str(err) == 'must remain disabled', 'wrong mutation result')
        else:
            raise ValueError('accepted mutation: ' + flag)
    print('Static target identities verified; 4 activation mutations rejected')
