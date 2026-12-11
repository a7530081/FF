"""bridge_front.py / zone_c.py / launch_mem.py edits for the store (HOOKS.md section 1). Exact anchors of the 2026-12-08 files; applied
to COPIES by tools/check_front_hooks.py (py_compile + the front's own tests). Every behaviour is behind OF_STORE* (default off)."""

BRIDGE_PY = [
    # 1. import
    ("import weather_front as wf",
     "try:   # store lane (work/lane-store-impl): 水晶商城 (改編); every use is behind OF_STORE* (default off), read at call time\n"
     "    import store_flow as stf\n"
     "except ImportError:   # pragma: no cover\n"
     "    stf = None\n"
     "import weather_front as wf"),
    # 2. Link: last store-state
    ("        self.travel = None; self.travel_ev = threading.Event()       # E19 world task 2: the last `travel-state` message (login mount list)\n",
     "        self.travel = None; self.travel_ev = threading.Event()       # E19 world task 2: the last `travel-state` message (login mount list)\n"
     "        self.store = None; self.store_ev = threading.Event()         # store lane: the last `store-state` message (login unlock lists)\n"),
    # 3. Link.request_store
    ("    def request_flight(self, timeout=10):\n",
     "    def request_store(self, timeout=10):\n"
     "        \"\"\"store lane (OF_STORE=1, called by zone_c.burst_a before PlayerSetup): StoreHost.Sync (minions, orchestrion, glassesStyles,\n"
     "        unlockLinks, mountOrders, balance, mailbox). None when it does not answer; the login then has no store bits.\"\"\"\n"
     "        self.store = None; self.store_ev.clear()\n"
     "        self.send(type='store-sync')\n"
     "        if not self.store_ev.wait(timeout):\n"
     "            self.log('RULES sent no store-state within %ss' % timeout)\n"
     "            return None\n"
     "        return self.store\n"
     "\n"
     "    def request_flight(self, timeout=10):\n"),
    # 4. Link reader
    ("                elif m.get('type') == 'travel-state':",
     "                elif m.get('type') == 'store-state':         # store lane: answers request_store; also goes on to the zone connection\n"
     "                    self.store = m; self.store_ev.set()\n"
     "                elif m.get('type') == 'travel-state':"),
    # 5. client packets: store triggers / mail claim / the store's own event handler first
    ("        self._events_client(op, p)         # events lane:",
     "        if stf is not None and self._store_client(op, p):\n"
     "            return\n"
     "        self._events_client(op, p)         # events lane:"),
    # 6. chat `store ...` (text kept verbatim: TC names)
    ("                text = ch[1].strip().lstrip('!/').lower()\n",
     "                text = ch[1].strip().lstrip('!/').lower()\n"
     "                if stf is not None and self._store_on() and text.split()[:1] == ['store']:\n"
     "                    self._store_chat(ch[1].strip().lstrip('!/'))\n"
     "                    return\n"),
    # 7. item use refused: the rules' LogMessage (1269 already learned) after ACS 700
    ("            self.L('ITEM seq=%d refused: %s (ACS 700)' % (seq, m.get('reason'))); return\n",
     "            self.L('ITEM seq=%d refused: %s (ACS 700)' % (seq, m.get('reason')))\n"
     "            if stf is not None and m.get('unlock') is not None:\n"
     "                self._store_send(stf.item_refusal_steps(m), 'item refused')\n"
     "            return\n"),
    # 8. item use accepted: the unlock ACS (+ UnlockLink log row)
    ("        self.L('ITEM seq=%d accepted: item %d type %d amount %d status %s recast %s s' % (seq, raw, atype, amount, m.get('statusId'), m.get('recastSeconds')))\n",
     "        self.L('ITEM seq=%d accepted: item %d type %d amount %d status %s recast %s s' % (seq, raw, atype, amount, m.get('statusId'), m.get('recastSeconds')))\n"
     "        if stf is not None and m.get('unlock'):\n"
     "            self._store_unlocked(m['unlock'])\n"),
    # 9. store methods
    ("    def r_status_off_result(self, m):\n",
     "    # ---- store lane (work/lane-store-impl/HOOKS.md; store_flow.py builds the packets; rules side StoreHost.cs). OF_STORE=1 only\n"
     "    STORE_LIST_KEY = {'minion': 'minions', 'orchestrion': 'orchestrion', 'facewear': 'glassesStyles', 'unlock-link': 'unlockLinks', 'mount': 'mountOrders'}\n"
     "\n"
     "    def _store_on(self):\n"
     "        return stf is not None and self.link is not None and stf.enabled('OF_STORE')\n"
     "\n"
     "    def _store_send(self, steps, why=''):\n"
     "        for s in steps:\n"
     "            self.c.ipc(s.name, s.payload, opcode=s.opcode, src=s.src)\n"
     "        if steps:\n"
     "            self.L('STORE %s: sent %s' % (why, [(s.name, s.opcode, len(s.payload)) for s in steps]))\n"
     "\n"
     "    def _store_session(self):\n"
     "        fs = self.__dict__.get('store_fitting')\n"
     "        if fs is None:\n"
     "            fs = self.store_fitting = stf.FittingSession(confirm=stf.enabled('OF_STORE_CONFIRM'), mail=stf.enabled('OF_STORE_MAIL'))\n"
     "        return fs\n"
     "\n"
     "    def _store_client(self, op, p):\n"
     "        \"\"\"True = a store packet, consumed: CT 0xF100 (try-on 購買, OF_STORE_FITTING_PATCH), CT 102/103 minion, CT 455 facewear, client 352\n"
     "        mail claim, event packets of the inn bed handler 0xB0014 while the store runs it.\"\"\"\n"
     "        if not self._store_on() or not self.in_world or self.zoning:\n"
     "            return False\n"
     "        if op == e3.C_TRIGGER:\n"
     "            t = stf.decode_trigger(p)\n"
     "            if t is None:\n"
     "                return False\n"
     "            st = self.__dict__.get('store_state') or {}\n"
     "            if t['cmd'] == stf.CT_STORE_BUY and stf.enabled('OF_STORE_FITTING_PATCH'):\n"
     "                msg, steps = self._store_session().on_buy_press(t, self.inv_alloc.next())\n"
     "                self.L('STORE CT 0xF100 p1=%d p2=%#x p3=%d p4=%d -> %s' % (t['p1'], t['p2'], t['p3'], t['p4'], msg))\n"
     "                if msg:\n"
     "                    self.link.send(**msg)\n"
     "                self._store_send(steps, 'fitting press')\n"
     "                return True\n"
     "            if t['cmd'] in (stf.CT_SUMMON_MINION, stf.CT_DESPAWN_MINION):\n"
     "                steps, row = stf.minion_steps(t['cmd'], t['p1'], st.get('minions') or [])\n"
     "                self.L('STORE CT %d minion %d -> %s' % (t['cmd'], t['p1'], 'not unlocked' if row is None else row))\n"
     "                self._store_send(steps, 'minion')\n"
     "                return True\n"
     "            if t['cmd'] == stf.CT_EQUIP_GLASSES:\n"
     "                if self.__dict__.get('store_glasses') is None:\n"
     "                    self.store_glasses = stf.load_glasses_styles()\n"
     "                steps = stf.glasses_steps(t['p1'], t['p2'], st.get('glassesStyles') or [], self.store_glasses)\n"
     "                self.L('STORE CT 455 glasses slot %d row %d -> %s' % (t['p1'], t['p2'], 'sent' if steps else 'style not unlocked'))\n"
     "                self._store_send(steps, 'glasses')\n"
     "                return True\n"
     "            return False\n"
     "        if op == stf.C_MAIL_CLAIM:\n"
     "            self.L('STORE client 352 mail claim')\n"
     "            self.link.send(**stf.mail_claim_message(self.inv_alloc.next()))\n"
     "            return True\n"
     "        try:\n"
     "            d = stf.ep.decode_client(op, p)\n"
     "        except Exception:\n"
     "            d = None\n"
     "        if d and d.get('handler') == stf.INN_BED_HANDLER:\n"
     "            return self._store_bed(d)\n"
     "        return False\n"
     "\n"
     "    def _store_bed(self, d):\n"
     "        bed = self.__dict__.get('store_bed')\n"
     "        if d['kind'] == 'Talk':\n"
     "            if not stf.enabled('OF_STORE_FITTING_PATCH'):\n"
     "                return False                       # without the patch the window cannot buy: the bed stays with the events lane\n"
     "            self.store_bed = stf.InnBedFlow(d['target'], self._store_session())\n"
     "            op, pl = stf.ep.event_start(d['target'], stf.INN_BED_HANDLER, stf.ep.EVENT_TYPE['Talk'])\n"
     "            self.c.ipc('EventStart', pl, opcode=op)\n"
     "            self._store_send(self.store_bed.start(), 'inn bed menu')\n"
     "            return True\n"
     "        if d['kind'] in ('return', 'return_ext') and bed is not None:\n"
     "            steps = bed.on_return(d['scene'], d.get('params') or [])\n"
     "            self._store_send(steps, 'inn bed scene %d' % d['scene'])\n"
     "            if any(s.name == 'EventFinish' for s in steps):\n"
     "                self.store_bed = None\n"
     "                self._conditions_release('store EventFinish')\n"
     "            return True\n"
     "        return False\n"
     "\n"
     "    def _store_chat(self, raw):\n"
     "        msg = stf.parse_chat(raw, self.inv_alloc.next(), mail=stf.enabled('OF_STORE_MAIL'))\n"
     "        if msg is None:\n"
     "            self.L('STORE chat: usage store buy <item id|TC name> [mail] | store mail | store balance | store open (%r)' % raw)\n"
     "            return\n"
     "        if isinstance(msg, tuple):\n"
     "            if not stf.enabled('OF_STORE_FITTING_PATCH'):\n"
     "                self.L('STORE open refused: OF_STORE_FITTING_PATCH=0 (the window could not buy)'); return\n"
     "            tgt = stf.ep.game_object_id(self.player)\n"
     "            sess = self._store_session(); sess.opened()\n"
     "            self.store_bed = stf.InnBedFlow(tgt, sess, opened_by_server=True)\n"
     "            self._store_send(stf.fitting_open_steps(tgt), 'store open (INF: measurement M2)')\n"
     "            return\n"
     "        self.L('STORE chat -> %s' % msg)\n"
     "        self.link.send(**msg)\n"
     "\n"
     "    def _store_unlocked(self, u):\n"
     "        self._store_send(stf.unlock_steps(u), 'unlock %s %s' % (u.get('kind'), u.get('row')))\n"
     "        st = self.__dict__.get('store_state') or {}\n"
     "        key = self.STORE_LIST_KEY.get(u.get('kind'))\n"
     "        val = (u.get('args') or [0])[0] if u.get('kind') == 'facewear' else u.get('order') if u.get('kind') == 'mount' else u.get('row')\n"
     "        if key and val is not None and val not in st.setdefault(key, []):\n"
     "            st[key].append(val)\n"
     "        self.store_state = st\n"
     "\n"
     "    def r_store_state(self, m):\n"
     "        self.store_state = m\n"
     "        self.L('STORE state: balance %s minions %d mailbox %d' % (m.get('balance'), len(m.get('minions') or []), len(m.get('mailbox') or [])))\n"
     "\n"
     "    def r_store_result(self, m):\n"
     "        if m.get('accepted') and self.inv_mirror is not None and m.get('changed'):\n"
     "            self.inv_mirror.apply(m.get('changed', []), None)\n"
     "        self._store_send(stf.store_result_steps(m, log=self.L), 'store-result %s' % m.get('op'))\n"
     "        if m.get('op') == 'quote' and m.get('accepted'):\n"
     "            self.L('STORE quote %s total %s (press again within %ss to buy)' % (m.get('bought'), m.get('total'), stf.CONFIRM_SECONDS))\n"
     "        self.L('STORE %s %s -> %s balance %s' % (m.get('op'), m.get('entry'), 'accepted' if m.get('accepted') else 'refused: %s' % m.get('reason'), m.get('balance')))\n"
     "        if m.get('state'):\n"
     "            self.store_state = m['state']\n"
     "\n"
     "    def r_status_off_result(self, m):\n"),
]

