#!/usr/bin/env python3
"""E28 quest-var-sync: per-quest quest-variable table data/original-client/quests/quest-vars.json from the local quest Lua static decode.

Spec: work/e28/specs/quest-var-sync.md (sections 4, 12). Reads only local files (no network, nothing written outside the output):
  data/story/scenes/<id>.json                    client-lua-static hooks IsAnnounce / IsAcceptEvent / GetTodoArgs, defines, scenes
  data/original-client/quests/scenes/<id>.json   scene map: interactions, unusedScenes, eventItemVars
  quest definitions                              playable.json, e27-*/<id>.json (integrated lane definitions), trial/<id>.json,
                                                 definitions-e25d.json (first hit wins; the source is recorded per quest)
  trade-multi.json, intro-tour.json              rows that own the same nibbles (copied/compared, never overridden)
  work/e27/lanes/arr-quest-status-v2.json        the 521 2.0 quest ids (scope)
Every input is recorded with its SHA-256 in the source export's line endings, stable
across Windows and LF checkouts. See quest-vars-source-eol.json. No output file
is used to determine an input fingerprint.

    python tools/story/build_quest_vars.py            # write the table
    python tools/story/build_quest_vars.py --check    # exit 1 when the file on disk differs from a fresh build
    python tools/story/build_quest_vars.py --stats    # print the spec section 12 counts

Labels: target gates, ToDo maxima and event-item nibbles are client-lua-static; "per target nibble set on credit", item seeds, the repeat
scene rule and the completion rule 8 are INFERRED (spec section 4). Nothing here was observed in the client.
"""
import argparse
import glob
import hashlib
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
QDIR = os.path.join(ROOT, 'data', 'original-client', 'quests')
LUA_DIR = os.path.join(ROOT, 'data', 'story', 'scenes')
MAP_DIR = os.path.join(QDIR, 'scenes')
OUT = os.path.join(QDIR, 'quest-vars.json')
SCOPE = os.path.join(ROOT, 'work', 'e27', 'lanes', 'arr-quest-status-v2.json')
RECORD_DIRS = [os.path.join(ROOT, 'data', 'story', 'msq', 'quests'), os.path.join(ROOT, 'data', 'story', 'quests', 'quests')]   # itemsUsed (local-sheet)
UI8 = ['UI8AL', 'UI8AH', 'UI8BL', 'UI8BH', 'UI8CL', 'UI8CH', 'UI8DL', 'UI8DH', 'UI8EL', 'UI8EH', 'UI8FL', 'UI8FH']
SERVED_STEP = {'talk', 'use-emote', 'interact-eobj', 'deliver-item'}
REPEAT_KINDS = {'turn', 'wait', 'animation', 'talk', 'return'}

SEQ_RE = re.compile(r'GetQuestSequence\([^)]*\)\)\s*==\s*SEQ_(\w+)')
TARGET_RE = re.compile(r'\bp[34]\s*==\s*([A-Z]+\d+)\b')
GATE_RE = re.compile(r'\b(\d+)\s*<=\s*p1:GetQuestUI8([A-F][LH])\(')
ANY_VAR_RE = re.compile(r'GetQuestUI8([A-F][LH])\(')
BIT_RE = re.compile(r'GetQuestBitFlag')


def rel(p):
    return os.path.relpath(p, ROOT).replace(os.sep, '/')


def source_bytes(raw, lf):
    """Restore just the reviewed newline convention. Preserve every other byte."""
    normalized = raw.replace(b'\r\n', b'\n')
    if b'\r' in normalized or (raw != normalized and raw.count(b'\r\n') != normalized.count(b'\n')):
        raise ValueError('quest-vars input has mixed line endings or a bare CR')
    return normalized if lf else normalized.replace(b'\n', b'\r\n')


def source_fingerprints(paths):
    """The original export mixed LF and CRLF within 17 JSON directories.

    To update the profile, inspect the *source export* for the reviewed revision,
    without checkout conversion. Sort the relative paths and hash one path per LF.
    For each directory use LF when LF files outnumber CRLF files, otherwise CRLF.
    List only opposite file names in exceptions. Single-line files vote neither
    way. Review the path set and profile digest before changing the pin. Never
    reconstruct this profile from the generated table.
    """
    with open(os.path.join(os.path.dirname(__file__), 'quest-vars-source-eol.json'), 'rb') as f:
        raw = source_bytes(f.read(), True)
    if hashlib.sha256(raw).hexdigest() != 'c4505c4a81607377a2a79677207dc356e30426eaf5583ed7b42f09fb891dd57e':
        raise ValueError('review quest-vars source newline profile')
    profile = json.loads(raw)
    ordered = sorted(paths)
    stamp = hashlib.sha256(''.join(p + '\n' for p in ordered).encode('utf8')).hexdigest()
    if len(ordered) != profile['sourceCount'] or stamp != profile['sourcePathsSha256']:
        raise ValueError('quest-vars source set differs from the reviewed export, check for missing inputs')
    lf_dirs = set(profile['lfDirectories'])
    reverse = {folder + '/' + name for folder, names in profile['exceptions'].items() for name in names}
    result = {}
    for path in ordered:
        lf = (path.rpartition('/')[0] in lf_dirs) != (path in reverse)
        with open(os.path.join(ROOT, path), 'rb') as f:
            result[path] = hashlib.sha256(source_bytes(f.read(), lf)).hexdigest()
    return result


def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def strip_negated(cond):
    """Remove `not (...)` groups (balanced parentheses) so only the positive conjuncts remain."""
    out, i = [], 0
    while i < len(cond):
        if cond.startswith('not (', i):
            depth, j = 0, i + 4
            while j < len(cond):
                if cond[j] == '(':
                    depth += 1
                elif cond[j] == ')':
                    depth -= 1
                    if depth == 0:
                        break
                j += 1
            i = j + 1
            continue
        out.append(cond[i])
        i += 1
    return ''.join(out)


def seq_value(tok):
    if tok == 'FINISH':
        return 255
    return int(tok) if tok.isdigit() else None


def hook_rows(lua, name):
    """[(seq, define, result, gate (var, threshold) | None, unparsed)] of one target hook."""
    rows = []
    for st in (lua.get('hooks', {}).get(name) or {}).get('steps', []):
        cond = st.get('condition')
        args = st.get('args') or []
        if not cond or not args or not isinstance(args[0], bool):
            continue
        pos = strip_negated(cond)
        sm = SEQ_RE.search(pos)
        tm = TARGET_RE.findall(pos)
        if not sm or len(tm) != 1:
            continue
        seq = seq_value(sm.group(1))
        gates = GATE_RE.findall(pos)
        other = [v for v in ANY_VAR_RE.findall(pos)]
        unparsed = (len(gates) != len(other)) or bool(BIT_RE.search(pos)) or len(gates) > 1
        gate = ('UI8' + gates[0][1], int(gates[0][0])) if len(gates) == 1 else None
        rows.append((seq, tm[0], bool(args[0]), gate, unparsed))
    return rows


def todo_args(lua):
    """{index: (var, max)} from GetTodoArgs (client-lua-static); index from `p2 == N`."""
    out = {}
    for st in (lua.get('hooks', {}).get('GetTodoArgs') or {}).get('steps', []):
        cond = st.get('condition') or ''
        args = st.get('args') or []
        m = re.search(r'\bp2\s*==\s*(\d+)', strip_negated(cond))
        if not m or len(args) != 2 or not isinstance(args[0], dict):
            continue
        vm = ANY_VAR_RE.search(args[0].get('expr') or '')
        if vm and isinstance(args[1], int):
            out[int(m.group(1))] = ('UI8' + vm.group(1), int(args[1]))
    return out


def arr_lanes():
    # This table covers ARR only. Expansion drafts must not enter either the
    # definition lookup or the input digest before explicit promotion.
    for folder in sorted(glob.glob(os.path.join(QDIR, 'e27-*'))):
        if not re.match(r'^e27-(?:x-)?(?:hw|sb|shb|ew|dt)-', os.path.basename(folder).lower()):
            yield folder


