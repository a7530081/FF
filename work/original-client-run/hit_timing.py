"""E26-hittiming: when the HP of a hit lands, how the landing is announced, and how long an enemy cast bar is.
Three separate switches, all default off (unset = bridge_front never calls into this module, no file is read, no attribute is
created on the connection, every packet stays as before: test_hit_timing.py replays the pre-hook golden):

  OF_HIT_TMB=1        per-action delay between an Effect and its HP: the action's TMB C011 frame / 30 from
                      data/original-client/action-hit-frames.json (generated from local raw .tmb copies, MEASURED-static),
                      clamped to [OF_HIT_TMB_MIN_S 0.10, OF_HIT_TMB_CAP_S 2.0]; an action without a row (auto-attack 7/8, most
                      monster actions, kits not in the manifest) or with frame 0 keeps OF_HIT_DELAY_S. Needs OF_HIT_DELAY_S > 0
                      (default 0.6): OF_HIT_DELAY_S=0 still means the pre-E24 behaviour and makes this switch AND OF_HIT_RESULT
                      inert (no HP is held, so nothing is stamped or noted).
                      INFERRED: that C011 is the client's fly-text moment counted from Effect receipt. OPEN: for the local player's
                      own instant actions the client may count from its request instead.
  OF_HIT_RESULT=1     EffectResultBasic (opcode 280) sent directly before the UpdateHpMpTp that lands a hit's HP, one per Effect
                      that carried an amount, with that Effect's global sequence. =2 (diagnostic): for monster targets the 280
                      REPLACES that UpdateHpMpTp (only when a 280 really went out), to learn whether 280 alone moves the bar.
                      INFERRED, never seen live: the whole packet. Layout (24 bytes: u8 count +0, u32 GlobalSequence +4, u32 +8,
                      u32 HP +0xc, u8 target index +0x10; IPC source actor = the actor that was hit) is from the notes of a static
                      read of the local exe in work/e26/ref/combat-timing.md, not re-read here; +8 = actor id is the community
                      layout (the handler does not read it) and target index 0 for a single-target Effect is an assumption.
                      OPEN: whether the client accepts it in our stream and whether anything on screen waits for it.
  OF_MOB_CASTBAR=1    an enemy ActorCast carries the rules' cast minus OF_MOB_CASTBAR_CUT_S (0.3) while the effect still resolves at
                      the rules' time. Only when the rules' seconds equal the action's sheet cast in
                      data/original-client/monster-skills.json (within 0.05 s) and are >= 0.5 s (implementation_choice).
                      INFERRED: international ACT logs only (work/e26/ref/monsters.md), no TC measurement.

State lives in one connection attribute, conn.ht (created on first use, cleared by r_despawn and the zone reset).
Known limit of the pairing: for a monster / ally target an Effect whose instance is not the one its hp message names is attached to
the newest held hit item. That is right for a same-diff Effect that is not the last hit, but a LATE Effect (pending client request)
whose own HP is already out rides the next held item instead, in timing and in its 280; with nothing held it is dropped.
Limits kept on purpose: the HP queue per target stays FIFO (a short hit queued behind a long one waits); the host sends one hp per
actor per diff, so several Effects of one diff are confirmed with the final HP and land together at the LATEST of their landings.
Engineering only: nothing in this module has been seen in the client."""
import json, os, struct, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, '..', '..', 'data', 'original-client'))
HIT_FRAMES = os.path.join(DATA, 'action-hit-frames.json')
MONSTER_SKILLS = os.path.join(DATA, 'monster-skills.json')

OP_EFFECT_RESULT_BASIC = 280      # data/original-client/opcodes-tc-7.3.json: EffectResultBasic, not obfuscated. Never sent live: INFERRED.
CLAIM_S = 0.5                     # player as target: its Effects arrive before the hp of the same diff; older ones are not claimed
ENTRY_TTL_S = 5.0
CASTBAR_MIN_S = 0.5               # implementation_choice: shorter enemy casts keep their full bar
CASTBAR_TOL_S = 0.05              # rules ticks are 1/60 s

ON = False; RESULT = 0; CASTBAR = False; ACTIVE = False
CAP_S = 2.0; MIN_S = 0.10; CUT_S = 0.3
_table = None; _mob_casts = None
loads = []                        # files this module has opened (off-state proof: stays empty)


def _f(env, key, default):
    try:
        return float(env.get(key) or default)
    except ValueError:
        return default


def configure(env=None):
    """Read the switches (once at import from os.environ; tests call it with their own mapping)."""
    global ON, RESULT, CASTBAR, ACTIVE, CAP_S, MIN_S, CUT_S, _table, _mob_casts
    env = os.environ if env is None else env
    ON = env.get('OF_HIT_TMB') == '1'
    RESULT = {'1': 1, '2': 2}.get(env.get('OF_HIT_RESULT') or '', 0)
    CASTBAR = env.get('OF_MOB_CASTBAR') == '1'
    ACTIVE = ON or bool(RESULT)
    CAP_S = max(0.0, _f(env, 'OF_HIT_TMB_CAP_S', 2.0)); MIN_S = max(0.0, min(_f(env, 'OF_HIT_TMB_MIN_S', 0.10), CAP_S))
    CUT_S = max(0.0, _f(env, 'OF_MOB_CASTBAR_CUT_S', 0.3))
    _table = None; _mob_casts = None


