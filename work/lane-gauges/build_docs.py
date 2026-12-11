# lane-gauges: compose gauge-wire.md (generated part), gauge_wire.json and stages.json from the static-analysis outputs
# of s2..s25 (all in this folder) and the local TC sheets (read-only).
# Run: work/original-client-study/venv/Scripts/python.exe -I -B work/lane-gauges/build_docs.py
import sys, os, re, json
LG = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, LG)
from _sheets import sheet  # noqa: E402
sys.stdout.reconfigure(encoding='utf-8')

J = lambda n: json.load(open(os.path.join(LG, n), encoding='utf-8'))
TABLE, TRAITLISTS, TICKS, FILL, HELP = J('gauge_table.json'), J('gauge_traits.json'), J('ticks.json'), J('fillers.json'), J('helpers.json')
GATES, MANUAL, COSTFLOW, COSTCASES, COSTACT = J('gates.json'), J('jobhudmanual.json'), J('costflow.json'), J('costcases.json'), J('costtype_actions.json')
CJ, TR, AC, ST, TT, CCAT = sheet('ClassJob', False), sheet('Trait'), sheet('Action'), sheet('Status', False), sheet('TraitTransient'), sheet('ClassJobCategory')
ATR = sheet('ActionTransient', False)
CSDIR = os.path.join(LG, '..', 'world-evidence-pack', 'v2', 'research_completion', 'combat_stats', 'repositories', 'aers__FFXIVClientStructs',
                     'source', 'FFXIVClientStructs', 'FFXIV', 'Client')
CS_JG = os.path.join(CSDIR, 'Game', 'Gauge', 'JobGauges.cs')

ABBR = {cj: r['Column1'] for cj, r in CJ.rows.items()}
NAME = {cj: r['Column0'] for cj, r in CJ.rows.items()}
PARENT = {cj: r['Column9'] for cj, r in CJ.rows.items()}     # ClassJobParent (INFERRED column name; BLM 25 -> 7)
STARTLV = {cj: r['Column42'] for cj, r in CJ.rows.items()}   # StartingLevel (INFERRED column name; DRK 30, VPR 80)
UNLOCKQ = {cj: r['Column6'] for cj, r in CJ.rows.items()}    # job unlock quest (INFERRED column name; BLM 66609)
CAT_SET = {rid: {c['name'] for c in CCAT.columns if c['name'] in ABBR.values() and row.get(c['name'])} for rid, row in CCAT.rows.items()}
COMBAT = [cj for cj in range(1, 43) if not 8 <= cj <= 18]

# ---------------------------------------------------------------- MEASURED facts from the exe dumps (see gauge-wire.md text)
HUD_ALLOWED = lambda cj: cj in (1, 2, 3, 7) or (19 <= cj <= 42 and cj not in (29, 36))      # 0xef37c0
def hud_id(cj):                                                                               # 0xef9bf0 -> 0xe5720(id)
    if cj in (1, 2, 3, 7): return {1: 0x22a, 2: 0x22b, 3: 0x22c, 7: 0x22d}[cj]
    if not HUD_ALLOWED(cj): return None
    return cj + (0x21b if cj <= 28 else 0x21a if cj <= 36 else 0x219)