def definition_sources():
    srcs = [('playable.json', {q['questId']: q for q in load(os.path.join(QDIR, 'playable.json'))['quests']})]
    for d in arr_lanes():
        # Class/job, unlock and side lane files are review evidence. Keep their input hashes, but
        # consume a definition only after promotion to trial/ or playable.json.
        if os.path.basename(d).lower().startswith(('e27-class-', 'e27-job-', 'e27-doh-', 'e27-gap-unlock-', 'e27-side-')):
            continue
        m = {}
        for f in sorted(glob.glob(os.path.join(d, '*.json'))):
            try:
                q = load(f)
            except ValueError:
                continue
            if isinstance(q, dict) and isinstance(q.get('questId'), int) and 'steps' in q:
                m[q['questId']] = q
        if m:
            srcs.append((rel(d) + '/', m))
    m = {}
    for f in sorted(glob.glob(os.path.join(QDIR, 'trial', '*.json'))):
        q = load(f)
        if isinstance(q, dict) and isinstance(q.get('questId'), int) and 'steps' in q:
            m[q['questId']] = q
    srcs.append(('trial/', m))
    srcs.append(('definitions-e25d.json', {q['questId']: q for q in load(os.path.join(QDIR, 'definitions-e25d.json'))['quests']}))
    return srcs


def find_def(srcs, qid):
    for name, m in srcs:
        if qid in m:
            return name, m[qid]
    return None, None


def step_of(defn, seq):
    for s in (defn or {}).get('steps', []):
        if s.get('seq') == seq:
            return s
    return None


def prev_step(defn, seq):
    seqs = [s['seq'] for s in (defn or {}).get('steps', [])]
    if seq not in seqs:
        return None
    i = seqs.index(seq)
    return defn['steps'][i - 1] if i > 0 else None


def eobj_ids(st):
    out = []
    for t in (st or {}).get('targetEobj') or []:
        if isinstance(t, int):
            out.append(t)
        elif isinstance(t, dict):
            v = t.get('eobjId', t.get('eobjBaseId'))
            if isinstance(v, int):
                out.append(v)
    return out


def sheet_counters(st):
    """Counters the step already owns: kill counters and the sheet ToDo counter with qty > 1."""
    owned = {k.get('counter') for k in (st or {}).get('kills', []) if k.get('counter')}
    best = None
    for t in (st or {}).get('todos') or []:
        if (t.get('qty') or 0) > 1 and t.get('counter') in UI8 and (best is None or t['qty'] > best[1]):
            best = (t['counter'], t['qty'])
    if best:
        owned.add(best[0])
    return owned, best


def lua_scene(lua, n):
    for sc in lua.get('scenes', []):
        if sc.get('scene') == n:
            return sc
    return None


def speakers(lua, nums):
    out = set()
    for n in nums:
        sc = lua_scene(lua, n)
        for st in (sc or {}).get('steps', []):
            if st.get('kind') == 'talk' and st.get('speakerKey'):
                out.add(st['speakerKey'])
    return out


def trade_count(lua, scene_nums, item_define):
    total = 0
    for n in scene_nums:
        for st in (lua_scene(lua, n) or {}).get('steps', []):
            a = st.get('args') or []
            if st.get('method') == 'NpcTrade' and len(a) >= 5 and isinstance(a[3], dict) and a[3].get('define') == item_define and isinstance(a[4], int):
                total += a[4]
    return total


def finish_trade_count(lua, interactions, item):
    """A literal single EventItem row returned to the reward NPC. Ignore other sequences and ambiguous tables."""
    if len(interactions) != 1:
        return None
    trade = interactions[0]
    actor = (trade.get('actor') or {}).get('id')
    token = item.get('define')
    defs = lua.get('defines') or {}
    if not actor or not token or (defs.get(token) or {}).get('value') != item['eventItemId']:
        return None
    if not any(x.get('eventItemId') == item['eventItemId'] for x in trade.get('tradeItems') or []):
        return None
    matches = []
    hooks = lua.get('hooks') or {}
    info = hooks.get('GetNpcTradeItemInfo')
    if info is None and 'getNpcTradeItemInfo' in hooks:
        # Some clients use a lower-case helper. Require the actual hand-over
        # scene to call that helper, not just another scene in the same quest.
        heads = [s['scene'] for s in trade.get('scenes', []) if s.get('handsOverItems')]
        if len(heads) != 1:
            return None
        calls = [s for s in lua.get('scenes', []) if s.get('scene') == heads[0]]
        if len(calls) != 1 or not {'getNpcTradeItemInfo', 'NpcTrade'} <= {x.get('method') for x in calls[0]['steps']}:
            return None
        info = hooks['getNpcTradeItemInfo']
    for step in (info or {}).get('steps', []):
        gate = re.fullmatch(r'(?:not \(p2 == SEQ_\d+\) and )*p2 == SEQ_FINISH and p3 == (ACTOR\d+)', step.get('condition') or '')
        if not gate or (defs.get(gate[1]) or {}).get('value') != actor:
            continue
        args = step.get('args') or []
        if len(args) != 1 or not isinstance(args[0], dict):
            return None
        row = re.fullmatch(r'\{1=\{1=(ITEM\d+), 2=([1-9]\d*), 3=false, 4=0, 5=0, 6=0, 7=0, 8=0\}\}\[p1\]', args[0].get('expr') or '')
        if not row or row[1] != token or int(row[2]) > 15:
            return None
        matches.append(int(row[2]))
    return matches[0] if len(matches) == 1 else None


def envoy_letters(qid, lua, definition, event_vars):
    """Validate the two single-letter trades before inferring which letters are still held."""
    if qid not in (66043, 66064, 66082):
        return {}
    defs = lua['defines']
    trades = {}
    for step in lua['hooks']['GetNpcTradeItemInfo']['steps']:
        if not step.get('condition'):
            continue
        gate = re.fullmatch(r'(?:not \(p2 == SEQ_\d+\) and )*p2 == SEQ_(5|FINISH) and p3 == (ACTOR\d+)', step['condition'])
        if not gate:
            raise ValueError('unexpected envoy trade condition')
        seq = 5 if gate[1] == '5' else 255
        actor = defs[gate[2]]['value']
        token = 'ITEM0' if seq == 5 else 'ITEM1'
        literal = '{1={1=%s, 2=1, 3=false, 4=0, 5=0, 6=0, 7=0, 8=0}}[p1]' % token
        if (seq in trades or step['args'] != [dict(expr=literal)] or
                [x['enpcBaseId'] for x in step_of(definition, seq)['targetEnpc']] != [actor]):
            raise ValueError('unexpected envoy recipient or amount')
        trades[seq] = defs[token]['value']
    if set(trades) != {5, 255} or trades[5] == trades[255]:
        raise ValueError('incomplete envoy trade pair')
    seeds = {}
    for seq in (*range(1, 9), 255):
        # Do not move ITEM1 to BH on the Ul'dah route: the script still reads BL.
        visible = {x['eventItemId']: x['var'] for x in event_vars[seq]}
        expected = {trades[5]: 'UI8BH', trades[255]: 'UI8BL'} if seq <= 5 or qid == 66064 else {trades[255]: 'UI8BH'}
        if visible != expected:
            raise ValueError('unexpected envoy item variables')
        for item in visible:
            seeds[seq, item] = int(seq <= 5 or item == trades[255])
    return seeds


def exchange_pair(qid, lua, definition, event_vars, interactions):
    """In these two exchanges the outgoing item is replaced before the report."""
    if qid not in (65808, 65839):
        return {}
    defs = lua['defines']
    items = [defs[t]['value'] for t in ('ITEM0', 'ITEM1')]
    if items != ([2000461, 2000462] if qid == 65808 else [2000199, 2000238]):
        raise ValueError('review exchange items')
    if [s['seq'] for s in definition['steps']] != [0, 1, 255]:
        raise ValueError('review exchange sequence')
    trades = [x for x in interactions if x.get('handsOverItems')]
    if len(trades) != 2:
        raise ValueError('review exchange dialogue')
    seeds = {}
    for i, seq in enumerate((1, 255)):
        token = 'ITEM%d' % i
        actor = 'ACTOR1' if not i else ('ACTOR0' if qid == 65808 else 'ACTOR2')
        npc = defs[actor]['value']
        trade, = [x for x in trades if x['sequence'] == seq]
        if trade['actor']['id'] != npc or [t['enpcBaseId'] for t in step_of(definition, seq)['targetEnpc']] != [npc]:
            raise ValueError('review exchange recipient')
        scene, = [s['scene'] for s in trade['scenes'] if s.get('handsOverItems')]
        steps, = [s['steps'] for s in lua['scenes'] if s['scene'] == scene]
        args, = [s['args'] for s in steps if s.get('method') == 'NpcTrade']
        if args[:3] != [dict(define='NPC_TRADE_INVENTORY_MODE_EVENT'), None, None]:
            raise ValueError('review exchange mode')
        if qid == 65839:
            if args[3:] != [dict(define=token), 1, False]:
                raise ValueError('review voucher trade')
        else:
            gate = 'not (p2 == SEQ_0) and ' + ('p2 == SEQ_1' if not i else 'not (p2 == SEQ_1) and p2 == SEQ_FINISH')
            literal = '{1={1=%s, 2=1, 3=false, 4=0, 5=0, 6=0, 7=0, 8=0}}[p1]' % token
            desc, = [s for s in lua['hooks']['GetNpcTradeItemInfo']['steps'] if s.get('condition') == gate + ' and p3 == ' + actor]
            if args[3:] != [1] or desc['args'] != [dict(expr=literal)] or not any(s.get('method') == 'SetNpcTradeItem' for s in steps):
                raise ValueError('review materia trade')
        if {x['eventItemId']: x['var'] for x in event_vars[seq]} != {items[0]: 'UI8BH', items[1]: 'UI8BL'}:
            raise ValueError('review exchange variables')
        for item in items:
            seeds[seq, item] = int(item == items[i])
    return seeds