configure()


def table():
    """actionId -> C011 frame (MEASURED-static local TMB values). Loaded on first use, only with OF_HIT_TMB=1."""
    global _table
    if _table is None:
        with open(HIT_FRAMES, encoding='utf-8') as f:
            doc = json.load(f)
        loads.append(HIT_FRAMES)
        _table = {'fps': float(doc.get('fps') or 30), 'frames': {int(r['actionId']): int(r['c011Frame']) for r in doc['actions']}}
    return _table


def delay(action_id, default):
    """Seconds from the Effect to its HP for this action; `default` (OF_HIT_DELAY_S) without a usable row."""
    try:
        t = table()
    except (OSError, ValueError, KeyError):
        return default
    fr = t['frames'].get(int(action_id or 0))
    if not fr:
        return default
    return min(CAP_S, max(MIN_S, fr / t['fps']))


def _st(conn, rid):
    return conn.__dict__.setdefault('ht', {}).setdefault(rid, {'gen': 0, 'fx': [], 'items': {}, 'land': 0.0})


def _queued(conn, rid):
    return conn.__dict__.get('hp_q', {}).get(rid) or []


def _match(conn, rid, inst):
    """Index in hp_q[rid] of the held hit item this Effect belongs to, or None.
    The hp message names the LAST hit instance of its diff (`inst`); the effect message names its own (`instance`)."""
    items = _queued(conn, rid)
    eff = [k for k, (_, hm) in enumerate(items) if hm.get('reason') == 'effect' and '_htg' in hm]
    for k in eff:
        if items[k][1].get('inst') == inst:
            return k
    if rid == conn.rules_player:
        return None                 # player as target: the hp of this Effect's diff has not arrived yet (r_hp claims it)
    return eff[-1] if eff else None  # monster / ally: hp came first; an Effect of the same diff that is not its last hit


def hp_due_delay(conn, m, default):
    """r_hp, a reason=effect hp message: stamp it with a per-target generation and return how long to hold it.
    Monster / ally: the Effects come after it, so `default` is provisional and note() retimes it.
    Player: the Effects of this diff were noted just before; hold until the latest of their landings."""
    rid = m['id']; now = time.time(); st = _st(conn, rid)
    st['gen'] += 1; g = st['gen']; m['_htg'] = g
    lands = []; keep = []
    for e in st['fx']:
        if e['gen'] is None:
            if rid == conn.rules_player and now - e['t'] <= CLAIM_S:
                e['gen'] = g
                if e['land'] is not None:
                    lands.append(e['land'])
            else:
                continue            # an Effect whose HP was already released (late flush, retry): never attached to a later hp
        keep.append(e)
    st['fx'] = keep
    d = max(0.0, max(lands) - now) if (ON and lands) else default
    held = _queued(conn, rid)
    st['items'][g] = {'land': max(lands) if (ON and lands) else None, 'base': max(now + d, held[-1][0] if held else 0.0)}
    for old in [k for k in st['items'] if k < g - 16]:
        st['items'].pop(old, None)
    return d


def note(conn, m, now, default, text_only=False, seq=None):
    """_note_hit: an Effect with an amount (or, text_only, a floating number without an Effect) went out for m['target'] now.
    Returns the delay used (printed in the HIT log line).
    text_only keeps today's rule on purpose: the number is already on screen, so its HP must not wait for a timeline."""
    rid = m.get('target'); st = _st(conn, rid)
    st['fx'] = [e for e in st['fx'] if now - e['t'] <= ENTRY_TTL_S]
    conn.__dict__.setdefault('hit_at', {})[rid] = now
    timed = ON and not text_only
    d = delay(m.get('actionId') or 7, default) if timed else default
    land = now + d
    st['land'] = max(st['land'] if st['land'] > now else 0.0, land)
    k = None if text_only else _match(conn, rid, m.get('instance'))
    if not text_only:
        gen = _queued(conn, rid)[k][1]['_htg'] if k is not None else None
        st['fx'].append({'inst': m.get('instance'), 't': now, 'land': land if ON else None, 'seq': seq if RESULT else None, 'gen': gen})
    if not timed or k is None:
        conn._push_hp(rid, land)    # today's rule: raise every held HP of the target to at least this landing, never lower
        return d
    items = conn.hp_q[rid]; due, hm = items[k]
    info = st['items'].setdefault(hm['_htg'], {'land': None, 'base': due})
    if info['land'] is None:
        floor = due if due > info['base'] + 1e-6 else 0.0      # raised by _push_hp (auto-attack retry, text-only hit): keep it
        new = max(land, floor); info['land'] = land
    else:
        info['land'] = max(info['land'], land); new = max(due, land)   # several Effects on one hp item: the latest landing
    if k > 0:
        new = max(new, items[k - 1][0])
    items[k] = (new, hm)
    for j in range(k + 1, len(items)):
        dj, mj = items[j]
        own = mj.get('reason') == 'effect' and '_htg' in mj
        items[j] = (max(dj, items[j - 1][0]) if own else items[j - 1][0], mj)   # plain followers move with the item before them
    threading.Timer(max(0.0, new - now) + 0.001, conn._hp_release, args=(rid,)).start()
    return d


