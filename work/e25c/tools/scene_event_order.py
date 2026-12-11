"""E25-C step 1: static scene-number mapping from the client quest Lua (no live measurement).

Question (work/lane-wf/quest-wire/verified.md, work/e25b R7): for an NPC / EObj / range interaction at quest sequence s, which OnSceneNNNNN
does the server play?  The scene map (work/lane-scenes/scene_mapper.py) answered 2490 interactions only by a cost DP over listener rows
("order-dp", precision ~0.55 against the Sapphire reference).  Two client-lua-static facts the DP did not use:

 F1  scene defines.  Older scripts carry defines SEQ_<s>_<ACTORk|EOBJECTk>[ _suffix] = <scene number>
     (e.g. SubFst068_00384: SEQ_1_ACTOR1 = 1, SEQ_2_ACTOR2 = 2, SEQ_2_ACTOR1 = 3).  Without suffix: the head scene of that event;
     suffixes (_LQ, _NPCTRADEOK/_NPCTRADENO, _WAIT, _EVENTACTIONOK/_NO) are follow-ups of the same event.          -> MEASURED-static
 F2  event table order.  The client hook IsAcceptEvent(quest, player, seq, target, range) lists every (sequence, target) event of the
     script as an if-chain.  Across the confident mappings (structure / join) of 413 quests, scene numbers rise with the position in
     that chain (411 monotone, 2 exceptions, both reward-last scripts) -> the script allocates scenes in event-table order.
     Between two anchors (structure / join / F1 mappings, plus the offer unit and the end of the script), when the scene units
     between them are exactly as many as the events between them (all events, or the ACTOR/EOBJECT events only), the assignment is
     forced: one unit per event in order.                                                                          -> INFERRED rule,
     validated here by leave-one-out on the anchors and against the Sapphire 3.3 reference key (both printed by `eval`).
Units are the lane-scenes structural runs (offer -> accepted / decline, trade -> result talk, battle prompt follows its briefing,
reward -> completed).  Nothing is fitted to the reference key.

Run (venv python -X utf8 -B):  scene_event_order.py eval            -> work/e25c/out/scene-event-order-eval.json
                               scene_event_order.py apply [--write] -> refined maps in work/e25c/out/scenes/ ; --write installs the
                                                                       changed files into data/original-client/quests/scenes (atomic,
                                                                       backups in work/e25c/out/scenes-before/)
A refined interaction keeps every key; confidence becomes 'order-exact' (rank 2, the front's existing min rank) with
basis ['e25c:lua-scene-define'] or ['e25c:lua-event-order:<all|ae>', anchors], and `e25cPrevious` keeps the old head/confidence."""
import json, re, sys, os, collections, copy, glob, shutil
ROOT = 'D:/Download/remake'
sys.path.insert(0, ROOT + '/work/e25c/tools'); sys.path.insert(0, ROOT + '/work/lane-scenes')
import ev_order as E  # noqa: E402
import scene_mapper as SM  # noqa: E402
import sapphire_ref as SR  # noqa: E402

MAPS = ROOT + '/data/original-client/quests/scenes/'
OUT = ROOT + '/work/e25c/out/'
AE = ('ACTOR', 'EOBJECT')
CONFIDENT = ('structure', 'join', 'reference')
DEF_RE = re.compile(r'^SEQ_(\d+|FINISH|OFFER)_((?:ACTOR|EOBJECT|EVENTRANGE|ENEMY)\d+)(?:_(\w+))?$')


def seqnum(s):
    if s in ('SEQ_FINISH', 'FINISH'):
        return 255
    if s in ('SEQ_OFFER', 'OFFER'):
        return 0
    s = s[4:] if s and s.startswith('SEQ_') else s
    return int(s) if s and s.isdigit() else s


def kind(t):
    return re.sub(r'\d+$', '', t) if t else None


def define_of(defines, value, prefer=('ACTOR', 'EOBJECT', 'EVENTRANGE', 'ENEMY', 'LOC_ACTOR')):
    c = [k for k, v in defines.items() if v == value and re.match(r'(%s)\d+$' % '|'.join(prefer), k)]
    return sorted(c)[0] if len(c) == 1 else (sorted(c)[0] if c and len({re.sub(r'\d+$', '', x) for x in c}) == 1 and len(c) == 1 else (c[0] if len(c) == 1 else None))


