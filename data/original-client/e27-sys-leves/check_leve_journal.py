"""E27 c5-sys-leves checker. Run: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 data/original-client/e27-sys-leves/check_leve_journal.py
Re-reads the installed TC sheets (read-only) row by row and compares every value in leve-journal.json; checks that register.json is inert;
re-checks the Codex proposal's sample rows (work/codex/systems/solo-round1/leves/sample.json, clue data only). Exit 1 on any failure.
Engineering checks only: nothing here is client behaviour."""
import re
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_leve_journal as B   # noqa: E402  (paths and the sheet reader only; values are re-read below)
from pathlib import Path   # noqa: E402

S = B.S
ok_n = bad_n = 0


def ok(cond, what):
    global ok_n, bad_n
    if cond:
        ok_n += 1
    else:
        bad_n += 1
        print('FAIL', what)


def jload(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


doc = jload(os.path.join(HERE, 'leve-journal.json'))
reg = jload(os.path.join(HERE, 'register.json'))
ok(reg.get('enabled') is False and reg.get('capabilities') == [] and reg.get('switch') == 'OF_E27_LEVES', 'register inert')

ROOT = Path(B.REPO)

# Parse source declarations only. Never import or start the live front.
cs = (ROOT / 'src/Reimagined.Runs/ClientQuests.cs').read_text(encoding='utf8')
py = (ROOT / 'work/original-client-run/event_flow.py').read_text(encoding='utf8')
host = set(re.findall(r'"([^"]+)"', re.search(r'FrontServedCapabilities\s*=[^{]*\{([^}]*)\}', cs).group(1)))
front = set(re.findall(r"'([^']+)'", re.search(r'^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}', py, re.M).group(1)))
ok(bool(host) and host == front, 'host/front capability mismatch')
ok(not any(t.startswith(('leve-', 'levemete-', 'levequest-')) for t in host | front), 'leve capability now served: review closed lane')
print('host/front declared capabilities:', len(host), len(front), 'leve registration: disabled' if reg.get('enabled') is False else 'invalid')

ok(doc == B.build(), 'journal differs from offline rebuild')
ok(len(doc['leves']) == 191, 'exactly 191 journal entries')
ids = {lv['id'] for lv in doc['leves']}
leve = S.read(Path(B.EXD), 'Leve', Path(B.SCH) / 'Leve.yml')
named = {k: r for k, r in leve.items() if r.get('Name')}
ok(doc['leveRowsNamed'] == len(named) == 1757, 'named Leve rows 1757')
battle = {k for k, r in named.items() if B.BATTLE_LO <= int(r['DataId']) < B.BATTLE_HI}
ok(ids == battle and doc['battleLeves'] == 191, 'battle leve set = DataId band 65536..131071 (191)')
FIELDS = {'name': 'Name', 'classJobLevel': 'ClassJobLevel', 'classJobCategory': 'ClassJobCategory', 'allowanceCost': 'AllowanceCost',
          'canCancel': 'CanCancel', 'timeLimitMinutes': 'TimeLimit', 'maxDifficulty': 'MaxDifficulty', 'expReward': 'ExpReward',
          'gilReward': 'GilReward', 'dataId': 'DataId', 'levelLevemete': 'LevelLevemete'}
for lv in doc['leves']:
    r = leve[lv['id']]
    for k, col in FIELDS.items():
        v = r[col]
        ok(lv[k] == (bool(v) if k == 'canCancel' else v), 'leve %d %s' % (lv['id'], k))
    ok(abs(lv['expFactor'] - float(r['ExpFactor'])) < 1e-5, 'leve %d expFactor' % lv['id'])
    ok(lv['handler'] is not None and lv['handlerCandidates'] == [lv['handler']], 'leve %d single levemete handler' % lv['id'])
ok(all(lv['expReward'] == 0 for lv in doc['leves']), 'battle ExpReward all 0 (reward formula OPEN)')

# levemete ENpc -> handler and name, re-read one row at a time
for m in doc['levemetes']:
    b = m['enpcBaseId']
    e = S.read(Path(B.EXD), 'ENpcBase', Path(B.TOWN) / 'ENpcBase.yml', rows={b}, want={'ENpcData[%d]' % i for i in range(32)})[b]
    hs = [int(e['ENpcData[%d]' % i]) for i in range(32) if (int(e['ENpcData[%d]' % i] or 0) >> 16) == B.GLA_TYPE]
    ok(hs == m['handlers'], 'levemete %d handlers' % b)
    n = S.read(Path(B.EXD), 'ENpcResident', Path(B.TOWN) / 'ENpcResident.yml', rows={b})[b]['Singular']
    ok(n == m['name'] and n, 'levemete %d name verbatim' % b)
levels = S.read(Path(B.EXD), 'Level', Path(B.TOWN) / 'Level.yml', rows={lv['levelLevemete'] for lv in doc['leves']})
for lv in doc['leves']:
    lvl = levels[lv['levelLevemete']]
    ok(int(lvl['Object']) == lv['levemete'], 'leve %d Level.Object = levemete' % lv['id'])

gla = S.read(Path(B.EXD), 'GuildleveAssignment', Path(B.SCH) / 'GuildleveAssignment.yml')
for h, a in doc['assignments'].items():
    g = gla[int(h)]
    ok(a['type'] == g['Type'] and a['quest'] == [g['Quest[0]'], g['Quest[1]']], 'assignment %s' % h)
    ok(a['gateQuests'] and all(q > 65536 for q in a['gateQuests']), 'assignment %s has a real gate quest' % h)
ok(min(map(int, doc['assignments'])) == 393216 and max(map(int, doc['assignments'])) == 393252, 'handler range 393216..393252 (packet doc section 4)')

hp = S.read(Path(B.EXD), 'HowToPage', Path(B.SCH) / 'HowToPage.yml', rows={501})[501]['Text[0]']
ok('最多可以接受16個' in hp and doc['limits']['acceptedCap'] == 16, 'cap 16 from HowToPage 501')
ok('每經過12小時恢復3個' in hp, 'HowToPage 501 states +3 per 12 h')
lsd = S.read(Path(B.EXD), 'LeveSystemDefine', Path(B.SCH) / 'LeveSystemDefine.yml', rows={0, 1, 2, 3})
ok(doc['sequence'] == {lsd[i]['Unknown0']: lsd[i]['Unknown1'] for i in range(4)} == {'GL_SEQ_OFFER': 0, 'GL_SEQ_ACCEPTED': 1, 'GL_SEQ_RETRY': 3,
                                                                                     'GL_SEQ_FINISH': 255}, 'sequence values')
for key, text in doc['texts'].items():
    name, row = key.split(':')
    t = S.read(Path(B.EXD), name, Path(B.SCH) / (name + '.yml'), rows={int(row)})[int(row)]
    ok(text == (t['Text[0]'] if name == 'HowToPage' else t['Text']) and text, 'text %s verbatim' % key)
ok(doc['texts']['LogMessage:1375'] == '執行中的理符任務無法放棄。', 'running leve cannot be abandoned text')
cj = doc['classJobCategory']
ok(list(cj) == ['34'] and 'THM' in cj['34']['classJobs'] and 'BLM' in cj['34']['classJobs'] and 'CRP' not in cj['34']['classJobs'], 'category 34 = DoW/DoM')

# Codex clue rows (craft leves 21-23): values re-read; Codex filtered on GilReward > 0, which hides every 0/0 battle row
codex = os.path.join(B.REPO, 'work', 'codex', 'systems', 'solo-round1', 'leves', 'sample.json')
if os.path.exists(codex):
    cs = jload(codex)
    for ex in cs['examples']:
        r = leve[ex['id']]
        ok(all(ex[k] == (bool(r[k]) if k == 'CanCancel' else r[k]) for k in ('Name', 'ExpReward', 'GilReward', 'ClassJobLevel', 'AllowanceCost', 'CanCancel')),
           'codex sample row %d matches sheet' % ex['id'])
        ok(ex['id'] not in ids, 'codex sample row %d is not a battle leve' % ex['id'])
    ok(cs['totalRows'] == len(leve) - 1, 'codex totalRows = rows excluding row 0')

print('check_leve_journal: %d ok, %d failed' % (ok_n, bad_n))
sys.exit(1 if bad_n else 0)