def milkroot_items(qid, lua, definition, event_vars, interactions):
    """66246 uses the liquid at the site, then trades only the recovered milkroot."""
    if qid != 66246:
        return {}
    stage = step_of(definition, 2)
    if (stage['type'] != 'kill' or {(x['eobjId'], x['levelRow']) for x in stage['targetEobj']} != {(2001902,4268415)}
            or [x['eventEnemy']['levelRow'] for x in stage['kills']] != [4277224]):
        raise ValueError('review milkroot site')
    usable = [(s.get('condition'), s['args']) for s in lua['hooks']['IsEventItemUsable']['steps'] if s['args']]
    if usable != [('p1:GetQuestSequence(p0:GetQuestId()) == SEQ_2 and p3 == ITEM0', [True]), (None, [False])]:
        raise ValueError('review milkroot item use')
    trade = [x for x in interactions if x.get('sequence') == 255 and x.get('handsOverItems')]
    if (len(trade) != 1 or trade[0]['actor']['id'] != 1000540 or
            finish_trade_count(lua, trade, dict(define='ITEM1', eventItemId=2000831)) != 1):
        raise ValueError('review milkroot handover')
    result = {}
    for seq in (2, 255):
        if {(x['define'], x['eventItemId'], x['var']) for x in event_vars[seq]} != {
                ('ITEM0', 2000571, 'UI8BH'), ('ITEM1', 2000831, 'UI8BL')}:
            raise ValueError('review milkroot variables')
        result[seq, 2000571] = int(seq == 2)
        result[seq, 2000831] = int(seq == 255)
    return result


def crystal_items(qid, lua, ev):
    if qid == 69406:
        use = [x['condition'] for x in lua['hooks']['IsEventItemUsable']['steps'] if x['args']==[True]]
        if (len(use)!=2 or not use[0].endswith('== SEQ_2 and p2:GetBaseId() == EOBJECT0 and p3 == ITEM0') or
                not use[1].endswith('p2:GetLayoutId() == ENEMY0 and p3 == ITEM0') or
                [(x['eventItemId'],x['var']) for x in ev[2]] != [(2003019,'UI8BH'),(2003020,'UI8BL')] or
                [(x['eventItemId'],x['var']) for x in ev[255]] != [(2003020,'UI8BH')]):
            raise ValueError('review guardian item targets')
        return {(2,2003019):1,(2,2003020):0,(255,2003020):1}
    if qid == 66497:
        trade = [s for s in lua['hooks']['GetEventItems']['steps'] if (s.get('condition') or '').endswith(' == SEQ_3')]
        if len(trade)!=1 or trade[0]['args'] != [
                {'select': {'if':'p1:GetQuestUI8AL(p0:GetQuestId()) < 1','then':{'define':'ITEM0'},'else':{'define':'ITEM1'}}},
                {'expr':'p1:GetQuestUI8BH(p0:GetQuestId())'},False]:
            raise ValueError('review Aleport trade')
        if (lua['defines']['ITEM0']['value'],lua['defines']['ITEM1']['value']) != (2000745,2000843):
            raise ValueError('review Aleport items')
        ev.setdefault(3,[dict(define='ITEM0',var='UI8BH',eventItemId=2000745)])
        return {(2,2000745):1,(3,2000745):1,(255,2000843):1}
    if qid != 66492:
        return {}
    use = [x['condition'] for x in lua['hooks']['IsEventItemUsable']['steps'] if x['args']==[True]]
    if use != [f'p1:GetQuestSequence(p0:GetQuestId()) == SEQ_{i+1} and p2:GetBaseId() == EOBJECT{i} and p3 == ITEM{i}' for i in (0,1)]:
        raise ValueError('review crystal item targets')
    result = {}
    for seq, items in [(1,[(2000742,1),(2000837,1)]),(2,[(2000837,1),(2000838,0)]),(3,[(2000838,1)]),(255,[(2000838,1)])]:
        if [(x['eventItemId'],x['var']) for x in ev[seq]] != [(item,var) for (item,_),var in zip(items,('UI8BH','UI8BL'))]:
            raise ValueError('review crystal item slots')
        for item,count in items:
            result[seq,item]=count
    return result


def snow_evidence(qid, lua, ev):
    if qid != 66476:
        return {}
    trades = [s for s in lua['hooks']['GetNpcTradeItemInfo']['steps'] if s['args']]
    for row, (seq, actor, items) in zip(trades, [('1',1,['ITEM0']),('2',2,['ITEM0']),('FINISH',3,['ITEM0','ITEM1'])], strict=True):
        if (not row['condition'].endswith(f'p2 == SEQ_{seq} and p3 == ACTOR{actor}') or
                re.findall(r'\{1=(ITEM\d+), 2=1,', row['args'][0]['expr']) != items):
            raise ValueError('review appointment letter trades')
    result = {}
    for seq in (1,2,3,4,5,255):
        expected = [(2000866,'UI8BH')] + ([(2000945,'UI8BL')] if seq in (5,255) else [])
        if [(x['eventItemId'],x['var']) for x in ev[seq]] != expected:
            raise ValueError('review snow evidence slots')
        result[seq,2000866] = 1
    result[5,2000945] = 0
    result[255,2000945] = 1
    return result


def meal_items(qid, lua, ev):
    if qid != 66463:
        return {}
    choice = [s for s in lua['hooks']['GetEventItems']['steps'] if (s.get('condition') or '').endswith(' == SEQ_2')]
    if len(choice)!=1 or choice[0]['args'] != [
            {'select': {'if':'p1:GetQuestUI8AL(p0:GetQuestId()) < 1','then':{'define':'ITEM1'},'else':{'define':'ITEM2'}}},
            {'expr':'p1:GetQuestUI8BH(p0:GetQuestId())'},False]:
        raise ValueError('review raw meat to meal switch')
    trades = [s for s in lua['hooks']['GetNpcTradeItemInfo']['steps'] if s['args']]
    for row, (seq,actor,item) in zip(trades,[('2',0,1),('3',1,2),('3',2,2),('3',3,2),('FINISH',4,3)],strict=True):
        if (not row['condition'].endswith(f'p2 == SEQ_{seq} and p3 == ACTOR{actor}') or
                not row['args'][0]['expr'].startswith('{1={1=ITEM%d, 2=1,' % item)):
            raise ValueError('review meal trades')
    ev.setdefault(2,[dict(define='ITEM1',var='UI8BH',eventItemId=2000724)])
    for seq,expected in [(1,[(2000724,'UI8BH'),(2000961,'UI8BL')]),(2,[(2000724,'UI8BH')]),
                         (3,[(2000725,'UI8CH')]),(4,[(2000984,'UI8BH')]),(255,[(2000984,'UI8BH')])]:
        if [(x['eventItemId'],x['var']) for x in ev[seq]] != expected:
            raise ValueError('review meal variables')
    # Keep rule 5c for the three individual trades (including each tradeCount).
    return {(1,2000724):0,(1,2000961):1,(2,2000724):1,(4,2000984):0,(255,2000984):1}


