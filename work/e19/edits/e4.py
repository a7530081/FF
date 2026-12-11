import sys; sys.path.insert(0, 'D:/Download/remake/work/e19/edits')
from ed import rep
BF = 'D:/Download/remake/work/original-client-run/bridge_front.py'
ZC = 'D:/Download/remake/work/original-client-run/zone_c.py'

# --- client trigger hook
rep(BF, """        if op == e3.C_TRIGGER:
            self._travel_trigger(p)
""", """        if op == e3.C_TRIGGER:
            self._travel_trigger(p)
            self._e19_trigger(p)
""")

# --- item use before sprint
rep(BF, """        if self._sprint_action(op, p):
            return
        d = e3.decode_action(op, p)""", """        if self._sprint_action(op, p):
            return
        if self._item_action(op, p):
            return
        d = e3.decode_action(op, p)""")

# --- last queued target (CT 3 echo filter)
rep(BF, """        pc['t'] = now; pc['sent'] = True; self.qslot = pc
""", """        pc['t'] = now; pc['sent'] = True; self.qslot = pc
        self.last_q_target = pc.get('target'); self.last_q_target_t = now
""")

# --- r_cancel: client-initiated cancel needs no ACS 700 (the client already ended its cast)
rep(BF, """            if seq is not None:
                # the client runs its own cast for this request: end it (MEASURED 0xa7b8f3 clears queued action and cast)""",
"""            if seq is not None and m.get('reason') != 'client-cancel':
                # the client runs its own cast for this request: end it (MEASURED 0xa7b8f3 clears queued action and cast)""")

# --- front-held statuses (food) next to sprint
rep(BF, """        for sid in extra:
            if sid not in have:
                out.append((sid, 0, 0.0, self.player)); have.add(sid)
        return out[:30]""", """        if rid == self.rules_player:
            for fs in list(self.__dict__.get('front_status', {}).values()):     # E19: food (item use) held by the front
                if fs['status'] not in have and fs['until'] > time.time():
                    out.append((fs['status'], fs['param'], round(fs['until'] - time.time(), 1), self.player)); have.add(fs['status'])
        for sid in extra:
            if sid not in have:
                out.append((sid, 0, 0.0, self.player)); have.add(sid)
        return out[:30]""")

