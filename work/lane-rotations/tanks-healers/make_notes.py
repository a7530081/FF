import json,collections,sys
d=json.load(open('stage1.json',encoding='utf-8'))
TIER={'tc-local-sheet':'T1 local sheet','official-tc':'T2 official (TC)','official-global':'T2 official (global)','huiji':'T3 community (灰機 Wiki)','community':'T3 community guide'}
L=["# Rotation research notes: tanks and healers (Lv1-100)","",
"Game version: TC client 2026.11.05 (7.3-era data). The local TC sheets (T1) decide which actions/levels exist; guides (T2/T3) only decide ordering and priorities. Machine data: rotations.json (built by build.py from data/jobs/rotations/*.json, work/job_rotations/jobdata, data/jobs/generated; ladders.py holds the role ladders).","",
"## How to read rotations.json","",
"- jobs.<KEY>: role, level_range, sources, open_questions, action_table (id -> name, level, quest_locked, gcd, cast/recast, MP, range, AoE shape, combo_from, potency_steps[{from,to,values}] parsed from TC ActionTransient text, hidden_followup flag, tooltip), upgrade_chains (trait ReplaceAction: base -> [{level, action_id}]), transforms (buttons that change while a status is up), policy[], per_level{1..100}, brackets_prose[].",
"- per_level[L] is the executable answer for level L: owned_action_ids (castable ids at L after upgrade chains), new_actions/new_traits at exactly L, st_priority (ordered; last entry is an unconditional or enemy-count-only GCD, synthetic_fallback marks a filler borrowed from an earlier bracket), st_priority_full_INF (burst, upkeep, resource, single-target merged, moving oGCDs dropped; heuristic, not source-ordered), aoe_priority + aoe_min_targets, opener, burst, resources{resource,upkeep,movement}, ladder{stance,pull,interrupt,stun,taunt,mit_light,party_mit,invuln,self_heal,single_*,aoe_*,regen,raise,cleanse,mp,burst_dps}, solo{structured thresholds, owned self_mitigation/invuln/self_heal/pull/burst ids, text}.",
"- Rules are {rule, action_id, name, condition (AND-joined), is_gcd, basis}. All action ids were resolved through the sheet upgrade chains at that level; a validation run over every job and level found no rule or ladder id that is not castable at its level and no level without a basic ST GCD (validate2.py).",
"- brackets_prose[] keeps the earlier lane's bracket text (when/note/arithmetic, role_rules enmity/mitigation/healing/mp/raise/cleanse prose rules, thresholds arithmetic) for reference; it is not level-resolved.",
"- Entries: GLA, MRD, CNJ are classes (Lv1-30); PLD, WAR, WHM are jobs entered at Lv30 (use the class entry below 30). DRK, GNB, SCH, SGE job entries start at Lv1 (TC sheet: these jobs are Lv1 starts in this client). AST starts at Lv30. ACN is excluded: in the TC sheet ACN is the Summoner class (carbuncle/gem kit with no Bio); Scholar is its own Lv1 job with its own Ruin/Bio ids (17869/17864).",
"- Condition vocabulary: conditionVocabulary in data/jobs/rotations/<job>.json. Additions (INF): self.hp.pct, enemies.attacking.me, under_attack, combat.imminent, ally.tank.hp.pct, party.members.hp.pct<=N count>=K, incoming.knockback, incoming.tankbuster, incoming.raidwide, incoming.lethal, gauge names as in each job. Several ladder conditions are free text (e.g. stacked, after Helios, heavy raid damage) and need an implementer decision.","",
"## Tiers","T1 = installed TC sheets; T2 = official job guides (TC page has no rotation, mechanics only); T3 = community guides (The Balance, Icy Veins, Gamer Escape, 灰機 Wiki etc.).","",
"## Sources per job (retrieved 2026-12-04 by the earlier research lane; fetchStatus as recorded)",""]
for k,j in d['jobs'].items():
    c=collections.Counter(); 
    for b in j['brackets']:
        secs=[b['st_priority'],b['aoe_priority'],b['opener'],b['burst']]+list(b['resources'].values())+[v for kk,v in b['role_rules'].items() if kk not in('ladder','policy')]
        for sec in secs:
            for r in sec: c[r['basis']]+=1
    L.append(f"### {k} ({j['names'].get('tc')} / {j['names'].get('en')}), role {j['role']}, Lv{j['level_range'][0]}-{j['level_range'][1]}, {len(j['brackets'])} brackets")
    L.append(f"Rule basis counts: {dict(c)}")
    L.append("")
    L.append("| id | source | tier | patch | fetch | url |"); L.append("|---|---|---|---|---|---|")
    for s in j['sources']:
        L.append(f"| {s['id']} | {s['name'][:70]} | {TIER.get(s['type'],s['type'])} | {s.get('patch','')} | {s.get('fetchStatus','')[:40]} | {s['url'][:110]} |")
    L.append("")
    L.append("Patch / disagreement notes: "+(j.get('patch_notes') or '').replace('\n',' '))
    L.append("")
    if j['open_questions']:
        L.append("Open questions:")
        for q in j['open_questions']: L.append(f"- {q if isinstance(q,str) else json.dumps(q,ensure_ascii=False)}")
        L.append("")