def rosary_items(qid, lua, ev):
    if qid != 66447:
        return {}
    trades = [x for x in lua['hooks']['GetNpcTradeItemInfo']['steps'] if x['args']]
    for row, suffix in zip(trades, ('SEQ_4 and p3 == ACTOR2', 'SEQ_FINISH and p3 == ACTOR0'), strict=True):
        if not row['condition'].endswith(suffix) or not row['args'][0]['expr'].startswith('{1={1=ITEM0, 2=2,'):
            raise ValueError('review rosary trades')
    for seq, var in ((3,'UI8CH'),(4,'UI8BH'),(255,'UI8BH')):
        if [(x['eventItemId'],x['var']) for x in ev[seq]] != [(2000711,var)]:
            raise ValueError('review rosary variables')
    return {(3,2000711):0,(4,2000711):2,(255,2000711):2}


def letter_items(qid, lua, ev):
    if qid != 66426:
        return {}
    if (lua['defines']['ITEM0']['value'] != 2000697 or
            any([(x['eventItemId'], x['var']) for x in ev[seq]] != [(2000697, 'UI8BH')] for seq in (1,255)) or
            any(step['method'] == 'NpcTrade' for scene in lua['scenes'] for step in scene['steps'])):
        raise ValueError('review Francel letter timing or trade')
    return {(1,2000697):0, (255,2000697):1}


def investigation_items(qid, lua, ev):
    if qid != 66054:
        return {}
    trades = [x for x in lua['hooks']['GetNpcTradeItemInfo']['steps'] if x['args']]
    if (lua['defines']['ENEMY0']['value'] != 4296987 or lua['defines']['ITEM0']['value'] != 2000850
            or len(trades) != 1 or not trades[0]['condition'].endswith('p2 == SEQ_FINISH and p3 == ACTOR1')
            or not trades[0]['args'][0]['expr'].startswith('{1={1=ITEM0, 2=1,')):
        raise ValueError('review investigation trade')
    for seq in (1,2,255):
        if [(x['eventItemId'], x['var']) for x in ev[seq]] != [(2000850, 'UI8BH')]:
            raise ValueError('review investigation variable')
    return {(1,2000850):0, (2,2000850):1, (255,2000850):1}


def funeral_items(qid, lua, event_vars):
    if qid != 66412:
        return {}
    trades = [x for x in lua['hooks']['GetNpcTradeItemInfo']['steps'] if x['args']]
    for row, (seq, items) in zip(trades, [(3,[('0','4')]), (5,[('1','3'),('2','1')])], strict=True):
        if (not row['condition'].endswith(f'p2 == SEQ_{seq} and p3 == ACTOR17') or
                re.findall(r'1=ITEM(\d+), 2=(\d+),', row['args'][0]['expr']) != items):
            raise ValueError('review funeral trade amounts')
    result = {}
    for seq, expected in [(2,[(2000685,'UI8BH',0)]), (3,[(2000685,'UI8BH',4)]),
                          (4,[(2000686,'UI8CL',0),(2001067,'UI8DH',0)]),
                          (5,[(2000686,'UI8BH',1),(2001067,'UI8BL',3)])]:
        if [(x['eventItemId'],x['var']) for x in event_vars[seq]] != [(i,v) for i,v,_ in expected]:
            raise ValueError('review funeral item mapping')
        for item, _, held in expected:
            result[seq,item] = held
    return result


def watch_items(qid, lua, event_vars):
    if qid != 69403:
        return {}
    # GetEventItems lists possible items, including the result of each exchange.
    # The journal and next sequence show which of these are held on entry.
    ids = [2003014, 2003012, 2003013, 2003015]
    for n, item in enumerate(ids):
        if lua['defines'][f'ITEM{n}']['value'] != item:
            raise ValueError('review watch item definitions')
    trades = [x for x in lua['hooks']['getNpcTradeItemInfo']['steps'] if x['args']]
    # FINISH has a trailing ITEM2, but scene 7 calls NpcTrade with one slot.
    calls = []
    for scene in lua['scenes']:
        steps = scene['steps']
        if any(x['method']=='getNpcTradeItemInfo' for x in steps):
            calls.extend((scene['scene'], x['args'][-1]) for x in steps if x['method']=='NpcTrade')
    if calls != [(2,1),(4,2),(7,1)]:
        raise ValueError('review watch trade slots')
    for row, (seq, actor, items) in zip(trades, [('1',1,[0]), ('2',0,[1,2]), ('FINISH',2,[3,2])], strict=True):
        if (not row['condition'].endswith(f'p2 == SEQ_{seq} and p3 == ACTOR{actor}') or
                re.findall(r'1=ITEM(\d+), 2=1,', row['args'][0]['expr']) != [str(i) for i in items]):
            raise ValueError('review watch trade sequence')
    result = {}
    for seq, slots, held in [(1,[1,2,0],[0]), (2,[1,2,3],[1,2]), (255,[3],[3])]:
        expected = [(f'ITEM{i}', ids[i], var) for i,var in zip(slots, ('UI8BH','UI8BL','UI8CH'))]
        if [(x['define'],x['eventItemId'],x['var']) for x in event_vars[seq]] != expected:
            raise ValueError('review watch variable mapping')
        for i in slots:
            result[seq,ids[i]] = int(i in held)
    return result


def vineyard_items(qid, lua, event_vars):
    if qid != 66386:
        return {}
    # The scene mapper skips the conditional ITEM1 / ITEM2 expression. On entry
    # UI8AL is clear. The confirmed exchange goes directly to SEQ_FINISH.
    choice = [x for x in lua['hooks']['GetEventItems']['steps'] if (x.get('condition') or '').endswith(' == SEQ_3')]
    if len(choice)!=1 or choice[0]['args'] != [
            {'select': {'if': 'p1:GetQuestUI8AL(p0:GetQuestId()) < 1', 'then': {'define':'ITEM1'}, 'else': {'define':'ITEM2'}}},
            {'expr':'p1:GetQuestUI8BH(p0:GetQuestId())'}, False]:
        raise ValueError('review vineyard item switch')
    trades = [x for x in lua['hooks']['GetNpcTradeItemInfo']['steps'] if x['args']]
    for row, (seq, actor, token) in zip(trades, [('1','ACTOR1','ITEM0'), ('3','ACTOR0','ITEM1'), ('FINISH','ACTOR2','ITEM2')], strict=True):
        if (not row['condition'].endswith(f'p2 == SEQ_{seq} and p3 == {actor}') or
                row['args'][0]['expr'] != '{1={1=%s, 2=1, 3=false, 4=0, 5=0, 6=0, 7=0, 8=0}}[p1]' % token):
            raise ValueError('review vineyard trades')
    event_vars.setdefault(3, [dict(define='ITEM1', var='UI8BH', eventItemId=2000658)])
    result = {}
    for seq, token, item, held in [(1,'ITEM0',2000946,1),(2,'ITEM1',2000658,0),(3,'ITEM1',2000658,1),(255,'ITEM2',2000659,1)]:
        if lua['defines'][token]['value'] != item or [(x['define'],x['eventItemId'],x['var']) for x in event_vars[seq]] != [(token,item,'UI8BH')]:
            raise ValueError('review vineyard variables')
        result[seq,item] = held
    return result


def egg_items(qid, lua, event_vars, interactions):
    if qid != 69401:
        return {}
    # EOBJECT1 shares the area but is not announced. The trade asks for exactly one egg.
    trade = [x for x in interactions if x.get('sequence') == 3 and x.get('handsOverItems')]
    rows = [s for s in lua['hooks']['getNpcTradeItemInfo']['steps'] if s['args']]
    if (len(trade)!=1 or trade[0]['actor']['id']!=1006279 or len(rows)!=1 or
            not rows[0]['condition'].endswith('p2 == SEQ_3 and p3 == ACTOR0') or
            rows[0]['args'][0]['expr'] != '{1={1=ITEM0, 2=1, 3=false, 4=0, 5=0, 6=0, 7=0, 8=0}}[p1]' or
            lua['defines']['ITEM0']['value']!=2003010):
        raise ValueError('review adamantoise handover')
    for seq in (2, 3):
        if [(x['eventItemId'], x['var']) for x in event_vars[seq]] != [(2003010, 'UI8BH')]:
            raise ValueError('review adamantoise item count')
    return {(2, 2003010): 0, (3, 2003010): 1}


