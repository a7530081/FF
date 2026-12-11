import json,collections,sys
d=json.load(open('rotations.json',encoding='utf-8'))
TIER={'tc-local-sheet':'T1 local sheet','official-tc':'T2 official (TC)','official-global':'T2 official (global)','huiji':'T3 community wiki (huiji)','community':'T3 community guide'}
L=[]
L.append('# Physical DPS rotations: sources, extrapolations and caveats\n')
L.append('Lane: physical-dps (MNK/PGL, DRG/LNC, NIN/ROG, SAM, RPR, VPR, BRD/ARC, MCH, DNC). Client data: TC 2026.11.05 (7.3 era). Output: `rotations.json` (built by `build_rotations.py` from existing T1 data in `data/jobs/generated/<job>/` and the prior research files `data/jobs/rotations/<job>.json`; `make_notes.py` produced this file).\n')
L.append('## Method and what is new vs inherited\n')
L.append('- INHERITED: all rule content (priorities, thresholds, sources, patch notes) comes from the 2026-12-05 research pass (`data/jobs/rotations/*.json`, `docs/job-rotations.md`). No new web fetches were made in this run; every URL below was fetched in that pass (fetchStatus recorded per source). Nothing here was played or run in the client.')
L.append('- NEW in this lane: (1) coarse brackets re-split at every level where the kit changes (action unlock, potency/trait step, trait replacement), e.g. MNK 39 brackets, instead of 14; (2) each bracket carries the owned actions from the T1 sheet (Action id, TC name, unlock level, quest lock + quest id/name, category, GCD flag, cast, recast, charges, range, AoE shape and radius, potency at that level decoded from the ActionTransient text); (3) rules filtered by ownership at the bracket level (unowned or not-yet-unlocked actions removed, trait-replaced ids remapped, e.g. 62->25767 at Lv82, 53->36945 at Lv92, 2866->7411 for MCH; every removal/remap listed in `validation_issues` per job); (4) flattened to `{action_id, condition}` where `condition` is the engine vocabulary (conditions ANDed with `&&`), plus `status_ids` resolved from the Status sheet; entries with the same `rule_id` are alternatives (first usable wins); NIN ninjutsu entries carry `mudra_sequence`; (5) explicit solo vs party role-action thresholds (INF), `solo_notes`, `party_burst_note`.')
L.append('- Quest locks: actions with `quest_locked:true` need the listed job quest (`quest.id`); runtime must skip unowned actions and fall through. Priorities assume this fall-through.')
L.append('- Jobs with no base class start at their ClassJob starting level: MCH 30, SAM 50, DNC 60, RPR 70, VPR 80 (T1 `generated/index.json`). Levels below are not emitted (the source files carry level-sync-only brackets).')
L.append('- Not covered: limit breaks (excluded from owned lists); pets/summons AI (MCH Automaton Queen, NIN Bunshin shadows) beyond the cast decision; real-play verification; ranged DPS auto-attack/ammo behaviour.\n')
L.append('## Bracket counts\n')
L.append('| Job | start | brackets (all) | brackets Lv<=50 | validation_issues | notes |\n|---|---|---|---|---|---|')
for j,v in d['jobs'].items():
    n50=sum(1 for b in v['brackets'] if b['level_min']<=50)
    L.append('| %s | %d | %d | %d | %d | %s |'%(j,v['start_level'],len(v['brackets']),n50,len(v['validation_issues']),'no Lv<=50 bracket (starts above 50)' if n50==0 else ''))
L.append('')
L.append('## Rule basis counts (all brackets, entries)\n')
for j,v in d['jobs'].items():
    c=collections.Counter()
    for b in v['brackets']:
        for k in ('st_priority','aoe_priority','burst'):
            for e in b[k]: c[e['basis']]+=1
        for k in ('rules','upkeep'):
            for e in b['resources'][k]: c[e['basis']]+=1
    L.append('- %s: %s'%(j,dict(c)))
