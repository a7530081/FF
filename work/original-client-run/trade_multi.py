"""E27-handover (WP-A of work/e26/specs/wp-handover-eobj.md): front side of the multi-NPC item hand-over trial.

Switch OF_QUEST_TRADE_MULTI=1 (read from the environment on every call, never cached), default off; it also needs OF_QUEST_ALLOW_HANDOVER=1
and OF_SCENES_NEW=1 (the scene_flow.SceneRun path). The rules host reads the same two variables (src/Reimagined.Runs/QuestTradeMulti.cs).
With the switch unset every function here returns before doing anything, so event_flow.py behaves byte for byte as before.

Data: data/original-client/quests/trade-multi.json (generator work/e26/tools/build_trade_multi.py).
  per-npc  66207 seq 1 (three guards), 65856 seq 2 (four children): each NPC takes one trade; the rules credit that NPC once and advance the
           step only at the last one. Their trial files (OF_QUEST_TRIAL=<ids>) carry the closed capability token `hand-over-multi`, in
           neither capability list: with the switch off the front never offers them. apply() removes the token in memory only.
  single   66003 / 65938 report trades (the trial files are WP-B's and carry no token): install() overlays the scene map in memory so the
           report NPC plays the trade scene first and the reward scene on a confirmed trade (66003 [5, 94], 65938 NPC 1003244 [6, 90]); every
           other interaction document stays the same object. With the switch off the overlay returns the unpatched document.

Reused as is: SceneRun plays the trade scene; return [1, ...] -> quest-op hand-over {npc, seq, items, raw} then the follow-up scene; an empty
return (cancel) -> no rules op, EventFinish result 1. SceneRun never sends `talk` after a hand-over scene ('handOverConfirmed' in outcome).

Labels. ENGINEERING CHECKS ONLY: nothing here was played in the client.
  MEASURED-live  the intro NpcTrade of 66104: cancel returned [] and confirm returned [1] on the scene-return carrier after the 2-dword
                 quest tail was stripped (docs/original-client-play.md, play-1797087540-front.log:3356 / :3413 / :3457).
  INFERRED       the same carrier for these quests' trade windows; the trade items shown from the seeded quest-variable nibbles; the 66003
                 5 -> 94 and 65938 6 -> 90 links; who starts the 65938 trade (OPEN, Codex A17).
"""
import copy
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
TABLE_PATH = os.path.join(HERE, '..', '..', 'data', 'original-client', 'quests', 'trade-multi.json')
SWITCH = 'OF_QUEST_TRADE_MULTI'
HANDOVER = 'OF_QUEST_ALLOW_HANDOVER'
SCENES_NEW = 'OF_SCENES_NEW'
TOKEN = 'hand-over-multi'

_cache = {}


def on():
    return os.environ.get(SWITCH) == '1'


def ready(plans=None):
    """on() and the two switches it needs; with `plans`, the plans must be on the SceneRun path."""
    if not on() or os.environ.get(HANDOVER) != '1':
        return False
    return bool(getattr(plans, 'scenes_new', False)) if plans is not None else os.environ.get(SCENES_NEW) == '1'


def _index(doc):
    rows = {}
    for q in doc['quests']:
        qid = q['questId']
        trades, seeds = q['trades'], q['seeds']
        counts = {(s['seq'], s['var']): s['count'] for s in seeds}
        if (type(qid) is not int or qid <= 0 or qid in rows or not trades or
                len({t['seq'] for t in trades}) != len(trades) or len(counts) != len(seeds) or
                any(type(x) is not int or not 0 <= x <= 15 for x in counts.values())):
            return {}
        for t in trades:
            need, npcs = t['need'], t['npcs']
            if (type(need) is not int or not 1 <= need <= 15 or need != len(npcs) or
                    len({n['enpc'] for n in npcs}) != need or
                    any(type(n['enpc']) is not int or n['enpc'] <= 0 or type(n['perTrade']) is not int
                        or not 1 <= n['perTrade'] <= 15 for n in npcs)):
                return {}
            if t['mode'] == 'per-npc':
                if (not t['counter'] or not t['itemVar'] or t['counter'] == t['itemVar'] or
                        counts.get((t['seq'], t['itemVar'])) != sum(n['perTrade'] for n in npcs)):
                    return {}
            elif t['mode'] != 'single' or need != 1:
                return {}
        rows[qid] = q
    return rows


def _matches(plan, row):
    deliveries = {s['seq']: sorted(n['enpcBaseId'] for n in s['targetEnpc'])
                  for s in plan['steps'] if s['type'] == 'deliver-item'}
    targets = {t['seq']: sorted(n['enpc'] for n in t['npcs']) for t in row['trades'] if t['mode'] == 'per-npc'}
    return bool(targets) and targets == deliveries


def table(path=None):
    """{quest id: row} of trade-multi.json ({} when missing / unreadable). Cached per path + mtime."""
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
            _cache[key] = _index(doc)
        except (OSError, ValueError, KeyError, TypeError):
            return {}
    return _cache[key]


def trade_at(row, seq):
    for t in (row or {}).get('trades', []):
        if t['seq'] == seq:
            return t
    return None


def describe():
    return 'trade-multi switch on (%s=1, %s=%s): quests %s; TRIAL, never played in the client' % (
        SWITCH, HANDOVER, os.environ.get(HANDOVER), sorted(table()))


