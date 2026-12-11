# -*- coding: utf-8 -*-
"""Build rotations.json for the caster group from the already-generated TC sheet extracts
(data/jobs/generated/<job>/{actions,traits}.json, produced from the installed TC 7.3 client sheets)
plus the hand-authored rule tables in rules_*.py. Run: python -B build.py
"""
import json, re, sys, hashlib, importlib
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
HERE = Path(__file__).parent
GEN = Path('D:/Download/remake/data/jobs/generated')

CAST_SHAPE = {1: 'single', 2: 'circle_on_target', 3: 'cone_or_self_circle', 4: 'line', 7: 'ground_circle', 8: 'ground_rect', 10: 'donut'}
COST_TYPE = {1: 'HP', 2: 'HP_all?', 3: 'MP', 4: 'MP_all(min value*100)', 10: 'status_consumed(value=statusId)', 23: 'polyglot',
             30: 'aetherflow', 43: 'RDM_mana_each(black,white)', 71: 'SMN_attunement_slot', 72: 'SMN_ruby', 73: 'SMN_topaz', 74: 'SMN_emerald',
             76: 'paradox_crystal', 78: 'RDM_mana_stack', 91: 'PCT_palette', 92: 'PCT_white_black_paint', 94: 'PCT_creature_canvas', 95: 'PCT_portrait',
             96: 'PCT_color_cost(MP-like)', 98: 'astral_soul'}

def load(job):
    a = json.load(open(GEN / job / 'actions.json', encoding='utf8'))['actions']
    t = json.load(open(GEN / job / 'traits.json', encoding='utf8'))['traits']
    return a, t

def action_row(a):
    s = a['sheet']; pc = s['primaryCost']
    cost = None
    if pc:
        ty, v = pc['type'], pc['value']
        cost = {'type': ty, 'type_name': COST_TYPE.get(ty, 'unresolved'), 'value': v}
        if ty == 3: cost['mp'] = v * 100
        if ty == 4: cost['mp_min'] = v * 100
    pots = [[b['fromLevel'], b['toLevel'], b['values'].get('potency', {}).get('value')] for b in a['parsed']['levelBrackets']]
    return dict(id=a['id'], name=a['name'], level=s['unlockLevel'], quest_locked=bool(s.get('unlockQuest')),
                unlock_quest=(s.get('unlockQuest') or {}).get('name') if s.get('unlockQuest') else None,
                gcd=bool(s['gcd']), cast=s['castSeconds'], recast=s['recastSeconds'], cost=cost, range_m=s['rangeMeters'],
                effect_range_m=s['effectRangeMeters'], shape=CAST_SHAPE.get(s['castType'], 'castType%s' % s['castType']),
                category=a['sheet']['actionCategory']['name'], role_action=a['flags']['roleAction'], potency_by_level=pots,
                text=[[b['fromLevel'], b['toLevel'], b['text'].replace('\n', ' | ')] for b in a['parsed']['levelBrackets']])

def collect(jobs):
    acts, traits = {}, {}
    for j in jobs:
        a, t = load(j)
        for x in a:
            if x['sheet']['unlockLevel'] == 0 or x['flags'].get('limitBreakTier'): continue
            acts[x['id']] = action_row(x)
        for x in t:
            traits[x['id']] = dict(id=x['id'], name=x['name'], level=x['sheet']['level'], text=x['description'].replace('\n', ' | '))
    return acts, traits

ATOM = re.compile(r'^(!)?(true|moving|no_instant|in_combat|boss|burst|can_weave|will_hardcast|in_ley_circle|can_cast_in_circle|needs_gap_close|'
                  r'self\.casting_hard|incoming\.knockback|ley_circle\.out_of_position|target\.casting_big_magic|target\.casting|'
                  r'in_melee|in_range_25|quest_done:\d+|spell_equipped:\d+|target_level<=self_level|canvas_empty:[a-z]+|canvas_painted:[a-z]+|in_combo|demi_next:[a-z_]+|lower_mana:(black|white)|lower_gauge:[A-Za-z_]+|buff:[a-z_0-9]+(<=\d+)?|dot_remaining:[a-z_0-9]+<=\d+|cd_ready:\d+|afford:[a-z_0-9]+|last_gcd:\d+|charges:\d+[<>=]+\d+|'
                  r'gauge:[A-Za-z_]+(>=|<=|==|<|>)([0-9]+|poly_cap|cap)|mp(>=|<=|<|>)\d+|ttk>=\d+|targets>=\d+|hp_pct(<=|>=)\d+|combo:\d+|enemies_near_5>=\d+|ally_hp_pct<=\d+|moving)$')