# registry order of "JobHud*" names at 0x103439.. (MEASURED order of rip refs; grouping per id INFERRED from the order)
HUD_NAMES = {0x22a: ['JobHudPLD0'], 0x22b: ['JobHudMNK1', 'JobHudMNK0'], 0x22c: ['JobHudWAR0'], 0x22d: ['JobHudBLM0'],
             0x22e: ['JobHudPLD0'], 0x22f: ['JobHudMNK1', 'JobHudMNK0'], 0x230: ['JobHudWAR0'], 0x231: ['JobHudDRG0'],
             0x232: ['JobHudBRD0'], 0x233: ['JobHudWHM0'], 0x234: ['JobHudBLM0', 'JobHudBLM1'], 0x235: ['JobHudSMN1', 'JobHudSMN0'],
             0x236: ['JobHudSMN1', 'JobHudSMN0'], 0x237: ['JobHudACN0', 'JobHudSCH0'], 0x238: ['JobHudNIN1v70', 'JobHudNIN0'],
             0x239: ['JobHudMCH0'], 0x23a: ['JobHudDRK0', 'JobHudDRK1'], 0x23b: ['JobHudAST0'], 0x23c: ['JobHudSAM1', 'JobHudSAM0'],
             0x23d: ['JobHudRDM0'], 0x23e: ['JobHudGNB0'], 0x23f: ['JobHudDNC0', 'JobHudDNC1'], 0x240: ['JobHudRRP0', 'JobHudRRP1'],
             0x241: ['JobHudGFF0', 'JobHudGFF1'], 0x242: ['JobHudRDB0', 'JobHudRDB1'], 0x243: ['JobHudRPM0', 'JobHudRPM1']}

def copy_range(vf_asm):
    """payload bytes copied by vf[1]/vf[3]: parse 'mov <size> [rcx + X], ...' after a load from [rdx + Y]."""
    out = []
    loads = {}
    for line in vf_asm:
        m = re.search(r'(?:mov|movzx|movsd) (\w+), (byte|word|dword|qword) ptr \[rdx \+ (0x[0-9a-f]+|\d+)\]', line)
        if m: loads[m.group(1)] = (m.group(2), int(m.group(3), 0))
        m = re.search(r'mov(?:sd)? (byte|word|dword|qword) ptr \[rcx \+ (0x[0-9a-f]+|\d+)\], (\w+)', line)
        if m:
            src = m.group(3); key = next((k for k in loads if k[-2:] in src or src in k or (src.startswith('xmm') and k.startswith('xmm'))), None)
            if key:
                sz, po = loads[key]; n = {'byte': 1, 'word': 2, 'dword': 4, 'qword': 8}[m.group(1)]
                out.append((po, int(m.group(2), 0), n))
    return out

def vf_lines(cj, k):
    path = os.path.join(LG, 'dumps', f'vf_{int(cj):02d}.asm')
    lines, on = [], False
    for line in open(path):
        if line.startswith(';; ----'):
            on = f'vf[{k}] ' in line
            continue
        if on: lines.append(line.strip())
    return lines

# ClientStructs REF fields
def cs_fields():
    src = open(CS_JG, encoding='utf-8').read(); out = {}
    for m in re.finditer(r'public (?:unsafe )?partial struct (\w+Gauge) \{(.*?)\n\}', src, re.S):
        name, body = m.group(1), m.group(2); fl = []
        for fm in re.finditer(r'\[FieldOffset\((0x[0-9A-Fa-f]+)\)(?:, [^\]]*)?\] (?:public|private|internal) ([\w<>]+) (\w+);', body):
            fl.append((int(fm.group(1), 16), fm.group(2), fm.group(3)))
        bits = re.findall(r'\[BitField<\w+>\(nameof\((\w+)\), (\d+), (\d+)\)\]', body)
        out[name] = dict(fields=fl, bits=[(b[0], int(b[1]), int(b[2])) for b in bits])
    return out
CS = cs_fields()
CS_OF = {1: 'PaladinGauge', 19: 'PaladinGauge', 2: 'MonkGauge', 20: 'MonkGauge', 3: 'WarriorGauge', 21: 'WarriorGauge', 4: 'DragoonGauge',
         22: 'DragoonGauge', 5: 'BardGauge', 23: 'BardGauge', 6: 'WhiteMageGauge', 24: 'WhiteMageGauge', 7: 'BlackMageGauge', 25: 'BlackMageGauge',
         26: 'SummonerGauge', 27: 'SummonerGauge', 28: 'ScholarGauge', 29: 'NinjaGauge', 30: 'NinjaGauge', 31: 'MachinistGauge',
         32: 'DarkKnightGauge', 33: 'AstrologianGauge', 34: 'SamuraiGauge', 35: 'RedMageGauge', 37: 'GunbreakerGauge', 38: 'DancerGauge',
         39: 'ReaperGauge', 40: 'SageGauge', 41: 'ViperGauge', 42: 'PictomancerGauge'}