def apply(plans, supported=None, log=None):
    """In memory only: for each quest of the table whose plan carries the token, replace the plan by a copy without it (kept as
    `tradeMulti`). Needs ready(plans); otherwise nothing is changed and one line says why. Returns the quest ids changed."""
    log = log or (lambda s: None)
    if not on():
        return []
    if not ready(plans):
        log('TRADE-MULTI ignored: needs OF_QUEST_ALLOW_HANDOVER=1 and OF_SCENES_NEW=1')
        return []
    changed = []
    rows = table()
    for qid in sorted(rows):
        q = plans.quests.get(qid)
        caps = list((q or {}).get('capabilities') or [])
        if q is None or TOKEN not in caps or not _matches(q, rows[qid]):
            continue
        c = copy.deepcopy(q)
        c['capabilities'] = [x for x in caps if x != TOKEN]
        c['tradeMulti'] = [TOKEN]
        plans.quests[qid] = c
        changed.append(qid)
        rest = sorted(set(c['capabilities']) - set(supported)) if supported is not None else []
        log('TRADE-MULTI quest %d %s enabled (%s=1): per-NPC hand-over%s; TRIAL, never played in the client'
            % (qid, c.get('name'), SWITCH, (', still closed by %s' % ','.join(rest)) if rest else ''))
    return changed


def _patched(doc, patches):
    """A shallow copy of the scene document whose patched interactions are new dicts; every other interaction is the same object."""
    d = dict(doc)
    d['interactions'] = list(doc['interactions'])
    for pt in patches:
        idx = [i for i, m in enumerate(d['interactions']) if m['sequence'] == pt['seq'] and m['actor']['id'] == pt['actorId']]
        if len(idx) != 1:
            continue
        it = copy.deepcopy(d['interactions'][idx[0]])
        added = [copy.deepcopy(sc) for sc in pt['scenes']]
        it['scenes'] = added + [sc for sc in it['scenes'] if sc['scene'] not in {a['scene'] for a in added}]
        it['playPlan'] = copy.deepcopy(pt['playPlan'])
        it['headScene'] = pt['playPlan'][0]['scene']
        it['handsOverItems'] = True
        it['tradeItems'] = copy.deepcopy(pt['tradeItems'])
        it['tradeMultiPatch'] = pt.get('basis')
        d['interactions'][idx[0]] = it
    return d


def install(flow, supported=None):
    """From EventFlow.__init__ (after the plans are final): apply() and the in-memory scene-map overlay. Idempotent per SceneDocs object."""
    if not on():
        return
    flow.trade_done = {}
    apply(flow.plans, supported, flow.log)
    docs = flow.scene_docs
    if docs is None or getattr(docs, '_trade_multi_overlay', False):
        return
    original = docs.get
    cache = {}

    def get(quest_id):
        base = original(quest_id)
        row = table().get(quest_id)
        if base is None or not row or not row.get('scenePatch') or not ready():
            return base
        key = (quest_id, id(base))
        if key not in cache:
            cache[key] = _patched(base, row['scenePatch'])
        return cache[key]

    docs.get = get
    docs._trade_multi_overlay = True
    flow.log('TRADE-MULTI scene overlay installed for %s (in memory; scene files unchanged)'
             % sorted(q for q, r in table().items() if r.get('scenePatch')))


def pre_route(flow, s, step, qid, base, act):
    """From _route_Quest for an active quest, before the scene lookup: an NPC of the current trade step that the rules already credited is
    finished without a scene (the trade window is not opened again). True = handled."""
    if not on() or act is None or base is None or not ready(flow.plans):
        return False
    tr = trade_at(table().get(qid), act.get('seq'))
    if tr is None or base not in [n['enpc'] for n in tr['npcs']]:
        return False
    delivered = base in (getattr(flow, 'trade_done', None) or {}).get(qid, set())
    resume = {(66003, 1002631): (134, 94), (65938, 1003244): (138, 90)}.get((qid, base))
    if resume and act.get('seq') == 255 and (
            delivered or act.get('reportTradeConfirmed') == base):
        territory, scene = resume  # A confirmed handover survives reward cancellation and reconnect.
        it = flow.scene_docs.interaction(qid, 255, actor_id=base) if flow.scene_docs else None
        rewards = [x for x in (it or {}).get('scenes', []) if x.get('scene') == scene and x.get('reward')]
        if flow.table.territory != territory or len(rewards) != 1:
            flow._finish(s, step, result=0)
            return True
        report = dict(it, headScene=scene, scenes=rewards, handsOverItems=False, tradeItems=[],
                      playPlan=[dict(scene=scene, playAfter=None, when=None)])
        s.ctx.update(quest=qid, seq=255)
        flow._scene_begin(s, step, report, 'report')
        return True
    if not delivered:
        return False
    step.notes.append('trade-multi: NPC %d already delivered (quest %d seq %d): finished without a scene' % (base, qid, act['seq']))
    flow._finish(s, step)
    return True


def note(flow, msg):
    """From _apply_quest_msg (every quest-result / quest-update, refusals included): keep the rules host's tradeDone list of the quest."""
    if not on():
        return
    done = getattr(flow, 'trade_done', None)
    if done is None:
        return
    qid = msg.get('questId') or (msg.get('entry') or {}).get('quest')
    if not qid:
        return
    if msg.get('cleared') or msg.get('completeFlag'):
        done.pop(int(qid), None)
    elif isinstance(msg.get('tradeDone'), list):
        done[int(qid)] = set(int(x) for x in msg['tradeDone'])