def coast_items(qid, lua, definition, event_vars, interactions):
    """One shared slot changes meaning from bait to the recovered quest item."""
    routes = {66348: (1, 2002035, 2000636, 2000637, 1006266),
              66357: (1, 2002044, 2000643, 2000644, 1004917),
              66358: (2, 2002046, 2000645, 2000833, 1004917)}
    if qid not in routes:
        return {}
    first, obj, bait, loot, npc = routes[qid]
    use = [(x.get('condition'), x['args']) for x in lua['hooks']['IsEventItemUsable']['steps'] if x['args']]
    if use != [(f'p1:GetQuestSequence(p0:GetQuestId()) == SEQ_{first} and p2:GetBaseId() == EOBJECT0 and p3 == ITEM0', [True]),
               (None, [False])] or set(eobj_ids(step_of(definition, first))) != {obj}:
        raise ValueError('review coast bait placement')
    trade = [x for x in interactions if x.get('sequence') == 255 and x.get('handsOverItems')]
    if (len(trade) != 1 or trade[0]['actor']['id'] != npc or
            finish_trade_count(lua, trade, dict(define='ITEM1', eventItemId=loot)) != 1):
        raise ValueError('review coast report')
    result = {}
    for seq, token, item, held in [(first, 'ITEM0', bait, 1), (first+1, 'ITEM1', loot, 0), (255, 'ITEM1', loot, 1)]:
        if [(x['define'], x['eventItemId'], x['var']) for x in event_vars[seq]] != [(token, item, 'UI8BH')]:
            raise ValueError('review coast slot')
        result[seq, item] = held
    return result


def rock_items(qid, lua, definition, event_vars, interactions):
    """Distinguish the item used on the rock from the five pieces recovered."""
    if qid != 66323:
        return {}
    first, second = (step_of(definition, n) for n in (1, 2))
    # Only the trial replaces the first rock interaction with an item-use receipt.
    receipt = definition.get('trial', {}).get('switch') == 'OF_FLOATING'
    if (first['type'] != ('station-proof' if receipt else 'interact-eobj')
            or second['type'] != 'interact-eobj'
            or set(eobj_ids(first)) != {2001983}
            or sorted(eobj_ids(second)) != list(range(2001984, 2001989))):
        raise ValueError('review rock objectives')
    usable = [(s.get('condition'), s['args']) for s in lua['hooks']['IsEventItemUsable']['steps'] if s['args']]
    trade = [x for x in interactions if x.get('sequence') == 255 and x.get('handsOverItems')]
    if (usable != [('p1:GetQuestSequence(p0:GetQuestId()) == SEQ_1 and p3 == ITEM0', [True]), (None, [False])]
            or len(trade) != 1 or trade[0]['actor']['id'] != 1006241
            or finish_trade_count(lua, trade, dict(define='ITEM1', eventItemId=2000617)) != 5):
        raise ValueError('review rock use and handover')
    result = {}
    for seq, slots in [(1, ['UI8BH']), (2, ['UI8DH', 'UI8DL']), (255, ['UI8BH', 'UI8BL'])]:
        if {(x['define'], x['eventItemId'], x['var']) for x in event_vars[seq]} != {
                ('ITEM%d' % i, 2000616 + i, slot) for i, slot in enumerate(slots)}:
            raise ValueError('review rock variables')
        for i in range(len(slots)):
            result[seq, 2000616 + i] = int(seq == 1) + 5 * int(seq == 255 and i == 1)
    return result


def burial_item(qid, lua, definition, event_vars):
    """One carried item at the placement step, followed by a separate burial object."""
    if qid != 66156:
        return {}
    item = 2000517
    hooks = lua['hooks']
    gate = 'p1:GetQuestSequence(p0:GetQuestId()) == SEQ_2 and p3 == ITEM0'
    usable = [(s.get('condition'), s['args']) for s in hooks['IsEventItemUsable']['steps'] if s['args']]
    if (lua['defines']['ITEM0']['value'] != item or usable != [(gate, [True]), (None, [False])] or
            step_of(definition, 1)['type'] != 'talk'):
        raise ValueError('review burial item use')
    for seq, obj, level in [(2, 2001657, 4101645), (3, 2001658, 4101646)]:
        step = step_of(definition, seq)
        if (step['type'] != 'interact-eobj' or lua['defines']['EOBJECT%d' % (seq - 2)]['value'] != obj or
                {(x['eobjId'], x['levelRow'], x['territoryId']) for x in step['targetEobj']} != {(obj, level, 145)}):
            raise ValueError('review burial placement')
    if any([(x['eventItemId'], x['var']) for x in event_vars[seq]] != [(item, 'UI8BH')] for seq in (2, 3, 4)):
        raise ValueError('review burial item variable')
    return {(seq, item): int(seq == 2) for seq in (2, 3, 4)}


def crate_counts(defs, definition, ev, record):
    """65901 has two nearby objects but just one pickup and one hand-in."""
    steps = {s['seq']: s for s in record['objectives']['sequences']}
    pickup = step_of(definition, 1)
    roles = {(t['id'], t['role'], t['todoIndex']) for t in steps[1]['listeners'] if t['kind'] == 'EObj'}
    if (roles != {(2005113, 'area-target', 0), (2005114, 'present', 255)}
            or [defs[k]['value'] for k in ('EOBJECT1', 'EOBJECT0', 'ITEM0')] != [2005113, 2005114, 2001498]
            or pickup['type'] != 'interact-eobj' or 2005113 not in eobj_ids(pickup)
            or [(t['index'], t['qty']) for t in pickup['todos']] != [(0, 1)]
            or [t['id'] for t in steps[2]['listeners'] if t['role'] == 'target'] != [1010850]
            or any([(t['eventItemId'], t['var']) for t in ev.get(seq, [])] != [(2001498, 'UI8BH')]
                   for seq in (1, 2))):
        raise ValueError('65901: check target, passive object and single crate hand-in')
    return {(1, 2001498): 0, (2, 2001498): 1}


def record_items(qid):
    """(eventItemIds of the quest record's itemsUsed (local-sheet ITEM# -> EventItem), record path) or (set(), None)."""
    for d in RECORD_DIRS:
        p = os.path.join(d, '%d.json' % qid)
        if os.path.isfile(p):
            return {i.get('eventItemId') for i in load(p).get('itemsUsed') or [] if isinstance(i, dict)}, p
    return set(), None