# --- new methods, inserted before rules_id
rep(BF, """    def rules_id(self, actor_id):
        for rid, a in self.actors.items():""", r'''    # ---- E19 client requests (work/e19/re-triggers/findings.json; ClientTrigger 119: +0 u16 cmd, +4 p1, +8 p2, +0xc p3, +0x10 p4,
    # +0x18 u64 target; +0x14 is garbage). Tags: CT ids/fields MEASURED-STATIC (exe handlers), replies REF (Sapphire/Kawari) unless noted.
    CT_SET_TARGET, CT_WEAPON, CT_STATUS_OFF, CT_CAST_CANCEL, CT_HOWTO, CT_EMOTE = 3, 1, 104, 105, 306, 500
    CT_QUIET = (4, 420, 108, 830, 1011, 1002, 816)        # soft target, inventory ack, missing actor, inventory notice, achievements, zone event

    def _e19_trigger(self, p):
        if len(p) < 0x20 or not self.in_world or self.zoning:
            return
        cmd, = struct.unpack_from('<H', p, 0)
        p1, p2, p3, p4 = struct.unpack_from('<IIII', p, 4)
        tgt, = struct.unpack_from('<Q', p, 0x18)
        if cmd == self.CT_SET_TARGET:
            obj = p1 & 0xFFFFFFFF
            if obj in (0xE0000000, 0):
                self.L('CT3 target cleared'); return
            lq = self.__dict__.get('last_q_target')
            if lq == obj and time.time() - self.__dict__.get('last_q_target_t', 0) < 10:
                return                                  # the client re-targets the queued action's target itself: not a choice
            rid = self.rules_id(obj)
            if rid is None or rid == self.rules_player or not self.link:
                self.L('CT3 target %#x (not a rules actor)' % obj); return
            if rid == self.__dict__.get('player_target_rid'):
                return
            self.player_target_rid = rid
            self.L('CT3 player target %#x -> rules player-target %s' % (obj, rid))
            self.link.send(type='player-target', target=rid)
        elif cmd == self.CT_STATUS_OFF:
            sid = p1 & 0xFFFF
            sp = self.__dict__.get('sprint')
            self.L('CT104 status off %d (source %#x)' % (sid, p3))
            if sp and sp['status'] == sid:
                self.sprint = None; self._player_status(force=True); return
            fs = self.__dict__.get('front_status', {})
            if sid in fs:
                fs.pop(sid, None); self._player_status(force=True); return
            if self.link:
                self.link.send(type='status-off', statusId=sid)
        elif cmd == self.CT_CAST_CANCEL:
            act = p1
            self.L('CT105 cast cancel action %s' % act)
            # REF (Sapphire interruptAction): ACS 15 {538, 1, action, 1} ends the client cast bar
            self.c.ipc('ActorControlSelf', e3.p_acs(15, 538, 1, act, 1))
            if self.link:
                self.link.send(type='cast-cancel', actionId=act)
        elif cmd == self.CT_HOWTO:
            self.L('CT306 howto seen %d' % p1)
            if self.link:
                self.link.send(type='howto-seen', id=p1)
        elif cmd == self.CT_EMOTE:
            emote = p1 & 0xFFFF
            self.L('CT500 emote %d flags %#x target %#x' % (emote, p3, tgt))
            # REF (Sapphire/Kawari): ActorControlTarget cat 290 {emote, 0, flags} with the target id echoes the emote (the client plays it on
            # the server's answer; without it the emote does not play)
            self.send('ActorControlTarget', e3.p_act(290, emote, 0, p3, 0, target=tgt or INVALID), src=self.player)
            if self.link:
                self.link.send(type='emote', emote=emote, target=self.rules_id(tgt & 0xFFFFFFFF) if tgt else None)
        elif cmd == self.CT_WEAPON:
            self.L('CT1 weapon %s (client-local; no reply)' % p1)
        elif cmd in self.CT_QUIET:
            self.L('CT%d %#x %#x %#x %#x (no reply needed)' % (cmd, p1, p2, p3, p4))

    # ---- E19 item use (473 type 2: +4 item id (+1,000,000 HQ), +8 seq, +0x18 (container<<16)|slot or 0xFFFF.. from a hotbar)
    ITEM_EFFECT_KIND = 2

    def _item_action(self, op, p):
        if op != e3.C_ACTION or not self.link:
            return False
        d = e3.decode_action(op, p)
        if d is None or d.get('type') != 2:
            return False
        raw = d['action']; item = raw % 1000000; arg = d.get('arg', 0) & 0xFFFFFFFF
        c, s = arg >> 16, arg & 0xFFFF
        if c == 0xFFFF or c > 10000 or self.inv_mirror is None or (c, s) not in self.inv_mirror.slots:
            c = s = -1
            if self.inv_mirror is not None:        # a hotbar use names no slot: the first bag slot holding the item (bags 0..3)
                for (cc, ss), sl in sorted(self.inv_mirror.slots.items()):
                    if cc in (0, 1, 2, 3) and int(sl.get('item', 0)) == item:
                        c, s = cc, ss; break
        self.L('ITEM client 473 use %s item %d hq %s slot (%d,%d) seq %d' % (d, item, raw >= 1000000, c, s, d['seq']))
        self.item_uses = getattr(self, 'item_uses', {}); self.item_uses[d['seq']] = dict(item=raw, c=c, s=s)
        self.link.send(type='item-use', seq=d['seq'], item=raw, hq=raw >= 1000000, c=c, s=s, ctx=self.inv_alloc.next())
        return True

    def r_item_result(self, m):
        seq = int(m.get('seq') or 0); use = getattr(self, 'item_uses', {}).pop(seq, {})
        raw = int(use.get('item') or m.get('item') or 0)
        if not m.get('accepted'):
            self.c.ipc('ActorControlSelf', e3.p_acs(700, 0, 2, raw, 0, 0, seq))
            self.L('ITEM seq=%d refused: %s (ACS 700)' % (seq, m.get('reason'))); return
        atype = int(m.get('actionType') or 0); amount = int(m.get('amount') or 0)
        self.global_seq += 1
        eff = [effect_heal(amount)] if atype in (847, 848) and amount > 0 else []
        b = bytearray(e3.p_effect(self.player, raw, self.global_seq, eff, self.rot, src_seq=seq, anim_lock=0.6))
        struct.pack_into('<H', b, 0x1c, atype & 0xFFFF); b[0x1f] = self.ITEM_EFFECT_KIND      # REF: item effects name ItemAction.Type, kind 2
        self.send('Effect', bytes(b), src=self.player)
        inv = m.get('inv') or {}
        if self.inv_mirror is not None and inv.get('accepted'):
            self.inv_mirror.apply(inv.get('changed', []), inv.get('itemLevel'))
        self._inv_send(flow.reply_to_server_change(inv, class_job=self.a.char_class, log=self.L))
        if atype == 844 and int(m.get('statusId') or 0):
            sid = int(m['statusId']); secs = float(m.get('seconds') or 1800)
            self.front_status = self.__dict__.get('front_status', {})
            self.front_status[sid] = dict(status=sid, param=int(m.get('param') or 0), until=time.time() + secs)
            self._player_status(force=True)
        if atype == 848 and amount:
            self.player_mp = min(self.player_mp_max or self.player_mp + amount, self.player_mp + amount)
        self.L('ITEM seq=%d accepted: item %d type %d amount %d status %s recast %s s' % (seq, raw, atype, amount, m.get('statusId'), m.get('recastSeconds')))

    def r_status_off_result(self, m):
        self.L('STATUSOFF rules removed %s of status %s' % (m.get('removed'), m.get('statusId')))
        self._player_status(force=True)

    def r_cast_cancel_result(self, m):
        self.L('CASTCANCEL rules accepted=%s' % m.get('accepted'))

    def rules_id(self, actor_id):
        for rid, a in self.actors.items():''')

# --- zone_c: per-id HowTo bits from the rules (37 bytes 0x5e6..0x60a)
rep(ZC, """    if c.get('howto_seen', 0):
        b[0x5e6:0x5e6 + 36] = bytes([0xff]) * 36""", """    # E19: the bitmap is 37 bytes (0x5e6..0x60a, work/e19/re-triggers MEASURED-STATIC); per-id bits from the rules' howtoSeen list
    # (CT 306 stores them), bit = id LSB-first (INFERRED, same order as the unlock-link mask).
    if c.get('howto_seen', 0):
        b[0x5e6:0x5e6 + 37] = bytes([0xff]) * 37
    for hid in c.get('howto_list') or ():
        hid = int(hid)
        if 0 <= hid < 37 * 8:
            b[0x5e6 + (hid >> 3)] |= 1 << (hid & 7)""")
rep(ZC, """        self.chara.update(pos=a.pos, rot=a.rot, hp=a.hp, mp=a.mp, level=a.char_level)
""", """        self.chara.update(pos=a.pos, rot=a.rot, hp=a.hp, mp=a.mp, level=a.char_level)
        self.chara['howto_list'] = list((m or {}).get('howtoSeen') or [])
""")
print('ok')