def scene_defines(d):
    """F1: (seq, define) -> {'head': n, 'follow': {suffix: n}}"""
    out = {}
    for k, v in d['defines'].items():
        m = DEF_RE.match(k)
        if not m or not isinstance(v.get('value'), int):
            continue
        key = (seqnum(m.group(1)), m.group(2))
        e = out.setdefault(key, {'head': None, 'follow': {}})
        if m.group(3):
            e['follow'][m.group(3)] = v['value']
        else:
            e['head'] = v['value']
    return {k: v for k, v in out.items() if v['head'] is not None}


_RECS = None


def records():
    global _RECS
    if _RECS is None:
        _RECS = SM.load_records()
    return _RECS


SLOT_KIND = {'npc': 'ACTOR', 'eobj': 'EOBJECT', 'area': 'EVENTRANGE', 'kill': 'ENEMY', 'duty': 'DUTY', 'other': 'OTHER'}


def seq_order(s):
    return (s == 255, s)


class Quest:
    """mode 'table': events from IsAcceptEvent only.  mode 'merged': IsAcceptEvent for the sequences it lists, the Quest sheet listener
    rows (deduplicated, row order) for the sequences it does not list (the two orders agree wherever both exist: 755 sequences equal,
    131 table-is-subsequence, 44 differ only by duplicate sheet rows; see the E25-C doc)."""
    def __init__(self, q, mode='merged'):
        self.q = q
        self.mode = mode
        src = OUT + 'scenes-before/%d.json' % q
        self.map = json.load(open(src if os.path.exists(src) else MAPS + '%d.json' % q, encoding='utf-8'))
        self.lua = SM.load_scene(q)
        vals = {k: v.get('value') for k, v in self.lua['defines'].items() if 'value' in v}
        self.vals = vals
        inv = {}
        for k, v in vals.items():
            if isinstance(v, int) and re.match(r'(ACTOR|EOBJECT|EVENTRANGE|ENEMY)\d+$', k):
                inv.setdefault(v, []).append(k)
        table = []
        for e in (E.unique_events(self.lua) or []):
            if e['targets']:
                table.append(dict(seq=seqnum(e['seq']), target=e['targets'][0], kind=kind(e['targets'][0]), src='table'))
        self.table_seqs = {e['seq'] for e in table}
        self.has_table = bool(table)
        sheet, seen = [], set()
        rec = records().get(str(q))
        if rec is not None and mode == 'merged':
            for sl in SM.build_slots(rec):
                if sl['kind'] == 'offer':
                    continue
                ds = inv.get(sl['actor'], [])
                d = ds[0] if len(ds) == 1 else None
                k = (sl['seq'], d if d else ('id', sl['actor']))
                if k in seen:
                    continue
                seen.add(k)
                sheet.append(dict(seq=sl['seq'], target=d, kind=SLOT_KIND.get(sl['kind'], 'OTHER'), src='sheet', actorId=sl['actor'], undefined=d is None))
        self.missing_seqs = set()
        if mode == 'merged':
            tkeys = {(e['seq'], e['target']) for e in table}
            for e in sheet:
                if e['seq'] in self.table_seqs and e['kind'] in ('ACTOR', 'EOBJECT') and (e['seq'], e['target']) not in tkeys:
                    self.missing_seqs.add(e['seq'])        # the table lists the sequence but not this interaction
                if e['seq'] not in self.table_seqs and e['undefined'] and e['kind'] in ('ACTOR', 'EOBJECT'):
                    self.missing_seqs.add(e['seq'])
            seqs = sorted({e['seq'] for e in table if isinstance(e['seq'], int)} | {e['seq'] for e in sheet}, key=seq_order)
            ev = []
            for sq in seqs:
                ev += [e for e in table if e['seq'] == sq] if sq in self.table_seqs else [e for e in sheet if e['seq'] == sq]
            ev += [e for e in table if not isinstance(e['seq'], int)]
            self.events = ev
        else:
            self.events = table
        infos = [SM.scene_info(sc, self.lua['defines']) for sc in self.lua['scenes']]
        self.units = SM.build_units(infos)
        self.defs = scene_defines(self.lua)
        # scene defines with suffix _LQ: the follow-up of the same event (SEQ_0_ACTOR0_LQ = the accepted scene of the offer) -> same unit.
        # _EVENTACTIONOK/_NO, _NPCTRADEOK/_NO, _WAIT stay separate units (recorded on the interaction; play order OPEN)
        for (sq, d), v in self.defs.items():
            for suf, n in v['follow'].items():
                if suf != 'LQ':
                    continue
                hu = next((u for u in self.units if v['head'] in u['scenes']), None)
                fu = next((u for u in self.units if n in u['scenes']), None)
                if hu is not None and fu is not None and hu is not fu and fu['scenes'] == [n]:
                    hu['scenes'] = hu['scenes'] + [n]; hu['info'] = hu['info'] + fu['info']; self.units.remove(fu)
        self.unit_of = {s: i for i, u in enumerate(self.units) for s in u['scenes']}
        self.ev_pos = {}
        for i, e in enumerate(self.events):
            if e['target']:
                self.ev_pos.setdefault((e['seq'], e['target']), i)
        if mode == 'table':
            self.missing_seqs = {it['sequence'] for it in self.map['interactions']
                                 if it['sequence'] != 0 and it['actor'].get('listenerKind') in ('npc', 'eobj', 'area', 'duty') and self.key(it) not in self.ev_pos}

    def ev_seq(self, i):
        if i < 0:
            return 0
        if i >= len(self.events):
            return 10 ** 6
        s = self.events[i]['seq']
        return 10 ** 5 if s == 255 else s

    def src_of(self, i):
        return self.events[i]['src'] if 0 <= i < len(self.events) else None

    def key(self, it):
        d = it['actor'].get('define')
        if not d and it['actor'].get('id') is not None:
            c = [k for k, v in self.vals.items() if v == it['actor']['id'] and re.match(r'(ACTOR|EOBJECT|EVENTRANGE|ENEMY)\d+$', k)]
            d = c[0] if len(c) == 1 else None
        return (it['sequence'], d)

    def anchors(self, exclude=None):
        """[(event index, unit index, label)] from confident mappings + scene defines + offer unit + end; None on conflict"""
        a = {}
        for n, it in enumerate(self.map['interactions']):
            if n == exclude:
                continue
            k = self.key(it)
            u = self.unit_of.get(it['headScene'])
            if it['confidence'] in CONFIDENT and u is not None:
                if k in self.ev_pos:
                    a[self.ev_pos[k]] = (u, '%s:%s' % (it['confidence'], k[1]))
                elif it['sequence'] == 0 and it['actor'].get('listenerKind') == 'offer':
                    a[-1] = (u, 'offer')
        for k, v in self.defs.items():
            if k in self.ev_pos and v['head'] in self.unit_of and not (exclude is not None and self.key(self.map['interactions'][exclude]) == k):
                a[self.ev_pos[k]] = (self.unit_of[v['head']], 'lua-scene-define:%s' % k[1])
        if -1 not in a:
            ou = next((i for i, u in enumerate(self.units) if any(x['offer'] for x in u['info'])), None)
            if ou is not None and ou not in {u for u, _ in a.values()}:
                a[-1] = (ou, 'offer-unit')
        a[len(self.events)] = (len(self.units), 'end')
        out = sorted((e, u, l) for e, (u, l) in a.items())
        if all(y[1] > x[1] for x, y in zip(out, out[1:])):
            return out
        # conflict: keep the heaviest strictly increasing chain (offer / end / scene defines / structure weigh more than join);
        # the anchors left out are recorded, never used, never changed
        w = lambda l: 100 if l in ('offer', 'offer-unit', 'end') else 10 if l.startswith(('lua-scene-define', 'structure')) else 1
        best = [(w(out[i][2]), -1) for i in range(len(out))]
        for i in range(len(out)):
            for j in range(i):
                if out[j][1] < out[i][1] and best[j][0] + w(out[i][2]) > best[i][0]:
                    best[i] = (best[j][0] + w(out[i][2]), j)
        i = max(range(len(out)), key=lambda k: best[k][0])
        keep = []
        while i != -1:
            keep.append(out[i]); i = best[i][1]
        keep.reverse()
        if keep[0][2] not in ('offer', 'offer-unit') and out[0][2] in ('offer', 'offer-unit') or keep[-1][2] != 'end':
            return None
        self.dropped_anchors = [x for x in out if x not in keep]
        if any(not x[2].startswith('join') for x in self.dropped_anchors):
            return None      # only join anchors (speaker-name evidence) may be overruled
        return keep

    def assign(self, exclude=None):
        """event index -> (unit index, basis) for forced intervals"""
        anc = self.anchors(exclude)
        if anc is None:
            return None, 'anchor-conflict'
        res = {}
        for (e1, u1, l1), (e2, u2, l2) in zip(anc, anc[1:]):
            ev = list(range(e1 + 1, e2))
            un = list(range(u1 + 1, u2))
            if not ev:
                continue
            s1, s2 = self.ev_seq(e1), self.ev_seq(e2)
            if any(not isinstance(self.ev_seq(i), int) for i in ev) or not isinstance(s1, int) or not isinstance(s2, int)                     or any(s1 <= (10 ** 5 if m == 255 else m) <= s2 for m in self.missing_seqs if isinstance(m, int)):
                continue
            ae = [i for i in ev if self.events[i]['kind'] in AE]
            if len(un) == len(ev) and len(ae) == len(ev):
                pick, tag = ev, 'all'        # leave-one-out 336/336
            elif len(un) == len(ae) and ae:  # ACTOR / EOBJECT events only; ENEMY / range / player events carry no scene (leave-one-out 46/46)
                pick, tag = ae, 'ae'
            else:                            # 'all' with ENEMY / range events counted: 12/14 -> not used
                # 'first': the first event after an anchor takes the first unit after the anchor's unit (scenes are allocated in event
                # order and every ACTOR / EOBJECT event owns >= 1 handler); its follow-up units stay unknown
                if FIRST_RULE and un and self.events[ev[0]]['kind'] in AE and (FIRST_RULE == 'any' or not self.units[un[0]]['empty']):
                    res[ev[0]] = (un[0], ['e25c:lua-event-order:first', 'anchors %s..%s' % (l1, l2)])
                continue
            for i, u in zip(pick, un):
                res[i] = (u, ['e25c:lua-event-order:' + tag, 'anchors %s..%s' % (l1, l2)])
        for k, v in self.defs.items():
            if k in self.ev_pos and v['head'] in self.unit_of:
                res[self.ev_pos[k]] = (self.unit_of[v['head']], ['e25c:lua-scene-define:SEQ_%s_%s' % ('FINISH' if k[0] == 255 else k[0], k[1])])
        return res, 'ok'