def build_quest(qid, srcs, trade, intro):
    lua_p = os.path.join(LUA_DIR, '%d.json' % qid)
    if not os.path.isfile(lua_p):
        return None, ('no-lua', 'data/story/scenes/%d.json missing' % qid)
    lua = load(lua_p)
    map_p = os.path.join(MAP_DIR, '%d.json' % qid)
    smap = load(map_p) if os.path.isfile(map_p) else {}
    defs = lua.get('defines', {})
    dsrc, defn = find_def(srcs, qid)
    ann, acc = hook_rows(lua, 'IsAnnounce'), hook_rows(lua, 'IsAcceptEvent')
    todos = todo_args(lua)
    inter = smap.get('interactions') or []
    unused = sorted({u['scene'] for u in smap.get('unusedScenes') or [] if isinstance(u.get('scene'), int)})
    ev = {}
    for e in smap.get('eventItemVars') or []:
        for it in e.get('items') or []:
            ev.setdefault(e['sequence'], [])
            if (it['eventItemId'], it['var']) not in [(x['eventItemId'], x['var']) for x in ev[e['sequence']]]:
                ev[e['sequence']].append(dict(it))
    crystals = crystal_items(qid, lua, ev)
    evidence = snow_evidence(qid, lua, ev)
    meals = meal_items(qid, lua, ev)
    rosary = rosary_items(qid, lua, ev)
    letter = letter_items(qid, lua, ev)
    investigation = investigation_items(qid, lua, ev)
    funeral = funeral_items(qid, lua, ev)
    watch = watch_items(qid, lua, ev)
    vineyard = vineyard_items(qid, lua, ev)
    seqs = sorted({r[0] for r in ann + acc if r[0] is not None} | set(ev))
    letters = envoy_letters(qid, lua, defn, ev)
    milkroot = milkroot_items(qid, lua, defn, ev, inter)
    eggs = egg_items(qid, lua, ev, inter)
    coast = coast_items(qid, lua, defn, ev, inter)
    rocks = rock_items(qid, lua, defn, ev, inter)
    burial = burial_item(qid, lua, defn, ev)
    exchange = exchange_pair(qid, lua, defn, ev, inter)
    trow = trade.get(qid)
    used, rec_p = record_items(qid)
    crate = crate_counts(defs, defn, ev, load(rec_p)) if qid == 65901 else {}
    out_seqs, refused = [], []
    for seq in seqs:
        st = step_of(defn, seq)
        # ---- targets with an "off when set" gate (ENEMY defines are kill counters: skipped)
        tg = {}
        bad = []
        for hook, rows in (('announce', ann), ('accept', acc)):
            for (s, define, result, gate, unparsed) in rows:
                if s != seq or define.startswith('ENEMY'):
                    continue
                if unparsed:
                    bad.append('%s %s: gate not parsed' % (hook, define))
                    continue
                if gate is None:
                    continue
                if result is not False:
                    bad.append('%s %s: positive gate (%s %d) is not a completion flag' % (hook, define, gate[0], gate[1]))
                    continue
                t = tg.setdefault(define, dict(define=define, gate=gate, hooks=set()))
                if t['gate'] != gate:
                    bad.append('%s: hooks disagree on the gate (%s vs %s)' % (define, t['gate'], gate))
                t['hooks'].add(hook)
        vars_used = {}
        for t in tg.values():
            vars_used.setdefault(t['gate'][0], []).append(t['define'])
        if len(tg) == 0:
            kind = 'none'
        elif len(tg) == 1:
            kind = 'single'
        elif len(vars_used) == 1:
            kind = 'shared'
        elif all(len(v) == 1 for v in vars_used.values()):
            kind = 'per-target'
        else:
            kind = 'mixed'
        row = dict(seq=seq, kind=kind)
        if st is not None:
            row['stepType'] = st.get('type')
        # ---- ToDo maxima (rule 7) for this seq: GetTodoArgs indexes listed by the step's todos (sheet index), else all
        idx = [t.get('index') for t in (st or {}).get('todos') or [] if isinstance(t.get('index'), int)]
        todo = [dict(index=i, var=todos[i][0], max=todos[i][1]) for i in sorted(idx) if i in todos]
        if todo:
            row['todo'] = todo
        targets = []
        for define in sorted(tg, key=lambda d: (re.sub(r'\d+$', '', d), int(re.search(r'(\d+)$', d).group(1)))):
            t = tg[define]
            dv = defs.get(define) or {}
            tkind = 'enpc' if define.startswith('ACTOR') else 'eobj' if define.startswith('EOBJECT') else 'eventrange' if define.startswith('EVENTRANGE') else 'other'
            targets.append(dict(define=define, kind=tkind, id=dv.get('value'), name=dv.get('name'), var=t['gate'][0], threshold=t['gate'][1],
                                announceOffWhenSet='announce' in t['hooks'], acceptOffWhenSet='accept' in t['hooks']))
        # ---- repeat scene (rule 4, INFERRED) per target
        for t in targets:
            mine = sorted({sc['scene'] for it in inter if it.get('sequence') == seq and it['actor']['id'] == t['id'] for sc in it.get('scenes', [])})
            t['repeatScene'] = None
            if not mine:
                continue
            others = sorted({min(sc['scene'] for sc in it.get('scenes', [])) for it in inter
                             if it.get('sequence') == seq and it['actor']['id'] != t['id'] and it.get('scenes')})
            nxt = min([o for o in others if o > max(mine)], default=10 ** 9)
            spk = speakers(lua, mine)
            for u in unused:
                if not (max(mine) < u < nxt) or not spk:
                    continue
                sc = lua_scene(lua, u)
                if sc is None or speakers(lua, [u]) != spk:
                    continue
                if any(s2.get('kind') not in REPEAT_KINDS for s2 in sc.get('steps', [])):
                    continue
                t['repeatScene'] = u
                t['repeatBasis'] = 'unusedScenes, speakers %s = own scenes %s, between %d and %s (rule 4, INFERRED)' % (
                    sorted(spk), mine, max(mine), nxt if nxt < 10 ** 9 else '-')
                break
        # ---- trade counts per target at this seq (rule 5a)
        items = ev.get(seq, [])
        for t in targets:
            its = [it for it in inter if it.get('sequence') == seq and it['actor']['id'] == t['id'] and it.get('handsOverItems')]
            if its and items:
                scenes = sorted({sc['scene'] for it in its for sc in it.get('scenes', []) if sc.get('handsOverItems')})
                n = sum(trade_count(lua, scenes, x['define']) for x in items)
                if n:
                    t['tradeCount'] = n
        if targets:
            row['targets'] = targets
        # ---- collision / applicability checks (rule 3) for per-target and mixed rows
        reasons = list(bad)
        if kind in ('per-target', 'mixed'):
            owned, best = sheet_counters(st)
            item_vars = {x['var'] for x in items}
            if st is None:
                reasons.append('no definition step for seq %d (%s)' % (seq, dsrc or 'no definition'))
            else:
                if st.get('type') not in SERVED_STEP:
                    reasons.append('step type %s has no per-target credit path' % st.get('type'))
                ids = {n['enpcBaseId'] for n in st.get('targetEnpc', [])} | set(eobj_ids(st))
                for t in targets:
                    want = 'eobj' if st.get('type') == 'interact-eobj' else 'enpc'
                    if t['kind'] not in ('enpc', 'eobj'):
                        reasons.append('%s is a %s target (credited outside Credit)' % (t['define'], t['kind']))
                    elif t['kind'] != want and not (qid == 66047 and seq == 2 and want == 'eobj' and
                            t['kind'] == 'enpc' and t['id'] == 1001029 and t['var'] == 'UI8AL' and
                            {z['id']: (z['var'], z['threshold']) for z in targets} ==
                            {1001029: ('UI8AL', 1), 2001690: ('UI8BH', 1), 2001691: ('UI8BL', 1)} and
                            all(z.get('announceOffWhenSet') and z.get('acceptOffWhenSet') for z in targets)):
                        reasons.append('%s is an %s target, but a %s step credits only %s targets' % (t['define'], t['kind'], st.get('type'), want))
                    elif t['id'] not in ids:
                        reasons.append('%s %s is not a target of the definition step' % (t['define'], t['id']))
                    if t['var'] in owned:
                        reasons.append('%s gate %s equals a kill / sheet ToDo counter of the step' % (t['define'], t['var']))
                    if t['var'] in item_vars:
                        reasons.append('%s gate %s equals an event-item nibble of the seq' % (t['define'], t['var']))
                gate_vars = {t['var'] for t in targets}
                for td in todo:
                    if td['max'] > 0 and td['var'] in gate_vars:
                        reasons.append('ToDo %d counter %s is also a target gate' % (td['index'], td['var']))
                    if td['max'] > 0 and td['var'] not in gate_vars and td['max'] > len(targets):
                        reasons.append('ToDo %d max %d exceeds the %d gated targets' % (td['index'], td['max'], len(targets)))
                if best and best[1] > len(targets):
                    reasons.append('sheet ToDo qty %d exceeds the %d gated targets' % (best[1], len(targets)))
        # ---- event-item seeds (rule 5) and per-credit collection (5b)
        st_owned, _ = sheet_counters(st)
        lua_todo_vars = {td['var'] for td in todo if td['max'] > 0}
        gate_vars = {t['var'] for t in targets}
        item_rows = []
        for x in items:
            r = dict(eventItemId=x['eventItemId'], var=x['var'], define=x.get('define'))
            if seq == 0:
                r.update(seed=None, seedBasis='seq 0 is the accept sequence (never sent)')
                item_rows.append(r)
                continue
            clash = x['var'] in st_owned or x['var'] in lua_todo_vars or x['var'] in gate_vars
            if clash:
                r.update(seed=None, seedBasis='refused: nibble %s also used by a counter or target gate of the seq' % x['var'])
                item_rows.append(r)
                continue
            if qid==65916 and seq in (1,2,255):
                # GetEventItems names adjacent versions too. Only the current recipient's letter is held.
                scene = {1:1,2:2,255:3}[seq]
                trade, = [s['args'] for s in lua_scene(lua,scene)['steps'] if s.get('method')=='NpcTrade']
                index = x['eventItemId']-2000186
                if (index not in range(3) or x['define']!=f'ITEM{index}' or x['var']!=('UI8BH','UI8BL','UI8CH')[index]
                        or trade[3:]!=[{'define':f'ITEM{scene-1}'},1,False]):
                    raise ValueError('65916 letter exchange changed')
                r.update(seed=int(index==scene-1),seedBasis=f'Scene {scene} NpcTrade x1; one active letter at a time (INFERRED)')
                item_rows.append(r)
                continue
            if qid in (65711,65915,65982) and seq == 255:
                trade_scene = 1 if qid==65982 else 5
                trade, = [s['args'] for s in lua_scene(lua,trade_scene)['steps'] if s.get('method')=='NpcTrade']
                counts = {a['define']: n for a,n in zip(trade[3::3],trade[4::3],strict=True)}
                expected = {'ITEM0':1,'ITEM1':2,'ITEM2':1} if qid==65711 else {'ITEM0':1}
                single_items = {65915:2000191,65982:2000240}
                if counts != expected or (qid in single_items and (x['eventItemId'],x['var'])!=(single_items[qid],'UI8BH')):
                    raise ValueError(f'{qid} report items changed')
                r.update(seed=counts[x['define']],seedBasis=f'Scene {trade_scene} NpcTrade literal quantities, report timing INFERRED')
                item_rows.append(r)
                continue
            if (seq, x['eventItemId']) in exchange:
                r.update(seed=exchange[seq, x['eventItemId']],
                         seedBasis='exchange: one ITEM0 at first trade, one ITEM1 at report (held counts INFERRED)')
                item_rows.append(r)
                continue
            if (seq, x['eventItemId']) in milkroot:
                r.update(seed=milkroot[seq, x['eventItemId']],
                         seedBasis='ITEM0 usable at seq 2, ITEM1 x1 at report only (held counts INFERRED)')
                item_rows.append(r)
                continue
            if (seq, x['eventItemId']) in crystals:
                r.update(seed=crystals[seq,x['eventItemId']],
                         seedBasis=('One sealed jar after using both quest items' if qid==66492 else
                                    'One crystal after defeating the guardian' if qid==69406 else
                                    'Golden feather exchanged for special passage at Aleport')+' (INFERRED)')
                item_rows.append(r)
                continue
            if (seq, x['eventItemId']) in evidence:
                r.update(seed=evidence[seq,x['eventItemId']],
                         seedBasis='One letter shown twice, one necklace from the crate for final trade (timing INFERRED)')
                if (seq, x['eventItemId']) == (5,2000945):
                    r['perCredit'] = 1
                item_rows.append(r)
                continue
            if (seq, x['eventItemId']) in meals:
                r.update(seed=meals[seq,x['eventItemId']],
                         seedBasis='GetEventItems and trades: softener, meat, then hospital delivery after the cook (timing INFERRED)')
                item_rows.append(r)
                continue
            if (seq, x['eventItemId']) in rosary:
                r.update(seed=rosary[seq, x['eventItemId']],
                         seedBasis='Two ITEM0 at both trades, only Haillenarte crates yield one each (INFERRED)')
                item_rows.append(r)
                continue
            if (seq, x['eventItemId']) in letter:
                r.update(seed=letter[seq, x['eventItemId']],
                         seedBasis='Journal delivery after Francel, no NpcTrade in reward scene (timing and count INFERRED)')
                item_rows.append(r)
                continue
            if (seq, x['eventItemId']) in investigation:
                r.update(seed=investigation[seq, x['eventItemId']],
                         seedBasis='ENEMY0 defeat to single report trade, receipt timing INFERRED')
                item_rows.append(r)
                continue
            if (seq, x['eventItemId']) in funeral:
                r.update(seed=funeral[seq, x['eventItemId']],
                         seedBasis='GetNpcTradeItemInfo: four distinct pickups per trip, ITEM0 x4 then ITEM1 x3 and ITEM2 x1 (INFERRED)')
                item_rows.append(r)
                continue
            if (seq, x['eventItemId']) in watch:
                r.update(seed=watch[seq, x['eventItemId']],
                         seedBasis='journal and GetEventItems: pouch then tools then watch (held counts INFERRED)')
                item_rows.append(r)
                continue
            if (seq, x['eventItemId']) in vineyard:
                r.update(seed=vineyard[seq, x['eventItemId']],
                         seedBasis='GetEventItems seq 3 starts at UI8AL=0, one item per trade (held counts INFERRED)')
                item_rows.append(r)
                continue
            if (seq, x['eventItemId']) in eggs:
                r.update(seed=eggs[seq, x['eventItemId']],
                         seedBasis='one EOBJECT2 pickup, getNpcTradeItemInfo ITEM0 x1 at seq 3 (held count INFERRED)')
                if seq == 2:
                    r['perCredit'] = 1
                item_rows.append(r)
                continue
            if (seq, x['eventItemId']) in coast:
                r.update(seed=coast[seq, x['eventItemId']],
                         seedBasis='UI8BH changes from ITEM0 to ITEM1 at seq %d, trade x1 at report (held counts INFERRED)' % (3 if qid == 66358 else 2))
                item_rows.append(r)
                continue
            if (seq, x['eventItemId']) in crate:
                r.update(seed=crate[seq, x['eventItemId']],
                         seedBasis='65901: only EOBJECT1 is a pickup, EOBJECT0 is passive (held count INFERRED)')
                if seq == 1:
                    r['perCredit'] = 1
                item_rows.append(r)
                continue
            if (seq, x['eventItemId']) in rocks:
                r.update(seed=rocks[seq, x['eventItemId']],
                         seedBasis='ITEM0 used at seq 1, only ITEM1 collected and traded x5 (held counts INFERRED)')
                if seq == 2 and x['define'] == 'ITEM1':
                    r['perCredit'] = 1
                item_rows.append(r)
                continue
            if (seq, x['eventItemId']) in burial:
                r.update(seed=burial[seq, x['eventItemId']],
                         seedBasis='IsEventItemUsable only at seq 2, one placement then burial, no collection (INFERRED)')
                item_rows.append(r)
                continue
            if (seq, x['eventItemId']) in letters:
                r.update(seed=letters[seq, x['eventItemId']],
                         seedBasis='GetNpcTradeItemInfo: one letter at SEQ_5 and one at SEQ_FINISH; held until shown (INFERRED)')
                item_rows.append(r)
                continue
            tr = [it for it in inter if it.get('sequence') == seq and it.get('handsOverItems')]
            scenes = sorted({sc['scene'] for it in tr for sc in it.get('scenes', []) if sc.get('handsOverItems')})
            n = trade_count(lua, scenes, x.get('define'))
            if n:
                r.update(seed=min(n, 15), seedBasis='rule 5a: sum of NpcTrade counts of scenes %s (INFERRED)' % scenes)
            else:
                pv = prev_step(defn, seq)
                pitems = ev.get(pv['seq'], []) if pv else []
                if pv and pv.get('type') == 'interact-eobj' and any(p['eventItemId'] == x['eventItemId'] for p in pitems):
                    _, pbest = sheet_counters(pv)
                    q = pbest[1] if pbest else max(1, len(eobj_ids(pv)))
                    r.update(seed=min(q, 15), seedBasis='rule 5b carry: %d collected at seq %d (INFERRED)' % (q, pv['seq']))
                elif scenes and x['eventItemId'] in used and seq == 255 and (final := finish_trade_count(lua, tr, x)) and final > 1:
                    method = 'GetNpcTradeItemInfo' if 'GetNpcTradeItemInfo' in lua['hooks'] else 'getNpcTradeItemInfo'
                    r.update(seed=final, seedBasis='rule 5a: %s SEQ_FINISH literal count for the report NPC (seed INFERRED)' % method)
                elif scenes and x['eventItemId'] in used:
                    actors = sorted({it['actor']['id'] for it in tr})
                    k = len(actors) if len(items) == 1 else 1
                    r.update(seed=min(k, 15), seedBasis='rule 5c: itemsUsed lists the item; seq %d trades in scenes %s with %d NPC(s); count per trade not decoded '
                             '(GetNpcTradeItemInfo reads the Quest sheet): 1 per NPC%s (INFERRED)' % (seq, scenes, len(actors), '' if len(items) == 1 else ', several items: 1 each'))
                    if len(items) == 1:
                        for t in targets:
                            if t['id'] in actors and not t.get('tradeCount'):
                                t['tradeCount'] = 1
                else:
                    r.update(seed=None, seedBasis='OPEN: no trade at this seq and no collection at the previous seq')
            if st is not None and st.get('type') == 'interact-eobj':
                r['perCredit'] = 1
            item_rows.append(r)
        if item_rows:
            row['items'] = item_rows
        # trade-multi rows own their nibbles: compare only
        if trow:
            for s0 in trow.get('seeds', []):
                if s0['seq'] == seq:
                    mine = next((i for i in item_rows if i['var'] == s0['var']), None)
                    if mine is not None:
                        if mine.get('seed') is not None and mine['seed'] != s0['count']:
                            mine['ownRule'] = mine['seedBasis']
                        mine.update(seed=s0['count'], seedBasis='copied from trade-multi.json (that row owns this nibble): ' + s0.get('basis', ''))
        sheet_counted = False
        if kind == 'shared':
            # E28 hook 1 of work/e27/lanes/msq-b/FINAL/READY.md: one nibble counts the distinct targets (66379, 66496, 66499, 66155 seq 2);
            # the gate threshold must equal the number of targets and every Lua ToDo with a maximum must be that same counter and maximum.
            owned, best = sheet_counters(st)
            var = targets[0]['var']
            thr = {t['threshold'] for t in targets}
            if st is None:
                reasons.append('no definition step for seq %d (%s)' % (seq, dsrc or 'no definition'))
            else:
                mushrooms = qid == 69394 and seq == 2 and st.get('type') == 'kill'
                if mushrooms:
                    if (best != ('UI8AL', 3) or var != 'UI8AL' or
                            {t['id'] for t in targets} != {2001913, 2001914, 2001915} or
                            not all(t.get('announceOffWhenSet') and t.get('acceptOffWhenSet') for t in targets) or
                            {(k['bnpcNameId'], k['qty'], k['counter']) for k in st['kills']} != {(223, 1, 'UI8BL'), (2157, 1, 'UI8BH')} or
                            [(x['eventItemId'], x['var']) for x in items] != [(2003005, 'UI8CH')]):
                        raise ValueError('review mixed mushroom objectives')
                    item_rows[0].update(perCredit=1, seed=0, seedBasis='three distinct mushroom sites alongside two kills (INFERRED)')
                if st.get('type') not in SERVED_STEP and not mushrooms:
                    reasons.append('step type %s has no shared credit path' % st.get('type'))
                ids = {n['enpcBaseId'] for n in st.get('targetEnpc', [])} | set(eobj_ids(st))
                want = 'eobj' if mushrooms or st.get('type') == 'interact-eobj' else 'enpc'
                for t in targets:
                    if t['kind'] != want:
                        reasons.append('%s is a %s target, a %s step credits only %s targets' % (t['define'], t['kind'], st.get('type'), want))
                    elif t['id'] not in ids:
                        reasons.append('%s %s is not a target of the definition step' % (t['define'], t['id']))
                if thr != {len(targets)}:
                    reasons.append('gate thresholds %s differ from the %d targets' % (sorted(thr), len(targets)))
                if var in {x['var'] for x in items}:
                    reasons.append('shared gate %s equals an event-item nibble of the seq' % var)
                if var in {k.get('counter') for k in st.get('kills', [])}:
                    reasons.append('shared gate %s equals a kill counter' % var)
                for td in todo:
                    if td['max'] > 0 and (td['var'] != var or td['max'] != len(targets)):
                        reasons.append('ToDo %d (%s max %d) is not the shared counter' % (td['index'], td['var'], td['max']))
                sheet_counted = bool(best and best[0] == var and best[1] >= len(targets))
        if kind in ('per-target', 'mixed', 'shared') and reasons:
            row['status'] = 'refused'
        elif sheet_counted and not reasons:
            row['status'] = 'sheet-counted'   # the sheet ToDo qty already counts the targets (existing rule): nothing for this capability
        else:
            row['status'] = 'ok'
        if reasons:
            row['reasons'] = reasons
            if row['status'] == 'refused':
                refused.append(dict(questId=qid, seq=seq, reasons=reasons))
        out_seqs.append(row)
    # keep-variant safety: no nibble with two different roles across sequences
    roles = {}
    for r in out_seqs:
        for t in r.get('targets', []):
            roles.setdefault(t['var'], set()).add('gate')
        for i in r.get('items', []):
            roles.setdefault(i['var'], set()).add('item')
        for td in r.get('todo', []):
            if td['max'] > 0:
                roles.setdefault(td['var'], set()).add('todo')
        st = step_of(defn, r['seq'])
        for k in (st or {}).get('kills', []):
            if k.get('counter'):
                roles.setdefault(k['counter'], set()).add('kill')
    q = dict(questId=qid, nativeId=lua.get('nativeId'), name=lua.get('name'), source=rel(lua_p),
             sceneMap=rel(map_p) if smap else None, record=rel(rec_p) if rec_p else None, definitionSource=dsrc, introOwned=qid in intro, tradeMultiOwned=qid in trade,
             keepSafe=all(len(v) == 1 for v in roles.values()), seqs=out_seqs)
    return q, None