def nm_trait(t):
    r = TR.rows.get(t); return f'Trait {t} {r["Name"]} (Lv{r["Level"]}, ClassJob {r["ClassJob"]}, quest {r["Quest"]})' if r else f'Trait {t} ?'
def nm_action(a):
    r = AC.rows.get(a); return f'Action {a} {r["Name"]} (Lv{r["ClassJobLevel"]}, UnlockLink {r["UnlockLink"]})' if r else f'Action {a} ?'
def nm_status(s):
    r = ST.rows.get(s); return f'Status {s} {r["Column0"]}' if r else f'Status {s} ?'
def helper_desc(h):
    d = HELP.get(h)
    if not d: return h
    parts = [nm_trait(t) for t in d['traits'] if t] + [nm_action(int(m.group(1))) for c in d['calls'] for m in [re.match(r'action\((\d+)\)', c)] if m]
    parts += [('registered ' if c.startswith('status') else 'StatusManager ') + nm_status(int(m.group(2))) for c in d['calls']
              for m in [re.match(r'(status|hasStatus)\((\d+)\)', c)] if m]
    if d['gauge_fields']: parts.append('reads gauge ' + ', '.join(d['gauge_fields']))
    if '0x7f2de0' in d['calls']: parts.append('ActionParam row (timer max)')
    if not parts and d['consts']: parts.append('constant ' + '/'.join(d['consts']))
    return f'{h}: ' + '; '.join(parts) if parts else h

# filler per cj
FILL_OF = {}
for fa, f in FILL.items():
    for cj in f['classjobs']: FILL_OF.setdefault(cj, []).append(fa)

WAVE = {7, 25, 1, 19, 3, 21, 6, 24}
FLOW_OF = {  # flow-followed cost checks (MEASURED, s25_costflow.py) -> (cost kind:type, gauge offset, meaning)
    3: [('primary:22', 0x8, 'Beast Gauge >= cost (Action.PrimaryCostValue) else 0x23c')], 21: [('primary:22', 0x8, 'Beast Gauge >= cost else 0x23c')],
    1: [('primary:41', 0x8, 'Oath Gauge >= cost else 0x23c')], 19: [('primary:41', 0x8, 'Oath Gauge >= cost else 0x23c')],
    6: [('primary:57', 0xc, 'Lilies >= cost else 0x23c'), ('primary:56', 0xd, 'Blood Lily >= cost else 0x23c')],
    24: [('primary:57', 0xc, 'Lilies >= cost else 0x23c'), ('primary:56', 0xd, 'Blood Lily >= cost else 0x23c')],
    7: [('primary:23', 0xc, 'Polyglot >= cost else 0x23c'), ('primary:98', 0xd, 'Astral Soul bits (Flare Star)'),
        ('secondary:11', 0xa, 'element byte compared, then Polyglot +0xc (Foul/Xenoglossy)'), ('secondary:48', 0xa, 'element byte compared with r15b (Freeze/Blizzard IV/Umbral Soul); polarity not resolved')],
}
FLOW_OF[25] = FLOW_OF[7]

# ---------------------------------------------------------------- per gauge class
classes, seen = [], {}
for cj_s, d in TABLE.items():
    cj = int(cj_s)
    if not d['vtable']: continue
    if d['vtable'] in seen: seen[d['vtable']]['classjobs'].append(cj); continue
    c = dict(vtable=d['vtable'], classjobs=[cj], vf=d['vf'], zeroed=d['zeroed'], rep=cj)
    seen[d['vtable']] = c; classes.append(c)