L+=["## INF (extrapolated or added in this pass; not found in a 7.3 source)","",
"- 7.3 guidance: the global guides fetched were 7.4/7.5-era (The Balance Dec 2025) and levelling guides (Icy Veins / Balance) are Endwalker/Dawntrail 7.0-7.2 or older (Shadowbringers for GLA ffxivguild). All priorities were applied to the TC 7.3 kit; where a rule has basis inferred/recall it was derived from tooltips or general game knowledge.",
"- st_priority_full_INF: merge order burst, upkeep, resource, movement, single-target is a heuristic (INF); the researched single-target list order is authoritative inside itself.",
"- role_rules.ladder categories, their HP thresholds and the policy[] texts (trash vs tankbuster, heal priority, AoE heal at 3+ below 70%) are INF defaults assembled from role knowledge; action ids and levels are T1. Heal thresholds, MP thresholds, Lucid at 70% are tunables.",
"- per_level.solo (thresholds + owned ids) is INF (no guide covers at-level solo field fights): DPS-first healers, mitigation at HP<50%, invulnerability at HP<20%, burst only on targets with 10 s+ TTK.",
"- aoe_min_targets: sheet/potency arithmetic where the earlier lane recorded it; otherwise the minimum enemies.near.target count in the AoE rules (aoe_min_targets_source says which). Healer AoE damage thresholds (WHM Holy 3, etc.) are INF.",
"- Level resolution: rules written by the earlier lane for coarse brackets reference the bracket's final upgraded action; stage 2 maps each id to the highest chain member owned at that level (e.g. 王權劍 3539 -> 戰女神之怒 21 below Lv60) and drops rules whose action or referenced cooldown is not owned. Separate action lines that are not trait chains (Stone/Broil/Malefic/Dosis tiers) are covered by the earlier bracket split plus a synthetic_fallback filler (INF) for the levels between a tier's bracket start and its unlock.",
"- Transform buttons (WAR 狂魂/混沌旋風/盡毀/原初的怒震, AST cards, SCH Lv100 顯靈之章/降臨之章, WHM bell follow-up): rules use the base button id; transforms[] lists the variant id and status (INF) that the executor should cast instead. PLD/GNB/DRK/SGE rules already use the real follow-up ids.",
"- Potency: parsed from the sheet text per level range (potency_steps); one damage/heal action (AST 小宇宙 25875) has no parsed number. No new web cross-check of potencies was done in this pass; earlier lane notes (patch_notes) record the disagreements found then (e.g. PLD Cover range 20 m vs 10 y, Reprisal duration text).",
"- Data caveat: work/job_rotations/jobdata marks charge-based GCDs (GNB 烈牙/倍攻, SGE 發炎, 魂靈風息, AST 大宇宙, ACN 乙太蓄能) as oGCD because they use cooldown group != 58 with an additional group 58; rotations.json uses the generated sheet flag (gcd or additionalCooldownGroup==58). Hidden follow-up actions (combo continuations, Eukrasian variants, Reign/Fated chains) come from data/jobs/generated and are marked hidden_followup.",
"- Combo/proc window lengths are not in the local sheets (server behaviour); use 30 s for combos as in the live game (INF).",
"- Not re-verified this pass: no new web fetches were made in this lane; web sources are those recorded by the earlier lane with fetchStatus above. Do a 7.3 re-check when the T3 pages for the Dawntrail 7.3 patch are available.",""]
open('notes.md','w',encoding='utf-8').write("\n".join(L))