def check_cond(c):
    c = c.strip()
    if c == 'true': return True
    # allow '|' only inside parentheses groups written as "(a | b)" and top-level "a | b" for readability; split both
    flat = c.replace('(', ' ').replace(')', ' ')
    for part in re.split(r'\s*[&|]\s*', flat):
        part = part.strip()
        if part and not ATOM.match(part): return part
    return True

def prio(rule):
    if rule['c'] == 'true': return 90
    return rule.get('p', 50)

def build_job(cfg, mod, all_acts, all_traits):
    lo0, hi0 = cfg['range']
    rules = [dict(x) for x in mod.R]
    extras = [x for x in getattr(mod, 'X', []) if cfg['key'] in x[0]]
    # cut points
    cuts = {lo0, hi0 + 1}
    for a in all_acts.values():
        if lo0 <= a['level'] <= hi0: cuts.add(a['level'])
        for b in a['potency_by_level']:
            if lo0 < b[0] <= hi0: cuts.add(b[0])
    for t in all_traits.values():
        if lo0 <= t['level'] <= hi0: cuts.add(t['level'])
    for r in rules:
        for v in (r['lo'], r['hi'] + 1):
            if lo0 < v <= hi0: cuts.add(v)
    for x in extras:
        for v in (x[1], x[2] + 1):
            if lo0 < v <= hi0: cuts.add(v)
    cuts = sorted(c for c in cuts if lo0 <= c <= hi0 + 1)
    brackets, rule_sets = [], {}
    problems = []
    for lo, nxt in zip(cuts, cuts[1:]):
        hi = nxt - 1
        owned = sorted(a['id'] for a in all_acts.values() if a['level'] <= lo)
        owned_set = set(owned)
        sel = [r for r in rules if r['lo'] <= lo and hi <= r['hi']]
        sets = {}
        for lst in ('st', 'aoe', 'og', 'move', 'open', 'burst'):
            items = sorted([r for r in sel if r['l'] == lst], key=prio)
            out = []
            for r in items:
                # skip entries whose action is not owned at this bracket (validator-friendly): record problem if rule claims range
                if r['id'] not in owned_set:
                    problems.append('%s %s-%s: rule %s id %s not owned' % (cfg['key'], lo, hi, lst, r['id']))
                    continue
                bad = check_cond(r['c'])
                if bad is not True: problems.append('%s cond atom "%s" in id %s' % (cfg['key'], bad, r['id']))
                lab = r['lab']
                if lab != 'INF' and 'INF' not in lab and re.search(r'ttk>=|gauge:ATTUNE|in_combat|canvas_|demi_next|hp_pct|ally_hp|mp<|target_level|spell_equipped|can_weave', r['c']):
                    lab += '+INF(gate)'
                out.append(dict(action_id=r['id'], name=all_acts[r['id']]['name'], condition=r['c'], label=lab, note=r['n']))
            sets[lst] = out
        # every st/aoe list should end with unconditional fallback when non-empty
        for lst in ('st', 'aoe'):
            if sets[lst] and sets[lst][-1]['condition'] != 'true':
                problems.append('%s %s-%s %s has no unconditional fallback' % (cfg['key'], lo, hi, lst))
        ex = {'resources': {}, 'role_rules': [], 'solo_notes': [], 'party_notes': [], 'cycle': [], 'aoe_min_targets': None, 'aoe_arithmetic': [], 'kit_notes': []}
        for (keys, xl, xh, k, v) in extras:
            if xl <= lo and hi <= xh:
                if isinstance(ex.get(k), dict): ex[k].update(v)
                elif isinstance(ex.get(k), list): ex[k].extend(v if isinstance(v, list) else [v])
                else: ex[k] = v
        rs = dict(st_priority=sets['st'], aoe_priority=sets['aoe'], ogcd_priority=sets['og'], movement=sets['move'], opener=sets['open'], burst=sets['burst'],
                  aoe_min_targets=ex.pop('aoe_min_targets'), cycle=ex.pop('cycle'))
        h = 'rs' + hashlib.sha1(json.dumps(rs, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:8]
        rule_sets[h] = rs
        new_acts = sorted(a['id'] for a in all_acts.values() if a['level'] == lo)
        new_traits = [t for t in all_traits.values() if t['level'] == lo]
        pot_changes = []
        for a in all_acts.values():
            if a['level'] < lo:
                for b in a['potency_by_level']:
                    if b[0] == lo and b[2] is not None:
                        prev = [c for c in a['potency_by_level'] if c[1] == lo - 1]
                        if prev and prev[0][2] != b[2]: pot_changes.append(dict(action_id=a['id'], name=a['name'], potency=b[2], was=prev[0][2]))
        brackets.append(dict(level_min=lo, level_max=hi, sync_only=(lo < cfg.get('startable_from', lo0)), new_action_ids=new_acts,
                             new_traits=[dict(id=t['id'], name=t['name'], text=t['text'][:300]) for t in new_traits],
                             potency_changes=pot_changes, owned_action_ids=owned, rule_set=h,
                             resources=ex['resources'], role_rules=ex['role_rules'], solo_notes=ex['solo_notes'], party_notes=ex['party_notes'],
                             aoe_arithmetic=ex['aoe_arithmetic'], kit_notes=ex['kit_notes']))
    return dict(key=cfg['key'], name_tc=cfg['tc'], name_en=cfg['en'], class_job_id=cfg['id'], level_range=[lo0, hi0], startable=cfg.get('startable', True),
                start_note=cfg.get('start_note'), startable_from_level=cfg.get('startable_from', lo0), brackets=brackets, rule_sets=rule_sets), problems

def post_quest(job, acts, fb, problems):
    # every entry whose action is quest-locked gets an explicit fallback; missing fallback is a problem unless the entry is optional (an oGCD)
    for hh, rs in job['rule_sets'].items():
        for k in ('st_priority', 'aoe_priority', 'ogcd_priority', 'movement', 'opener', 'burst'):
            for e in rs[k]:
                a = acts[e['action_id']]
                if a['quest_locked']:
                    f = fb.get(e['action_id'])
                    if f is None:
                        if k in ('st_priority', 'aoe_priority') and e['condition'] != 'true' and False: pass
                        e['fallback_if_quest_missing'] = 'skip entry (optional)' if k not in ('st_priority', 'aoe_priority') else 'none declared'
                        if k in ('st_priority', 'aoe_priority'): problems.append('%s quest-locked GCD %s (%s) has no FALLBACK' % (job['key'], e['action_id'], a['name']))
                    else:
                        e['fallback_if_quest_missing'] = dict(action_id=f[0], name=acts[f[0]]['name'] if f[0] else None, note=f[1])

TOKEN_RE = re.compile(r'(?:buff|gauge|dot_remaining|lower_mana):[A-Za-z_0-9]+')
def check_tokens(job, problems, tokmap):
    for hh, rs in job['rule_sets'].items():
        for k in ('st_priority', 'aoe_priority', 'ogcd_priority', 'movement', 'opener', 'burst'):
            for e in rs[k]:
                for t in TOKEN_RE.findall(e['condition']):
                    if t not in tokmap: problems.append('%s undeclared token %s (id %s)' % (job['key'], t, e['action_id']))

def main(selected):
    out = {'meta': {'schema': 'casters-rotations-v1', 'game_version': 'TC client 2026.11.05 (patch 7.3 data)', 'generated_by': 'work/lane-rotations/casters/build.py',
                    'condition_vocabulary': json.load(open(HERE / 'vocab.json', encoding='utf8')),
                    'labels': {'T1': 'derived from local TC sheet text', 'S:<id>': 'source id in notes.md', 'INF': 'extrapolated, see notes.md'}},
           'actions': {}, 'jobs': {}}
    import tokens
    tokmap = tokens.resolve(GEN)
    out['meta']['tokens'] = tokmap
    allp = []
    for key in selected:
        cfg = importlib.import_module('cfg_' + key).CFG
        mod = importlib.import_module(cfg['module'])
        for sub in cfg['subjobs']:
            acts, traits = collect(cfg['gen'])
            for ea in getattr(mod, 'EXTRA_ACTIONS', []): acts[ea['id']] = ea
            job, problems = build_job(sub, mod, acts, traits)
            out['jobs'][sub['key']] = job
            check_tokens(job, problems, tokmap)
            fb = getattr(mod, 'FALLBACK', {})
            post_quest(job, acts, fb, problems)
            if hasattr(mod, 'SOLO_TABLE'): out['meta'].setdefault('solo_table', {})['THM'] = dict(note='Lv1-5 THM at-level mob casts by weapon damage; inputs unverified, see notes.md', table=mod.SOLO_TABLE)
            out['actions'].setdefault(sub['key'], {k: v for k, v in acts.items()})
            allp += problems
    json.dump(out, open(HERE / 'rotations.json', 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    print('problems:', len(allp))
    for p in allp[:80]: print('  ', p)
    for k, j in out['jobs'].items():
        print(k, 'brackets', len(j['brackets']), 'rule_sets', len(j['rule_sets']))

if __name__ == '__main__':
    sys.path.insert(0, str(HERE))
    main(sys.argv[1:] or ['blm'])
