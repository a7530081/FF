"""E25-D task 2: install the bindings decided by kill_evidence.py into data/original-client/quests/kill-bindings.json (append only; the 98 E25-C
rows stay byte-equal as JSON objects) and write data/original-client/quests/kill-bindings-e25d.json (the E25-D rows alone).  Idempotent: rows
already added by E25-D are replaced, never duplicated.  NOTE: re-running work/e25c/tools/kill_bindings.py rewrites kill-bindings.json without
these rows; run this tool again afterwards.  Atomic writes (temp + rename).  Display names = TC BNpcName column 0 (taken from the evidence
file, which read it from the sheet; check_e25c_names.py re-checks)."""
import json, os, sys
ROOT = 'D:/Download/remake'
Q = ROOT + '/data/original-client/quests/'
ev = json.load(open(ROOT + '/work/e25d/out/kill-evidence.json', encoding='utf-8'))
kb = json.load(open(Q + 'kill-bindings.json', encoding='utf-8'))
old = [b for b in kb['bindings'] if b.get('addedBy') != 'E25-D']
have = {(b['questId'], b['seq'], b['bnpcBaseId']) for b in old}
new = []
for o in ev['rows']:
    if o['decision'] not in ('bind', 'bind-sole'):
        continue
    key = (o['questId'], o['seq'], o['bnpcBaseId'])
    if key in have or key in {(b['questId'], b['seq'], b['bnpcBaseId']) for b in new}:
        continue
    n = str(o['bnpcNameId'])
    chain = [o['why']]
    if o['E2_sapphire'].get(n):
        chain.append('corroborated: Sapphire 3.3 ' + o['E2_sapphire'][n] + ' (reference)')
    if o['E3_garlandZone'].get(n):
        chain.append('corroborated: Garland zone %s = step territory PlaceName' % o['E3_garlandZone'][n]['zones'])
    new.append(dict(questId=o['questId'], seq=o['seq'], bnpcBaseId=o['bnpcBaseId'], layoutLevelRow=o['layoutLevelRow'], bnpcNameId=o['bnpcNameId'],
                    name=o['name'], territories=o['territories'], evidence='; '.join(chain),
                    tier=('T1 local (TC quest text %s, step-scoped) + pairing' % o['textSheet']) if o['decision'] == 'bind' else 'T3 community (Garland sole BNpcBase pairing; hold-out %s), INFERRED' % ev['soleHoldout']['counts'],
                    rule='IC-E25D-KILL-1', label='MEASURED-static text match' if o['decision'] == 'bind' else 'INFERRED', addedBy='E25-D'))
kb['bindings'] = old + new
kb['e25d'] = dict(note='rows with addedBy=E25-D come from work/e25d/tools/kill_evidence.py + apply_kill_bindings.py (rule IC-E25D-KILL-1); re-run apply_kill_bindings.py after kill_bindings.py',
                  added=len(new))


def dump(doc, path):
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


dump(kb, Q + 'kill-bindings.json')
dump(dict(schema='e25d-kill-bindings/1', generatedBy='work/e25d/tools/apply_kill_bindings.py', rule='IC-E25D-KILL-1 (see work/e25d/tools/kill_evidence.py)',
          soleHoldout=ev['soleHoldout'], bindings=new), Q + 'kill-bindings-e25d.json')
print('E25-C rows kept', len(old), 'E25-D rows', len(new), 'by tier', {t: sum(1 for b in new if b['tier'].startswith(t)) for t in ('T1', 'T3')})