def field_rows(c):
    rep = c['rep']; rows = {}
    cr = copy_range(vf_lines(rep, 1)) + copy_range(vf_lines(rep, 3))
    copied = set()
    for po, go, n in cr:
        for k in range(n): copied.add(go + k)
    ticks = [int(x, 16) for x in TICKS[str(rep)]['writes']]
    def row(go):
        return rows.setdefault(go, dict(gauge_off=go, payload_off=go - 6, copied=go in copied, readers=[], tick=False, ref=[], cost=[]))
    for go in sorted(copied): row(go)
    for cj in c['classjobs']:
        for fa in FILL_OF.get(cj, []):
            for w in FILL[fa]['writes']:
                for m in re.finditer(r'([ui])(8|16|32)\[g\+(0x[0-9a-f]+)\]', w['value']):
                    r = row(int(m.group(3), 16)); s = f'filler {fa}[{w["index"]}] = {w["value"]}'
                    if s not in r['readers']: r['readers'].append(s)
                for m in re.finditer(r'fn_([0-9a-f]+)', w['value']):
                    h = HELP.get('0x' + m.group(1))
                    for gf in (h or {}).get('gauge_fields', []):
                        r = row(int(gf.split('+')[1], 16)); s = f'filler {fa}[{w["index"]}] via helper 0x{m.group(1)} ({gf})'
                        if s not in r['readers']: r['readers'].append(s)
    for t in ticks:
        row(t)['tick'] = True
    for cj in c['classjobs']:
        for key, off, mean in FLOW_OF.get(cj, []):
            s = f'cost check {key} ({COSTFLOW[key]["case"]}): {mean} [MEASURED flow-followed]'
            if s not in row(off)['cost']: row(off)['cost'].append(s)
    if not (set(c['classjobs']) & WAVE):
        for kind in ('primary', 'secondary'):
            for ct, info in COSTCASES[kind].items():
                acts = [a for a in COSTACT[kind].get(ct, []) if a[2] in c['classjobs']]
                if not acts: continue
                for g in info['gauge_reads']:
                    off = int(g.split(':')[0].split('+')[1], 16)
                    if off < 0x8 or off > 0x50: continue
                    s = f'cost check {kind}:{ct} ({info["case"]}) reads {g.split(":")[0]} for {", ".join(f"{a[0]} {a[1]}" for a in acts[:3])} [UNVERIFIED: case-slice heuristic]'
                    if s not in row(off)['cost']: row(off)['cost'].append(s)
    csn = CS_OF.get(rep)
    if csn:
        for off, typ, name in CS[csn]['fields']:
            row(off)['ref'].append(f'{csn}.{name} ({typ})')
        for name, b0, nb in CS[csn]['bits']:
            pass
    return [rows[k] for k in sorted(rows)], sorted(copied), cr

def tag(r):
    if r['readers'] or r['cost'] or r['tick']: return 'MEASURED-STATIC'
    if r['ref']: return 'REF'
    return 'UNKNOWN'

