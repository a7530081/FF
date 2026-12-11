"""Second pass after review (2026-12-08): tier corrections and static rip-ref result. Run after lb_research_finalize.py. Idempotent."""
import json
B = 'D:/Download/remake/work/lane-rotations/derive/lb-pets/'
d = json.load(open(B + 'limit-breaks.json', encoding='utf-8'))
ar = d['availability_rule']
ar['summary'] = ('T1: the gauge is shared by the party and builds once the party has 4+ members (HowToPage 240-243); bar count depends on party size and on trash vs boss. '
                 '"Duties only" is NOT confirmed for retail by any local or web source: it is a PROJECT RULE (owner, 2026-12-08). The client shows whatever the server sends (ActorControl 505).')
for pc in ar['perContent']:
    if pc['content'].startswith('open world'):
        pc['rule'] = 'Project rule: no gauge in the field. Retail field behaviour unconfirmed.'
        pc['retailConfirmed'] = False
        pc['evidence'].append(dict(tier='T3-search', source='web search 2026-12-08 (consolegameswiki, gamerescape, forum.square-enix.com results)', result='No source describes the gauge in open-world hunts or FATEs; one forum report (alliance party, San d\'Oria) is user anecdote only. Unresolved.'))
        for e in pc['evidence']:
            if e['tier'] == 'OWNER': e['note'] = 'owner decision for this project, not evidence of retail behaviour'
    if pc['content'].startswith('Trust'):
        pc['gauge'] = 'INF True'
        pc['evidence'] = [
            dict(tier='T1', source='Action rows exist: ActionCategory 9, PrimaryCostType 14, PrimaryCostValue 1/2/3, not IsPlayerAction, not IsPvP (npcLimitBreakRows_T1).'),
            dict(tier='INF', source='Reading cost type 14 + value as NPC LB level is inferred from the values; build_lb.py uses cost type 14 for PvP rows too, so the type alone means "non-party gauge", not "NPC".'),
            dict(tier='INF', source='Linking 28329 赤紅諾言 to Alisaie (Vermilion Pledge, line) rests on the EN-TC name and the line shape; no local NPC-to-action link was read.'),
            dict(tier='T3', source='https://ffxiv.consolegameswiki.com/wiki/Trust', quote='Alisaie will use the Limit Break as soon as it is available.'),
            dict(tier='T3', source='https://ffxiv.consolegameswiki.com/wiki/Duty_Support', quote='Never uses Limit Break if the player is a DPS.'),
            dict(tier='INF', source='The player can use the shared gauge in Trust/Duty Support (implied by the Minfilia rule only).')]
pcs = ar['perContentColumnSearch_T1']
pcs['result'] = 'No client sheet column that switches or sizes the LB gauge per duty was found (T1 negative search).'
pcs['clientSideWriters_T1static'] = ('Rip-relative scan of the controller global (RVA 0x29507c0..0x29507cf, work/original-client-study/e3_riprefs.py): the only SetValues call site is the ActorControl 505 handler (0xa7a84f). '
    'Readers: functions 0x899f80, 0x89af80, 0x89ba60, 0x89d640, 0x8a0f20, 0x8a4330, 0x8a4de2 read CurrentUnits/BarUnits (INF: action usability checks, so the client likely greys LB from the gauge); 0xe2eb04 and 0xe3a5b5 read BarCount/units/+0xF (INF: HUD); 0x19142b4 lea (INF: init). '
    'Indirect writes through pointers are not excluded. => INF: the gauge state is server-driven.')
# gaugeRules correction
for g in d['gaugeRules']:
    if g['id'] == 'solo-field':
        g['correction_2026_12_08'] = 'Over-stated. The source supports "no LB solo" (party of 4+ needed) but says nothing about a 4+ party in the field. Retail field behaviour is unconfirmed; "no field LB" is the project rule (owner).'
# tank statuses
d['statusRows_T1'] = {'candidates_INF': {'194': '銅牆鐵盾', '195': '堅守要塞', '196': '終極堡壘', '863': '原初大地', '864': '暗黑之力 (906 has the same name: a DRK job buff, not LB)', '1931': '靈魂之青'},
    'note': 'NAME MATCH ONLY (INF). Action.StatusGainSelf and ActionProcStatus are 0 for 197,198,199,4240,4241,17105 (T1), so no sheet link from the LB action to a Status row. Status Column3 = -10/-20/-50/-50/-50/-50 vs tooltip -20%/-40%/-80%: unexplained. Unresolved: which status id the server must apply.'}
cr = d['client_requirements']
cr['presentation']['packets'][3] = 'Tank LB: apply a party damage-reduction status. The ids are UNRESOLVED: name-matched candidates 194/195/196/863/864/1931 (INF, see statusRows_T1). Healer LB3: HP updates plus the existing raise path (ActorControl 81/200 in docs/original-client-features.md).'
cr['gauge']['p5_note'] = ('The handler reads the IsPvP byte from frame slot rbp+0x1200, next to rbp+0x1208, which the ACS 700 handler reads as p6 (sequence). docs/original-client-e3.md: p5/p6 exist only in ActorControlSelf 522. '
    'INF: that byte is p5, so IsPvP can be set only through ACS 522, and ACS 522 is the expected carrier of 505.')
cr['gauge']['evidence_tier'] = 'T1-static (exe disassembly + rip-ref scan); naming of fields T3 (FFXIVClientStructs); not tested live'
# open fields
missing_lock = [r['id'] for r in d['rows'] if not r['animationLockSec']['value']]
missing_eff = [r['id'] for r in d['rows'] if not r['effect']['values']]
rel_only = [r['id'] for r in d['rows'] if r['effect']['tier'] != 'T1 ActionTransient' and set(r['effect']['values']) <= {'rel', 'rangeM', 'note', 'radiusM'}]
d['rowsOpenFields'] = dict(animationLockUnknown=missing_lock, effectValuesMissing=missing_eff, effectRelativeOnly=rel_only,
    note='Animation lock is not in any local sheet. Effect values for empty tooltips come only from the wiki, and some rows have only a relative multiplier.')
d['presentationExceptions_T1'] = dict(
    sharedStartTimeline={'lbk_tank_start': [197, 198, 199, 4240, 4241, 17105], 'lbk_melee_start': [200, 201], 'lbk_caster_start': [203, 204, 205], 'lbk_healer_start': [206, 207, 208], 'lbk_range_start': [4238, 4239]},
    genericExecutionForJobLB3={'199 PLD': 'lbk_tank_lv3', '205 BLM/THM': 'lbk_caster_lv3', '202 MNK': 'lbk_melee_lv3 (own start lbk_finalheaven_start)'},
    note='WAR/DRK/GNB LB3 share lbk_tank_start; only their execution and hit timelines are job-specific.')
json.dump(d, open(B + 'limit-breaks.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('lock unknown', missing_lock); print('no effect', missing_eff); print('relative only', rel_only)
