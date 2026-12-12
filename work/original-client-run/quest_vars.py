"""E28 quest-var-sync (work/e28/specs/quest-var-sync.md): front side of the per-target quest-variable nibbles.

Switch OF_QUEST_VARS=1 (read from the environment on every call, never cached), default off. The rules host reads the same variable
(src/Reimagined.Runs/QuestVars.cs) and writes the nibbles into the quest entry; the front only sends the entry it gets (UpdateQuest 718
bytes +0xa..+0xf, MEASURED-static) and, with the switch on:
  * pre_route: an NPC / event object of the current sequence whose own nibble is already at its gate (the client-lua-static IsAcceptEvent /
    IsAnnounce condition `T <= GetQuestUI8xx` is false from then on) is not credited again. With OF_QUEST_VARS_RETALK=scene (default) the
    table's repeat scene of that target is played and the event finished after its return; RETALK=silent finishes at once (the bytes of
    the trade-multi rule before this capability).
  * log_entry: one QUESTVARS line per 718 sent (slot, quest, seq, the 12 hex digits, the named nibbles that are non-zero).
  * served(): the capability token `quest-var-sync` is served only while the switch is on (event_flow.served_capabilities; the rules host
    QuestCatalog.Served applies the same rule), so a quest tagged with it is never offered with the switch off.
With the switch unset every function returns before doing anything, so event_flow.py behaves byte for byte as before.

Data: data/original-client/quests/quest-vars.json (generator tools/story/build_quest_vars.py).
Labels: the gates are client-lua-static; "the client hides the marker / refuses the event once the server set the nibble" and the repeat
scenes are INFERRED (live checklist work/e28/live-checklist.md L1-L3, L7). ENGINEERING CHECKS ONLY: nothing here was played in the client.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
TABLE_PATH = os.path.join(HERE, '..', '..', 'data', 'original-client', 'quests', 'quest-vars.json')
SWITCH = 'OF_QUEST_VARS'
RETALK = 'OF_QUEST_VARS_RETALK'
SWITCHES = ('OF_QUEST_VARS', 'OF_QUEST_VARS_COMPLETE', 'OF_QUEST_VARS_SEED', 'OF_QUEST_VARS_ADVANCE', 'OF_QUEST_VARS_RETALK')
TOKEN = 'quest-var-sync'
MODE = 'retalk'
UI8 = ['UI8AL', 'UI8AH', 'UI8BL', 'UI8BH', 'UI8CL', 'UI8CH', 'UI8DL', 'UI8DH', 'UI8EL', 'UI8EH', 'UI8FL', 'UI8FH']   # = event_flow.UI8_VARS

_cache = {}


def on(env=None):
    return (os.environ if env is None else env).get(SWITCH) == '1'


def retalk_scene(env=None):
    return (os.environ if env is None else env).get(RETALK, 'scene') != 'silent'


def table(path=None):
    """{quest id: row} of quest-vars.json ({} when missing / unreadable). Cached per path + mtime."""
    p = path or TABLE_PATH
    try:
        key = (os.path.abspath(p), os.path.getmtime(p))
    except OSError:
        return {}
    if key not in _cache:
        try:
            with open(p, encoding='utf-8') as f:
                doc = json.load(f)
            _cache.clear()
            _cache[key] = {int(q['questId']): q for q in doc.get('quests', [])}
        except (OSError, ValueError, KeyError, TypeError):
            return {}
    return _cache[key]


def seq_row(qid, seq):
    """The table row of (quest, sequence) when it is actionable (per-target / mixed, status ok), else None. Intro-owned quests are skipped
    while OF_QUEST_INTRO=1 (intro_tour writes those nibbles)."""
    q = table().get(int(qid))
    if q is None or (q.get('introOwned') and os.environ.get('OF_QUEST_INTRO') == '1'):
        return None
    for r in q.get('seqs', []):
        if r.get('seq') == seq and r.get('status') == 'ok' and r.get('kind') in ('per-target', 'mixed'):
            return r
    return None


def nibble(vars6, name):
    """Value of UI8xx in the six entry bytes (index i -> byte i // 2, low nibble first; = QuestCatalog.CounterNames order)."""
    i = UI8.index(name)
    b = list(vars6 or [0] * 6)[i // 2] if i // 2 < len(vars6 or []) else 0
    return (b >> 4) & 0xF if i % 2 else b & 0xF


def target_of(row, target_id):
    for t in (row or {}).get('targets', []):
        if t.get('id') == target_id:
            return t
    return None


def target_done(act, qid, target_id):
    """True when `target_id` is a gated target of the active quest's current sequence and its nibble reached the gate (from the mirror, so a
    rebuilt mirror after a zone change gives the same answer). None = not a table target (the caller keeps its own rule)."""
    if not on() or act is None or target_id is None:
        return None
    row = seq_row(qid, act.get('seq'))
    t = target_of(row, target_id)
    if t is None or sum(1 for x in row['targets'] if x['var'] == t['var']) != 1:
        return None   # a nibble two targets share (mixed rows) does not tell which one was credited: the rules answer decides
    return nibble(act.get('vars'), t['var']) >= int(t.get('threshold') or 1)


def served(supported):
    """The capability set the front serves now: `supported` without the token while the switch is off."""
    return set(supported) if on() else set(supported) - {TOKEN}


def pre_route(flow, s, step, qid, target_id, act, what='NPC'):
    """From _route_Quest (NPC) and station_flow.route_quest_eobj (event object) for an active quest, before the scene lookup. A credited
    target plays its repeat scene (RETALK=scene and the table names one) or is finished at once. True = handled."""
    if target_done(act, qid, target_id) is not True:
        return False
    t = target_of(seq_row(qid, act.get('seq')), target_id)
    rep = t.get('repeatScene')
    if rep is not None and retalk_scene() and what == 'NPC':
        s.ctx.update(mode=MODE, quest=qid, seq=act['seq'])
        s.scenes = [dict(scene=int(rep), flags=0, params=[])]
        step.notes.append('quest-vars: %s %d already credited (quest %d seq %d, %s=%d): repeat scene %d, no rules op (INFERRED)'
                          % (what, target_id, qid, act['seq'], t['var'], nibble(act.get('vars'), t['var']), rep))
        flow._play_next(s, step)
        return True
    step.notes.append('quest-vars: %s %d already credited (quest %d seq %d, %s=%d): finished without a scene%s'
                      % (what, target_id, qid, act['seq'], t['var'], nibble(act.get('vars'), t['var']),
                         '' if rep is None else ' (%s=silent)' % RETALK))
    flow._finish(s, step)
    return True


def on_return(flow, s, step, cur, params):
    """The repeat scene returned: no rules op; the session is finished (its single EventFinish)."""
    step.notes.append('quest-vars: repeat scene %s returned %s: finished' % (cur.get('scene'), list(params)))
    s.scenes = []
    flow._play_next(s, step)


def log_line(slot, entry_msg):
    """QUESTVARS slot <s> quest <q> seq <n> vars <12 hex> named {...} for one entry the front sends."""
    v = entry_msg.get('vars')
    if isinstance(v, dict):
        six = [0] * 6
        for n, x in v.items():
            if n in UI8:
                i = UI8.index(n)
                six[i // 2] |= (int(x) & 0xF) << (4 * (i % 2))
    else:
        six = [int(x) for x in (v or [])][:6] + [0] * max(0, 6 - len(v or []))
    named = {n: nibble(six, n) for n in UI8 if nibble(six, n)}
    return 'QUESTVARS slot %s quest %s seq %s vars %s named %s' % (
        slot, entry_msg.get('quest'), entry_msg.get('seq'), ''.join('%02x' % (b & 0xFF) for b in six), json.dumps(named, sort_keys=True))


def describe():
    t = table()
    n = sum(1 for q in t.values() for r in q.get('seqs', []) if r.get('status') == 'ok' and r.get('kind') in ('per-target', 'mixed'))
    return 'quest-vars switch on (%s=1, %s=%s): %d quests in the table, %d per-target sequences; INFERRED, never played in the client' % (
        SWITCH, RETALK, os.environ.get(RETALK) or 'scene', len(t), n)