L.append('')
L.append('`recall` = general knowledge, unverified; `inferred` = derived from TC tooltip arithmetic; `sourced` = backed by a fetched guide. All `recall` entries and all role-action thresholds are INF for acceptance purposes.\n')
L.append('## Global extrapolations (INF)\n')
for t in [
 'Role-action triggers (Second Wind, Bloodbath, Leg Sweep, Feint, Arm\'s Length, True North, Head/Leg/Foot Graze, Peloton) carried `recall` placeholders in the source files; the solo/party conditions in `role_rules` are chosen in this lane (INF). No source gives thresholds.',
 'Solo-field variant (`solo_notes`): written in this lane. Rule: the monster faces the player when fighting alone, so rear/flank positionals are unreachable; the action choice is kept (gauge/combo state decides) and the potency bonus is lost; True North is only spent on boss-class targets with long ttk. Buff/party-window alignment is replaced by "on cooldown if target.ttk>=N". INF; no guide covers solo field play.',
 'Weave limit: max 2 oGCDs per GCD and animation lock 0.6 s are project/common conventions (docs/auto-rotation-design.md); not read from the sheet. INF.',
 'Every `target.ttk>=...` threshold and `aoe_min_targets` where the source gave only a derived number is arithmetic from the T1 potencies, not a guide figure (see `aoe_threshold_arithmetic`).',
 'Fine brackets inherit the rule set of the coarse source bracket that contains them. Where a coarse bracket cites an action that unlocks later than the fine bracket start, the entry is dropped (listed in `validation_issues`); the remaining list is not a re-researched optimum for that exact level.',
 '`aoe_min_targets` null: no AoE rule survives at that level (usually before the first AoE GCD, or the source carries none). No bracket was flagged as owning an AoE GCD without an AoE rule at the time of writing (check the `flags` field).',
]: L.append('- '+t)
L.append('')
L.append('## Patch / version caveats\n')
L.append('Guides retrieved are mostly 7.4/7.5-era (The Balance, global official guide) while the installed TC data is 7.3 era; the TC sheet decides which actions and levels exist and what potencies are. Where they differ it is recorded per job below.\n')
for j,v in d['jobs'].items():
    L.append('## %s (%s / %s)\n'%(j,v['name_tc'],v['name_en']))
    L.append('Class: %s. Start level %d. Job quest id: %s. Source files: %s.\n'%(v['class'] or 'none',v['start_level'],v['job_quest_id'],', '.join(v['source_files'])))
    L.append('### Sources\n')
    L.append('| id | tier | name | URL | patch | fetchStatus |\n|---|---|---|---|---|---|')
    for s in v['sources']:
        url=(s['url'] or '').replace('|','/')
        if url.startswith('local:'): url='local sheets (TC named_tables)'
        L.append('| %s%s | %s | %s | %s | %s | %s |'%(s['id'],' (%s)'%s['of'] if s.get('of') else '',TIER.get(s['type'],s['type']),(s['name'] or '').replace('|','/'),url,s['patch'],(s['fetchStatus'] or '').replace('|','/')))
    L.append('')
    L.append('### Patch notes and disagreements (inherited)\n')
    L.append((v['patch_notes'] or 'none recorded')+'\n')
    L.append('### Open questions (inherited)\n')
    for q in v['open_questions'] or []: L.append('- '+q)
    L.append('')
    iss=v['validation_issues']
    L.append('### Ownership corrections applied (%d)\n'%len(iss))
    c=collections.Counter(i['issue'] for i in iss)
    for k,n in sorted(c.items(),key=lambda x:-x[1])[:25]: L.append('- %s (x%d)'%(k,n))
    if len(c)>25: L.append('- ... %d more distinct entries in rotations.json validation_issues'%(len(c)-25))
    L.append('')
open('notes.md','w',encoding='utf-8').write('\n'.join(L))
print(len(L))