ZONE_C_PY = [
    ("                ps = bytes(b)\n            self.ipc('PlayerSetup', ps)\n",
     "                ps = bytes(b)\n"
     "            # store lane (OF_STORE=1): minions 0x60b, glasses 0x2fd, unlock links 0x363, orchestrion 0x9dd, mounts 0x2cc from StoreHost.Sync\n"
     "            if bf.stf is not None and bf.stf.enabled('OF_STORE') and getattr(self.a, 'bridge', 0) and hasattr(bf.LINK, 'request_store'):\n"
     "                sstate = bf.LINK.request_store(10)\n"
     "                self.e3.store_state = sstate\n"
     "                ps = bf.stf.patch_player_setup(ps, sstate)\n"
     "                self.L('STORE login unlock lists: %s' % ({k: (sstate or {}).get(k) for k in ('minions', 'orchestrion', 'glassesStyles', 'unlockLinks', 'balance')},))\n"
     "            self.ipc('PlayerSetup', ps)\n"),
]

LAUNCH_MEM_PY = [
    ("    for rva,orig,new in E3:\n",
     "    # store lane (work/lane-store-impl, work/lane-store-re/patch.json option B; OF_STORE_FITTING_PATCH=1, default OFF): the try-on window's\n"
     "    # 購買 button (jump-table entry 0xdd6cf0, value 0) goes to a 158-byte cave at 0x1fcdd40..0x1fcddde that sends ClientTrigger 119\n"
     "    # cmd 0xF100 {entry, sub, category, piece} and exits normally (window stays open). Cave after the E10 move cave (ends 0x1fcdd1b), below\n"
     "    # the page end 0x1fce000. Revert = write 8b6bdd00 back to 0xdd6cf0. MS by disassembly; the runtime effect is measurement M1.\n"
     "    if os.environ.get('OF_STORE_FITTING_PATCH','0')=='1':\n"
     "        STORE_CAVE='488b472831d24531c04531c9c7442420000000004885c07476440fb748044183f920730c4d6bd170460fb74c1008eb034531c980b8481100000074530fb688491100004869c9880300004c8b90100e00004c8b98180e00004d29d34c39d9732f4901ca418b12440fb6804a1100004181f8ff0000007418453b8280030000730f418d4801c1e107418b0c0a894c2420b900f10000e8870faafee9f38ee0fe'\n"
     "        E3+=[(0x1fcdd40,'00'*(len(STORE_CAVE)//2),STORE_CAVE),(0xdd6cf0,'8b6bdd00','40ddfc01')]   # cave first, then the table entry\n"
     "    for rva,orig,new in E3:\n"),
]