def ref_key(by, q, rec):
    if q not in by:
        return None
    trig, _ = SR.parse_quest(by[q])
    low = {k.lower(): v for k, v in rec['defines'].items()}
    ref = collections.defaultdict(set)
    for t in trig:
        aid = low.get((t['actor'] or '').lower())
        if aid is not None:
            ref[(aid, t['seq'])].add(t['scene'])
    return ref


def ref_has(ref, aid, seq, head):
    rs = set(); hit = False
    for (ra, rseq), s in ref.items():
        if ra == aid and (rseq is None or rseq == seq):
            rs |= s; hit = True
    return (head in rs) if hit else None


def scope_ids():
    cov = json.load(open(ROOT + '/data/original-client/quests/coverage-arr.json', encoding='utf-8'))
    return [r['questId'] for r in cov['quests']]


def all_ids():
    return sorted(int(os.path.basename(f)[:-5]) for f in glob.glob(MAPS + '*.json') if os.path.basename(f)[:-5].isdigit())


def evaluate():
    recs = SM.load_records(); by = SR.load_methods()
    scope = set(scope_ids())
    st = collections.Counter(); loo = collections.Counter(); sap = collections.Counter(); bad = []
    for q in all_ids():
        if not SM.load_scene(q):
            continue
        Q = Quest(q, MODE)
        if not Q.events:
            st['no-events'] += 1
            continue
        ref = ref_key(by, q, recs[str(q)]) if str(q) in recs else None
        # leave-one-out over join / structure mappings (the offer / reward forced pairs included)
        for n, it in enumerate(Q.map['interactions']):
            if it['confidence'] not in ('join', 'structure') or it['actor'].get('listenerKind') == 'offer':
                continue
            k = Q.key(it)
            if k not in Q.ev_pos:
                continue
            res, why = Q.assign(exclude=n)
            if res is None or Q.ev_pos[k] not in res:
                loo['not-forced'] += 1
                continue
            u, basis = res[Q.ev_pos[k]]
            tag = (basis[0].split(':')[-1] if 'event-order' in basis[0] else 'define') + '/' + str(Q.src_of(Q.ev_pos[k]))
            ok = Q.units[u]['head'] == it['headScene'] if u < len(Q.units) else False
            loo[(tag, ok)] += 1
            if not ok and len(bad) < 60 and 'define' not in basis[0]:
                bad.append(dict(questId=q, seq=it['sequence'], define=k[1], had=it['headScene'], conf=it['confidence'], predicted=Q.units[u]['head'] if u < len(Q.units) else None, basis=basis))
        # the refinement itself vs the Sapphire reference (order-dp / none interactions only: out of sample for this rule)
        res, why = Q.assign()
        if res is None:
            st['anchor-conflict'] += 1
            continue
        for it in Q.map['interactions']:
            if it['confidence'] not in ('order-dp', 'none'):
                continue
            k = Q.key(it)
            if k not in Q.ev_pos or Q.ev_pos[k] not in res:
                st['dp-left'] += 1
                continue
            u, basis = res[Q.ev_pos[k]]
            head = Q.units[u]['head']
            st['dp-refined'] += 1
            st['dp-refined-changed' if head != it['headScene'] else 'dp-refined-same'] += 1
            if ref is not None:
                tag = (basis[0].split(':')[-1] if 'event-order' in basis[0] else 'define') + '/' + str(Q.src_of(Q.ev_pos[k]))
                r_new = ref_has(ref, it['actor']['id'], it['sequence'], head)
                r_old = ref_has(ref, it['actor']['id'], it['sequence'], it['headScene'])
                if r_new is not None:
                    sap[(tag, 'new', r_new)] += 1; sap[(tag, 'old', r_old)] += 1
    out = dict(leaveOneOut={'%s|%s' % k if isinstance(k, tuple) else k: v for k, v in loo.items()},
               sapphireOnRefined={'%s|%s|%s' % k: v for k, v in sap.items()}, counts=dict(st), looMisses=bad)
    os.makedirs(OUT, exist_ok=True)
    json.dump(out, open(OUT + 'scene-event-order-eval.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != 'looMisses'}, ensure_ascii=False, indent=1))
    for b in bad[:12]:
        print(b)


COMPLETING_TYPES = ("talk", "deliver-item", "report", "accept-and-complete", "interact-eobj", "investigate")
COMPLETING_ROLES = ("target", "issuer", "area-target")   # E25-C: + area-target (the step's EObj inside the ToDo area; build_scenes used target/issuer only)
NEED_TYPES = ("accept", "talk", "report", "deliver-item", "accept-and-complete", "interact-eobj", "investigate", "quest-battle", "guild-join-dialogue")
# instance-entry left out of the scene gate (implementation_choice IC-E25C-SCENE-1): the step advances on the duty clear
# (E25-B QuestRules.DutyCleared via R6), the duty is entered through ContentFinderCondition, and the listener row 5010000/5020000 has no scene.
RANK = {'structure': 4, 'join': 3, 'reference': 2, 'order-exact': 2, 'order-dp': 1, 'none': 0}


def scene_doc(Q, n):
    """same fields as work/lane-scenes/build_scenes.py build_one.scene_doc"""
    import build_scenes as BS
    sc = next(s for s in Q.lua['scenes'] if s['scene'] == n)
    x = SM.scene_info(sc, Q.lua['defines'])
    mc = BS.method_counts(sc)
    d = {"scene": n, "role": BS.role_of(x), "returns": BS.returns_of(sc), "isCutscene": bool(x["cutscene"]), "cutscenes": x["cutIds"],
         "fadeOutWithoutFadeIn": bool(mc["FadeOut"] > mc["FadeIn"] + mc.get("WhiteFadeIn", 0)), "hasFade": bool(x["fade"]),
         "handsOverItems": bool(x["trade"]), "startsQuestBattle": None, "speakers": x["speakers"], "talkLines": x["talk"], "offer": x["offer"],
         "accepted": x["accepted"], "reward": x["reward"], "completed": x["completed"], "empty": x["empty"]}
    if x["battle"]:
        prompt = BS.prompt_binding(Q.q, sc, Q.vals)
        if prompt.get("entryTriggerStatus") == "unverified":
            d["promptEvidence"] = prompt
        else:
            d["startsQuestBattle"] = prompt
    if x["cutscene"] or x["fade"]:
        d["suggestedSceneFlags"] = {"value": BS.FLAG_CUTSCENE if x["cutscene"] else 0, "label": "REFERENCE (Kawari SceneFlags); not measured on TC"}
    return d


def set_unit(Q, it, unit):
    import build_scenes as BS
    it['scenes'] = [scene_doc(Q, n) for n in unit['scenes']]
    it['headScene'] = unit['head']
    it['playPlan'] = BS.play_plan(it['scenes'])
    it['hasCutscene'] = any(s.get('isCutscene') for s in it['scenes'])
    it['needsFadeOrZoneMove'] = any(s.get('fadeOutWithoutFadeIn') for s in it['scenes'])
    it['handsOverItems'] = any(s.get('handsOverItems') for s in it['scenes'])
    it['startsQuestBattle'] = next((s.get('startsQuestBattle') for s in it['scenes'] if s.get('startsQuestBattle')), None)


_SAP = None


def sapphire():
    global _SAP
    if _SAP is None:
        _SAP = SR.load_methods()
    return _SAP


def completing_targets(st_):
    if not st_ or st_['type'] not in COMPLETING_TYPES:
        return set()
    return {x.get('id') for x in st_.get('actors', []) if x.get('role') in COMPLETING_ROLES and x.get('kind') in ('ENpcResident', 'EObj')}


def is_completing(it, step_by_seq):
    st_ = step_by_seq.get(it['sequence'])
    kind_ = it['actor'].get('listenerKind')
    return bool(st_) and kind_ in ('offer', 'npc', 'eobj') and (kind_ == 'offer' or it['actor']['id'] in completing_targets(st_))


def category(Q, ref, it, unit, basis, created):
    """confirmed = the old DP head equals the forced head (two methods agree); changed / created otherwise.  sapphire = agreement of the
    forced head with the Sapphire 3.3 reference trigger table (None when the reference has no entry for that actor / sequence)"""
    if 'define' in basis[0]:
        cat = 'define'
    elif created:
        cat = 'created'
    else:
        cat = 'confirmed' if unit['head'] == it.get('headScene') else 'changed'
    agree = ref_has(ref, it['actor']['id'], it['sequence'], unit['head']) if ref is not None else None
    return cat, agree


def promote(cat, agree, basis):
    """IC-E25C-SCENE-2: promote to order-exact (the front's min rank) when
       - define (client Lua scene define, MEASURED-static), or
       - confirmed (event-order rule and the old alignment agree) and the reference does not contradict, or
       - changed / created and the Sapphire reference agrees.
    Everything else keeps its old confidence with e25cCandidate (live measurement list)."""
    if cat == 'define':
        return True
    if cat == 'confirmed':
        return agree is not False
    return agree is True


def label_of(basis):
    return 'client-sheet (slot) + client-lua-static (scene, %s) ; E25-C static refinement' % (
        'scene define, MEASURED-static' if 'define' in basis[0] else 'event order IsAcceptEvent/listener rows, INFERRED rule validated by leave-one-out')


def refine(q):
    """returns (new map doc or None if unchanged, list of changes)"""
    Q = Quest(q)
    rec = records().get(str(q))
    res, why = Q.assign() if (Q.events or Q.defs) else ({}, 'no events')
    import build_scenes as BS
    doc = copy.deepcopy(Q.map)
    refreshed = BS.apply_prompt_evidence(doc, q, Q.lua, Q.vals)
    if res is None:
        return (doc if refreshed else None), [dict(questId=q, skipped=why)]
    changes = []
    ref = ref_key(sapphire(), q, rec) if rec else None
    step_by_seq = {x['seq']: x for x in rec['steps'] if x.get('seq') is not None} if rec else {}
    used = {it['headScene'] for it in doc['interactions'] if RANK.get(it['confidence'], 0) >= 2}
    # 1. re-derive order-dp / none interactions
    for it in doc['interactions']:
        if it['confidence'] not in ('order-dp', 'none'):
            continue
        k = Q.key(it)
        if k not in Q.ev_pos or Q.ev_pos[k] not in res:
            continue
        u, basis = res[Q.ev_pos[k]]
        unit = Q.units[u]
        if unit['head'] in used:
            changes.append(dict(questId=q, seq=it['sequence'], define=k[1], skipped='forced unit already owned by a confident interaction'))
            continue
        if unit['empty'] and it['actor'].get('listenerKind') == 'npc' and is_completing(it, step_by_seq):
            changes.append(dict(questId=q, seq=it['sequence'], define=k[1], skipped='forced unit is an empty handler for a completing NPC step'))
            continue
        cat, agree = category(Q, ref, it, unit, basis, created=False)
        cand = dict(headScene=unit['head'], scenes=unit['scenes'], basis=basis, category=cat, sapphire=agree)
        changes.append(dict(questId=q, seq=it['sequence'], define=k[1], previous=it['headScene'], previousConfidence=it['confidence'], now=unit['head'], basis=basis[0], category=cat, sapphire=agree,
                            promoted=promote(cat, agree, basis)))
        if not changes[-1]['promoted']:
            it['e25cCandidate'] = cand      # kept at its old confidence; live measurement list
            continue
        prev = dict(headScene=it['headScene'], scenes=[x['scene'] for x in it['scenes']], confidence=it['confidence'], basis=it['basis'])
        if unit['head'] != it['headScene'] or [x['scene'] for x in it['scenes']] != unit['scenes']:
            set_unit(Q, it, unit)
        it['confidence'] = 'order-exact'; it['basis'] = basis + ['e25c:' + cat] + (['reference:sapphire-3.3-agrees'] if agree else []); it['label'] = label_of(basis); it['e25cPrevious'] = prev
        used.add(unit['head'])
    # 2. listener slots the DP left without a scene (noScene) whose event is forced
    names = {}
    if rec:
        for key_ in ('issuer', 'receiver'):
            o = rec.get(key_) or {}
            if o.get('id'):
                names[o['id']] = o.get('name')
        for st_ in rec['steps']:
            for a_ in st_.get('actors', []):
                if a_.get('id') and a_.get('name'):
                    names.setdefault(a_['id'], a_['name'])
    keep = []
    for ns in doc.get('noScene', []):
        a = ns['actor']
        k = Q.key(dict(sequence=ns['sequence'], actor=a))
        if a.get('listenerKind') in ('npc', 'eobj') and k in Q.ev_pos and Q.ev_pos[k] in res and Q.units[res[Q.ev_pos[k]][0]]['head'] not in used:
            u, basis = res[Q.ev_pos[k]]
            probe = dict(sequence=ns['sequence'], actor=dict(id=a['id'], listenerKind=a['listenerKind']))
            if Q.units[u]['empty'] and a['listenerKind'] == 'npc' and is_completing(probe, step_by_seq):
                changes.append(dict(questId=q, seq=ns['sequence'], define=k[1], skipped='created: forced unit is an empty handler for a completing NPC step'))
                keep.append(ns); continue
            cat, agree = category(Q, ref, probe, Q.units[u], basis, created=True)
            if not promote(cat, agree, basis):
                ns['e25cCandidate'] = dict(headScene=Q.units[u]['head'], scenes=Q.units[u]['scenes'], basis=basis, category=cat, sapphire=agree)
                changes.append(dict(questId=q, seq=ns['sequence'], define=k[1], previous=None, previousConfidence='no-scene', now=Q.units[u]['head'], basis=basis[0], created=True,
                                    category=cat, sapphire=agree, promoted=False))
                keep.append(ns); continue
            basis = basis + ['e25c:' + cat] + (['reference:sapphire-3.3-agrees'] if agree else [])
            it = dict(sequence=ns['sequence'], actor=dict(id=a['id'], define=k[1], name=a.get('name') or names.get(a['id']), listenerKind=a['listenerKind'], listenerRow=None, condition=None),
                      trigger={'npc': 'talk', 'eobj': 'interact-eobj'}[a['listenerKind']], stepType=ns.get('stepType'), confidence='order-exact', basis=basis,
                      alignCost=None, completesStep=False, nextSequenceOnComplete=None, tradeItems=[], label=label_of(basis), e25cCreated=True)
            set_unit(Q, it, Q.units[u])
            used.add(it['headScene'])
            doc['interactions'].append(it)
            changes.append(dict(questId=q, seq=ns['sequence'], define=k[1], previous=None, previousConfidence='no-scene', now=it['headScene'], basis=basis[0], created=True,
                                category=cat, sapphire=agree, promoted=True))
        else:
            keep.append(ns)
    doc['noScene'] = keep
    # 3. completing flag (build_scenes rule + area-target role) and readiness
    seqs = [x['seq'] for x in rec['steps'] if x.get('seq') is not None] if rec else []
    flips = 0
    for it in doc['interactions']:
        if is_completing(it, step_by_seq) and not it.get('completesStep'):
            it['completesStep'] = True
            ntg = len(completing_targets(step_by_seq.get(it['sequence'])))
            i = seqs.index(it['sequence'])
            it['nextSequenceOnComplete'] = (seqs[i + 1] if i + 1 < len(seqs) else None) if ntg == 1 else None
            it['e25cCompletesBy'] = 'role area-target (E25-C)' + ('' if ntg == 1 else '; one of %d targets: the step advances by the rules ToDo count, not by this scene' % ntg)
            flips += 1
    miss, weak = [], []
    for st_ in (rec['steps'] if rec else []):
        if st_.get('seq') is None or st_['type'] not in NEED_TYPES:
            continue
        ms = [m for m in doc['interactions'] if m['sequence'] == st_['seq'] and m.get('completesStep')]
        if st_['type'] == 'quest-battle':
            ms = [m for m in doc['interactions'] if m.get('startsQuestBattle') or m.get('trigger') == 'duty-entry']
            if not ms:
                miss.append(st_['seq'])
            elif max(RANK.get(m['confidence'], 0) for m in ms) < 2:
                weak.append(st_['seq'])
            continue
        # E25-C: every completing target of the step needs a mapping (a step with four EObj targets is not ready with one)
        tg = completing_targets(st_) if st_['seq'] != 0 else set()
        have = {m['actor']['id'] for m in ms}
        if not ms or (tg - have and st_['seq'] != 0):
            miss.append(st_['seq'])
        elif min(max(RANK.get(m['confidence'], 0) for m in ms if m['actor']['id'] == a) for a in (have if st_['seq'] == 0 else tg)) < 2:
            weak.append(st_['seq'])
    before = dict(doc['readiness'])
    doc['readiness'].update(stepsWithoutMapping=miss, stepsWithOrderDpOnly=weak, mappedForPlay=not miss and not weak, mappedButUnconfirmed=not miss and bool(weak))
    doc['interactions'].sort(key=lambda m: (m['sequence'] == 255, m['sequence'], m['actor'].get('listenerRow') if m['actor'].get('listenerRow') is not None else -1))
    if not refreshed and not any('now' in c for c in changes) and not flips and before == doc['readiness']:
        return None, changes
    doc['e25cStaticRefinement'] = dict(tool='work/e25c/tools/scene_event_order.py', refined=sum(1 for c in changes if 'now' in c and not c.get('created')),
                                       created=sum(1 for c in changes if c.get('created')), completesStepByAreaTarget=flips, readinessBefore=before,
                                       rules=['scene defines SEQ_<s>_<ACTOR|EOBJECT>k (MEASURED-static)', 'event order: IsAcceptEvent chain, listener rows where the chain omits a sequence (INFERRED, leave-one-out 99.4%)',
                                              'instance-entry steps outside the scene gate (IC-E25C-SCENE-1)', 'completesStep also for role area-target'],
                                       note='see e25cPrevious / e25cCreated per interaction')
    return doc, changes


def atomic_json(path, obj):
    tmp = path + '.e25c.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def apply(write=False):
    os.makedirs(OUT + 'scenes', exist_ok=True); os.makedirs(OUT + 'scenes-before', exist_ok=True)
    allc, changed, held = [], [], []
    _b = OUT + 'playable-before-e25c.json'   # pinned pre-install list (the quests the live front already played)
    LISTED = {x['questId'] for x in json.load(open(_b if os.path.exists(_b) else ROOT + '/data/original-client/quests/playable.json', encoding='utf-8'))['quests']} if write else set()
    for q in all_ids():
        if not SM.load_scene(q):
            continue
        doc, ch = refine(q)
        allc += ch
        if doc is None:
            continue
        changed.append(q)
        atomic_json(OUT + 'scenes/%d.json' % q, doc)
        if write and q in LISTED:
            held.append(q)       # the live front plays this quest already: not replaced (for-A.md lists them)
            continue
        if write:
            src = MAPS + '%d.json' % q
            if not os.path.exists(OUT + 'scenes-before/%d.json' % q):
                shutil.copy2(src, OUT + 'scenes-before/%d.json' % q)
            atomic_json(src, doc)
    c = collections.Counter(('created' if x.get('created') else 'changed' if x.get('now') != x.get('previous') else 'confirmed') if 'now' in x else 'skipped' for x in allc)
    json.dump(dict(changedFiles=changed, notInstalledListedQuests=held, counts=dict(c), changes=allc), open(OUT + 'scene-event-order-changes.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('files', len(changed), dict(c), 'written' if write else '(dry run)')


MODE = 'merged'
FIRST_RULE = None   # 'first' rule measured at 110/145 by leave-one-out: not used
if __name__ == '__main__':
    if '--table-only' in sys.argv:
        MODE = 'table'
    for a in sys.argv:
        if a.startswith('--first='):
            FIRST_RULE = {'off': None}.get(a[8:], a[8:])
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'eval'
    if cmd == 'eval':
        evaluate()
    elif cmd == 'apply':
        apply('--write' in sys.argv)