gauge_json = []
md = []
for c in classes:
    rows, copied, cr = field_rows(c)
    gates = []
    for cj in c['classjobs']:
        for fa in FILL_OF.get(cj, []):
            for w in FILL[fa]['writes']:
                for m in re.finditer(r'fn_([0-9a-f]+)', w['value']):
                    s = f'{fa}[{w["index"]}] <- ' + helper_desc('0x' + m.group(1))
                    if s not in gates: gates.append(s)
    regs = TRAITLISTS.get(str(c['rep']), {}).get('lists', [])
    regt = [nm_trait(t) for k, L in regs if k == 'traits' for t in L]
    regs_s = [nm_status(s) for k, L in regs if k == 'statuses' for s in L]
    rega = [nm_action(a) for k, L in regs if k == 'actions' for a in L]
    tick = TICKS[str(c['rep'])]
    payload_bytes = sorted({g - 6 for g in copied})
    j = dict(classjobs=c['classjobs'], abbr=[ABBR[x] for x in c['classjobs']], vtable=c['vtable'], vf1=c['vf'][1], vf2=c['vf'][2], vf3=c['vf'][3],
             vf4=c['vf'][4], vf5=c['vf'][5], vf6=c['vf'][6], vf9=c['vf'][9], gauge_object_bytes=hex(int(max(c['zeroed'], key=lambda x: int(x, 16)), 16)),
             payload_bytes_copied=payload_bytes, copy_ops=[dict(payload=po, gauge=hex(go), size=n) for po, go, n in sorted(set(cr))],
             tick_writes=tick['writes'], hud=[dict(classjob=x, hud_allowed=HUD_ALLOWED(x), addon_id=hex(hud_id(x)) if hud_id(x) else None,
                                                  addon_names_inferred=HUD_NAMES.get(hud_id(x)), fillers=FILL_OF.get(x, [])) for x in c['classjobs']],
             fields=[dict(r, tag=tag(r)) for r in rows], client_gates=gates, registered_traits=regt, registered_statuses=regs_s, registered_actions=rega)
    gauge_json.append(j)
