# Cross-checks the hand-entered ids / levels / quests / names in data/gauge-rules.json against the generated TC data
# (data/jobs/generated/<job>/{actions,traits}.json). Prints every mismatch and writes data/gauge-rules-check.txt.
# usage: python -I -B check_gauge_rules.py
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
GEN = os.path.join(HERE, '..', '..', '..', 'data', 'jobs', 'generated')
RULES = os.path.join(HERE, '..', 'data', 'gauge-rules.json')
OUT = os.path.join(HERE, '..', 'data', 'gauge-rules-check.txt')
FOLDERS = {'THM/BLM': ['thm', 'blm'], 'GLA/PLD': ['gla', 'pld'], 'MRD/WAR': ['mrd', 'war'], 'CNJ/WHM': ['cnj', 'whm'],
           'PGL/MNK': ['pgl', 'mnk'], 'LNC/DRG': ['lnc', 'drg'], 'ARC/BRD': ['arc', 'brd'], 'ROG/NIN': ['rog', 'nin'],
           'ACN/SMN': ['acn', 'smn'], 'SCH': ['acn', 'sch']}


def load(group):
    acts, trs = {}, {}
    for f in FOLDERS[group]:
        for a in json.load(open(os.path.join(GEN, f, 'actions.json'), encoding='utf-8'))['actions']:
            acts.setdefault(a['id'], a)
        for t in json.load(open(os.path.join(GEN, f, 'traits.json'), encoding='utf-8'))['traits']:
            trs.setdefault(t['id'], t)
    return acts, trs


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    rules = json.load(open(RULES, encoding='utf-8'))
    lines, ok, bad, later = [], 0, 0, []
    for group, job in rules['jobs'].items():
        acts, trs = load(group)
        for el in job['elements']:
            u = el['unlock']
            if 'trait' in u:
                t = trs.get(u['trait'])
                if not t:
                    lines.append(f'{group} {el["id"]}: trait {u["trait"]} NOT FOUND'); bad += 1
                else:
                    s = t['sheet']
                    msg = []
                    if s.get('level') != u['level']: msg.append(f'level sheet={s.get("level")} json={u["level"]}')
                    if 'quest' in u and (s.get('quest') or {}).get('id') != u['quest']: msg.append(f'quest sheet={s.get("quest")} json={u["quest"]}')
                    if msg: lines.append(f'{group} {el["id"]}: trait {u["trait"]} {t["name"]}: ' + '; '.join(msg)); bad += 1
                    else: ok += 1
            if 'action' in u:
                a = acts.get(u['action'])
                if not a:
                    lines.append(f'{group} {el["id"]}: unlock action {u["action"]} NOT FOUND'); bad += 1
                else:
                    lv = a['sheet'].get('unlockLevel')
                    if lv != u['level']: lines.append(f'{group} {el["id"]}: unlock action {u["action"]} {a["name"]} level sheet={lv} json={u["level"]}'); bad += 1
                    else: ok += 1
                    if 'quest' in u and (a['sheet'].get('unlockQuest') or {}).get('id') != u['quest']:
                        lines.append(f'{group} {el["id"]}: unlock action {u["action"]} quest sheet={a["sheet"].get("unlockQuest")} json={u["quest"]}'); bad += 1
            for kind in ('gains', 'costs'):
                for g in el[kind]:
                    if g['action'] is None:
                        continue
                    a = acts.get(g['action'])
                    if not a:
                        lines.append(f'{group} {el["id"]} {kind}: action {g["action"]} {g["name"]} NOT FOUND in {FOLDERS[group]}'); bad += 1; continue
                    msg = []
                    if a['name'] != g['name']: msg.append(f'name sheet={a["name"]} json={g["name"]}')
                    lv = a['sheet'].get('unlockLevel')
                    if g['fromLevel'] is not None and lv is not None and g['fromLevel'] < lv: msg.append(f'level sheet={lv} > json={g["fromLevel"]} (effect before unlock)')
                    elif g['fromLevel'] is not None and lv != g['fromLevel']: later.append(f'{group} {el["id"]} {kind}: {g["action"]} {a["name"]} unlock Lv{lv}, gauge effect from Lv{g["fromLevel"]} (trait-gated, T1 text)')
                    if msg: lines.append(f'{group} {el["id"]} {kind}: action {g["action"]}: ' + '; '.join(msg)); bad += 1
                    else: ok += 1
    lines.append(f'== ok {ok}, mismatches {bad}'); lines += ['-- informational: effect level later than action unlock'] + later
    open(OUT, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