def build():
    scope_doc = load(SCOPE)
    ids = sorted(q['id'] for q in scope_doc['quests'])
    srcs = definition_sources()
    trade = {q['questId']: q for q in load(os.path.join(QDIR, 'trade-multi.json'))['quests']}
    intro = {q['questId'] for q in load(os.path.join(QDIR, 'intro-tour.json'))['quests']}
    paths = {rel(SCOPE)}
    for p in [os.path.join(QDIR, 'playable.json'), os.path.join(QDIR, 'definitions-e25d.json'), os.path.join(QDIR, 'trade-multi.json'),
              os.path.join(QDIR, 'intro-tour.json')] + sorted(p for folder in arr_lanes() for p in glob.glob(os.path.join(folder, '*.json'))) + sorted(glob.glob(os.path.join(QDIR, 'trial', '*.json'))):
        paths.add(rel(p))
    quests, missing, refused = [], [], []
    for qid in ids:
        q, miss = build_quest(qid, srcs, trade, intro)
        if q is None:
            missing.append(dict(questId=qid, reason=miss[1]))
            continue
        for p in (q['source'], q['sceneMap'], q['record']):
            if p:
                paths.add(p)
        if not any(r['kind'] != 'none' or r.get('items') for r in q['seqs']):
            continue
        quests.append(q)
        refused += [dict(questId=q['questId'], seq=r['seq'], reasons=r['reasons']) for r in q['seqs'] if r['status'] == 'refused']
    return dict(schema='quest-vars/1', generatedBy='tools/story/build_quest_vars.py', spec='work/e28/specs/quest-var-sync.md',
                labels=dict(gates='client-lua-static (IsAnnounce/IsAcceptEvent false under `T <= UI8xx`)', todo='client-lua-static GetTodoArgs',
                            items='client-lua-static eventItemVars; seeds INFERRED (rule 5)', repeatScene='INFERRED (rule 4)',
                            completion='INFERRED rule 8 (every gate satisfied)'),
                scope='%d 2.0 quests of %s' % (len(ids), rel(SCOPE)), inputs=source_fingerprints(paths),
                quests=quests, refused=refused, noLua=missing)