def fall_due(conn, rid, default):
    """Absolute time the last hit on rid lands (a held fall waits for it). OF_HIT_TMB only."""
    st = conn.__dict__.get('ht', {}).get(rid)
    if st and st['land']:
        return st['land']
    return conn.__dict__.get('hit_at', {}).get(rid, 0.0) + default


def _erb(conn, rid, aid, e, hp):
    # INFERRED layout (work/e26/ref/combat-timing.md, static read of the local exe; never seen live): u8 count, 3 pad,
    # u32 GlobalSequence, u32 actor id (unread by the handler), u32 HP, u8 target index, 7 pad = 24 bytes. Source actor = the target.
    try:
        conn.c.ipc('EffectResultBasic', struct.pack('<B3xIIIB7x', 1, e['seq'], aid, max(0, int(hp)), 0), opcode=OP_EFFECT_RESULT_BASIC, src=aid)
        conn.L('ERB %s seq %d hp %d inst %s (EffectResultBasic 280, INFERRED layout) %.2f s after its Effect' % (rid, e['seq'], hp, e['inst'], time.time() - e['t']))
        return 1
    except Exception as ex:      # a refused packet must never cost the HP update that follows
        conn.L('ERB %s seq %s not sent: %r' % (rid, e.get('seq'), ex))
        return 0


def result(conn, m):
    """_apply_hp, directly before a real UpdateHpMpTp: confirm the Effects that belong to this hp item. Returns how many 280 went out.
    Nothing for an hp that was not a held hit item (regen, DoT/text-only hits have no entry) and nothing on the raise / dead paths
    (they return before the call sites)."""
    g = m.get('_htg'); rid = m['id']
    st = conn.__dict__.get('ht', {}).get(rid)
    if g is None or not st:
        return 0
    mine = [e for e in st['fx'] if e['gen'] == g and e['seq'] is not None]
    st['fx'] = [e for e in st['fx'] if e['gen'] is None or e['gen'] > g]
    aid = conn.actor_id(rid)
    return sum(_erb(conn, rid, aid, e, m['hp']) for e in mine)


def result_death(conn, rid):
    """_apply_death (an actor of ours): a monster killed this diff gets no hp message; confirm what is left with HP 0."""
    st = conn.__dict__.get('ht', {}).get(rid)
    if not st:
        return 0
    mine = [e for e in st['fx'] if e['seq'] is not None]; st['fx'] = []
    aid = conn.actor_id(rid)
    return sum(_erb(conn, rid, aid, e, 0) for e in mine)


def mob_casts():
    """actionId -> sheet cast seconds of the monster kits (monster-skills.json rows are labelled MEASURED-static sheet values)."""
    global _mob_casts
    if _mob_casts is None:
        out = {}
        try:
            with open(MONSTER_SKILLS, encoding='utf-8') as f:
                doc = json.load(f)
            loads.append(MONSTER_SKILLS)
            for mob in (doc.get('mobs') or {}).values():
                for a in mob.get('actions') or []:
                    out.setdefault(int(a['actionId']), set()).add(float(a.get('castSeconds') or 0))
        except (OSError, ValueError, KeyError):
            out = {}
        _mob_casts = {k: next(iter(v)) for k, v in out.items() if len(v) == 1}
    return _mob_casts


def bar(conn, a, act, secs):
    """r_cast: the seconds an ActorCast shows. Enemy only, and only when the rules' cast IS the sheet cast (the 0.3 s rule is
    defined against the Action sheet); everything else is returned unchanged."""
    if not CASTBAR or a.get('kind') != 'enemy':
        return secs
    sheet = mob_casts().get(int(act or 0))
    if sheet is None or abs(sheet - secs) > CASTBAR_TOL_S or secs < CASTBAR_MIN_S:
        conn.L('MOBCASTBAR action %s %.2f s kept (%s)' % (act, secs, 'no sheet cast in monster-skills.json' if sheet is None else
                                                          'rules cast differs from sheet %.2f s' % sheet if abs(sheet - secs) > CASTBAR_TOL_S else 'shorter than %.1f s' % CASTBAR_MIN_S))
        return secs
    out = round(max(0.1, secs - CUT_S), 3)
    conn.L('MOBCASTBAR action %s rules %.2f s, bar %.2f s (INFERRED: minus %.2f s)' % (act, secs, out, CUT_S))
    return out