json.dump(gauge_json, open(os.path.join(LG, 'gauge_wire.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------------------------------------------------------------- markdown (generated part)
def esc(s): return s.replace('|', '\\|')
md.append('## 5. Per-gauge-class field tables (generated by build_docs.py)\n')
md.append('Payload offset = gauge offset - 6 (MEASURED: every vf[1]/vf[3] copies payload[2+k] to gauge[8+k]). '
          'Payload byte 0 = ClassJob, byte 1 is never read, bytes past the copied range are ignored. '
          'Field tag: MEASURED-STATIC = a HUD filler, gauge helper, per-frame tick or client cost check in this exe reads/writes it (RVA given); '
          'REF = only ClientStructs `JobGauges.cs` (newer than this exe; the measured reader wins on conflict); UNKNOWN = copied but no reader found. '
          'The meaning column for non-wave jobs is the REF name: only the byte usage is MEASURED.\n')
counts = {'MEASURED-STATIC': 0, 'REF': 0, 'UNKNOWN': 0}
for j in gauge_json:
    title = '/'.join(f'{a} {x}' for a, x in zip(j['abbr'], j['classjobs']))
    md.append(f'### {title}\n')
    md.append(f'- gauge class vtable `{j["vtable"]}`; vf[1] create-copy `{j["vf1"]}`, vf[3] update-copy `{j["vf3"]}`, vf[2] tick `{j["vf2"]}`, '
              f'vf[9] registration `{j["vf9"]}`; object size {j["gauge_object_bytes"]} (zeroed by 0x8b4e00).')
    md.append(f'- payload bytes copied: {j["payload_bytes_copied"]} ({", ".join(f"p{o["payload"]}..+{o["size"]}->g{o["gauge"]}" for o in j["copy_ops"])})'
              + ('; NOTE vf[3] keeps g+0x8 (MCH overheat timer is set by vf[5] from Status 2688 過熱 duration, not by the packet)' if 31 in j['classjobs'] else '')
              + ('; NOTE vf[1] also clears g+0xc (NIN mudra byte, written by the client itself at 0x85ad5c/0x85ccab)' if 29 in j['classjobs'] else ''))
    md.append(f'- client per-frame tick writes: {j["tick_writes"] or "none"}')
    for h in j['hud']:
        md.append(f'- ClassJob {h["classjob"]} {ABBR[h["classjob"]]}: HUD allowed by 0xef37c0 = {h["hud_allowed"]}; addon id {h["addon_id"]} '
                  f'({", ".join(h["addon_names_inferred"] or []) or "-"}, names INFERRED from registry order); number-array fillers {h["fillers"] or "none"}')
    if j['registered_traits']: md.append(f'- traits registered by vf[9] (0x9e5b00): {"; ".join(j["registered_traits"])}')
    if j['registered_statuses']: md.append(f'- statuses registered by vf[9] (0x9e5d60, queried by 0x9e6310): {"; ".join(j["registered_statuses"])}')
    if j['registered_actions']: md.append(f'- actions registered by vf[9] (0x9e5fd0, queried by 0x9e6360): {"; ".join(j["registered_actions"])}')
    md.append('\n| payload off | gauge off | copied | tag | readers / writers in this exe | REF name |')
    md.append('|---|---|---|---|---|---|')
    for r in j['fields']:
        counts[r['tag']] += 1
        rd = '<br>'.join(esc(x) for x in r['readers'] + r['cost'] + (['per-frame tick vf[2]'] if r['tick'] else [])) or '-'
        md.append(f'| {r["payload_off"]} | {r["gauge_off"]:#x} | {"yes" if r["copied"] else "no"} | {r["tag"]} | {rd} | {esc(", ".join(r["ref"])) or "-"} |')
    if j['client_gates']:
        md.append('\nClient-applied gates (number-array index <- gauge helper; the client evaluates these itself from level, quest/unlock state or statuses):\n')
        for g in j['client_gates']: md.append(f'- {esc(g)}')
    md.append('')
md.append(f'\nField tag totals over all gauge classes: {counts}\n')
open(os.path.join(LG, 'gauge-wire.generated.md'), 'w', encoding='utf-8').write('\n'.join(md))
_parts = [open(os.path.join(LG, 'gauge-wire.head.md'), encoding='utf-8').read(), '\n'.join(md)]
if os.path.exists(os.path.join(LG, 'gauge-wire.tail.md')):
    _parts.append(open(os.path.join(LG, 'gauge-wire.tail.md'), encoding='utf-8').read())
open(os.path.join(LG, 'gauge-wire.md'), 'w', encoding='utf-8').write('\n'.join(_parts))

# ---------------------------------------------------------------- stages.json
def in_cat(cat, cj): return ABBR[cj] in CAT_SET.get(cat, set())
def tdesc(t, n=90):
    r = TT.rows.get(t); return (r or {}).get('Description', '')[:n]
def adesc(a, n=90):
    r = ATR.rows.get(a); return (r or {}).get('Column0', '')[:n] if r else ''
helper_items = {}   # cj -> list of (kind, id, element)
for j in gauge_json:
    for cj in j['classjobs']:
        for g in j['client_gates']:
            idx = g.split(' <- ')[0]
            for m in re.finditer(r'Trait (\d+)', g): helper_items.setdefault(cj, []).append(('trait', int(m.group(1)), idx))
            for m in re.finditer(r'Action (\d+)', g): helper_items.setdefault(cj, []).append(('action', int(m.group(1)), idx))
            for m in re.finditer(r'Status (\d+)', g): helper_items.setdefault(cj, []).append(('status', int(m.group(1)), idx))
        for k, L in TRAITLISTS.get(str(j['classjobs'][0]), {}).get('lists', []):
            if k == 'traits':
                for t in L: helper_items.setdefault(cj, []).append(('trait', t, 'vf[9] registration'))
hud_of_cj = {}
for rid, v in MANUAL['rows'].items():
    p = v['primary']
    if not p or p['kind'] not in ('Action', 'Trait'): continue
    row = (AC if p['kind'] == 'Action' else TR).rows[p['id']]
    cat = row['ClassJobCategory']
    for cj in COMBAT:
        if in_cat(cat, cj): hud_of_cj.setdefault(cj, []).append((rid, v))

CURATED = {}   # rule effects / statuses for wave jobs (TC ids; behaviour from the owner's 7.2 guide + TC text)
blm_common = dict(statuses=[(42, 165, 'Firestarter (trait 32 火苗 Lv42): Fire 40% proc; next Fire III instant and free (client 0x8966a0 cost 0, 0x895180 cast 0 with Status 165)'),
                            (6, 3870, 'Thunderhead: Thunder-family actions need it (Action.PrimaryCostType 10 value 3870); 7.2 guide: granted on element change')])
CURATED[7] = CURATED[25] = blm_common

stages = {'schema': 'lane-gauges/stages/1', 'generatedBy': 'work/lane-gauges/build_docs.py',
          'sources': 'TC sheets ClassJob/Trait/TraitTransient/Action/ActionTransient/Status/ClassJobCategory/JobHudManual (local, read-only); exe static analysis in this folder',
          'notes': ['levels/names/quests verbatim from the local TC sheets', 'visibleElements: number-array index of the HUD filler driven by the gate (MEASURED), meaning per gauge-wire.md',
                    'ruleEffect: TraitTransient/ActionTransient text truncated to 90 chars (TC), row id cited',
                    'proc/requirement items: Action.PrimaryCostType 10 with PrimaryCostValue = Status row (cost type 10 meaning INFERRED from rows such as 36986 -> 3870 雲砧)',
                    'spender items: gauge cost type (MEASURED flow-followed for THM/BLM, GLA/PLD, MRD/WAR, CNJ/WHM; others UNVERIFIED case-slice)'],
          'jobs': {}}
for cj in COMBAT:
    if cj == 36: continue
    items = {}
    def add(level, item):
        L = items.setdefault(level, [])
        for o in L:
            if o['trigger'] == item['trigger']:
                if item.get('element') and item['element'] not in o.setdefault('elements', []): o['elements'].append(item['element'])
                for k, v in item.items():
                    if k not in o and k != 'element': o[k] = v
                return
        it = dict(item); e = it.pop('element', None)
        if e: it['elements'] = [e]
        L.append(it)
    st = STARTLV[cj] or 1
    par = PARENT.get(cj)
    has_gauge = TABLE[str(cj)]['vtable'] is not None
    if par and par != cj and 1 <= par <= 7 or par in (26, 29) and par != cj:
        add(30, dict(trigger='job upgrade', detail=f'{NAME[par]}({ABBR[par]}) -> {NAME[cj]}({ABBR[cj]}); ClassJob unlock quest column 6 = {UNLOCKQ[cj]}',
                     effect='ActorGauge ClassJob byte must switch to the job id (0xef9bf0 compares exactly); gauge class ' +
                            ('is the same as the base class' if has_gauge and TABLE[str(par)]['vtable'] == TABLE[str(cj)]['vtable'] else 'differs from the base class')))
    add(st, dict(trigger='class/job start', detail=f'StartingLevel {st}',
                 effect=('gauge object created by the first ActorGauge; HUD ' + ('opens (0xef37c0 allows this ClassJob)' if HUD_ALLOWED(cj) else 'never opens for this ClassJob (0xef37c0 refuses it)'))
                 if has_gauge else 'no gauge class for this ClassJob (0x8b4e00 builds nothing)'))
    seen_items = set()
    for kind, i, idx in helper_items.get(cj, []):
        if (kind, i, idx) in seen_items: continue
        seen_items.add((kind, i, idx))
        if kind == 'trait':
            r = TR.rows.get(i)
            if not r: continue
            if not r['ClassJobCategory'] or not in_cat(r['ClassJobCategory'], cj):
                if r['ClassJobCategory'] == 0:
                    add(0, dict(trigger=f'trait {i} {r["Name"]}', detail='ClassJobCategory 0: fails 0x9e7f60 (+0xf == 0), never unlocked in this build', element=idx, effect=''))
                continue
            add(r['Level'], dict(trigger=f'trait {i} {r["Name"]}', quest=r['Quest'], element=idx, effect=f'TraitTransient {i}: {tdesc(i)}',
                                 clientGate='0x9e7f60: category + class level >= Trait.Level + (Quest == 0 or quest complete)'))
        elif kind == 'action':
            r = AC.rows.get(i)
            if not r or not in_cat(r['ClassJobCategory'], cj): continue
            add(r['ClassJobLevel'], dict(trigger=f'action {i} {r["Name"]}', unlockLink=r['UnlockLink'], element=idx, effect=f'ActionTransient {i}: {adesc(i)}',
                                         clientGate='0x9e6360 -> 0x8a0920: category + level >= Action.ClassJobLevel + UnlockLink (0x8aac70)'))
        elif kind == 'status':
            add(st, dict(trigger=f'status {i} {ST.rows[i]["Column0"] if i in ST.rows else "?"}', element=idx,
                         effect='server must put this status on the player (StatusEffectList / effect result) for the HUD element to light',
                         clientGate='0x9e6310 (registered-status map +0x890) or 0x861320 StatusManager.HasStatus'))
    for rid, v in hud_of_cj.get(cj, []):
        p = v['primary']; row = (AC if p['kind'] == 'Action' else TR).rows[p['id']]
        lv = row['ClassJobLevel'] if p['kind'] == 'Action' else row['Level']
        add(lv, dict(trigger=f'JobHudManual {rid}: {p["kind"].lower()} {p["id"]} {p["name"]}', element=f'tutorial notice for Hud {v["hud"]} {sheet("Hud", False).rows[v["hud"]]["Column0"]} (Guide {v["guide"]})',
                     effect='client shows the 「…開放了！」 notice when this unlocks (JobHudManual, TC)'))
    flow_keys = {k for k, _, _ in FLOW_OF.get(cj, [])}
    for kind in ('primary', 'secondary'):
        for ct, acts in COSTACT[kind].items():
            key = f'{kind}:{ct}'
            if cj in FLOW_OF:
                if key not in flow_keys: continue
                ver = 'MEASURED'
            else:
                if not COSTCASES[kind].get(ct, {}).get('gauge_reads'): continue
                ver = 'UNVERIFIED'
            for a in acts:
                r = AC.rows.get(a[0])
                if not r or not in_cat(r['ClassJobCategory'], cj) or not r['ClassJobLevel']: continue
                add(r['ClassJobLevel'], dict(trigger=f'spender {a[0]} {a[1]}', costType=f'{kind} {ct} value {a[4]}', verification=ver,
                                             effect=f'ActionTransient {a[0]}: {adesc(a[0], 60)}'))
    for aid, r in AC.rows.items():
        if r['IsPvP'] or not r['IsPlayerAction'] or not r['ClassJobLevel'] or r['PrimaryCostType'] != 10: continue
        if not in_cat(r['ClassJobCategory'], cj): continue
        s = r['PrimaryCostValue']
        add(r['ClassJobLevel'], dict(trigger=f'proc-gated action {aid} {r["Name"]}', requiresStatus=s, statusName=ST.rows[s]['Column0'] if s in ST.rows else '?',
                                     effect='usable only while the player holds the status (server must send it)'))
    for lv, s_, why in CURATED.get(cj, {}).get('statuses', []):
        add(max(lv, st), dict(trigger=f'status {s_} {ST.rows[s_]["Column0"]}', effect=why))
    stages['jobs'][ABBR[cj]] = dict(classJob=cj, name=NAME[cj], parent=PARENT.get(cj), startingLevel=st, hasGaugeClass=has_gauge, hudAllowed=HUD_ALLOWED(cj),
                                    hudAddonId=hex(hud_id(cj)) if hud_id(cj) else None,
                                    stages=[dict(level=lv, items=items[lv]) for lv in sorted(items)])
json.dump(stages, open(os.path.join(LG, 'stages.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('stage counts:', {k: len(v['stages']) for k, v in stages['jobs'].items()})
print('field tags:', counts)