def text(doc):
    return json.dumps(doc, ensure_ascii=False, indent=1) + '\n'


def stats(doc):
    a = {'per-target': set(), 'mixed': set(), 'shared': set(), 'single': set()}
    for q in doc['quests']:
        for r in q['seqs']:
            if r['kind'] in a:
                a[r['kind']].add(q['questId'])
    return dict(groupA=len(a['per-target'] | a['mixed']), **{k: len(v) for k, v in a.items()},
                refusedSeqs=len(doc['refused']), quests=len(doc['quests']),
                actionable=sum(1 for q in doc['quests'] for r in q['seqs'] if r['kind'] in ('per-target', 'mixed') and r['status'] == 'ok'),
                sharedActionable=sum(1 for q in doc['quests'] for r in q['seqs'] if r['kind'] == 'shared' and r['status'] == 'ok'))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--stats', action='store_true')
    a = ap.parse_args(argv)
    doc = build()
    t = text(doc)
    if a.stats:
        print(json.dumps(stats(doc), ensure_ascii=False))
    if a.check:
        cur = open(OUT, encoding='utf-8', newline='').read() if os.path.isfile(OUT) else None
        if cur != t:
            print('quest-vars.json differs from a fresh build')
            return 1
        print('quest-vars.json reproduces byte for byte (%d quests)' % len(doc['quests']))
        return 0
    if not a.stats:
        with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
            f.write(t)
        print('written %s: %d quests, %d refused seqs' % (rel(OUT), len(doc['quests']), len(doc['refused'])))
    return 0


if __name__ == '__main__':
    sys.exit(main())
