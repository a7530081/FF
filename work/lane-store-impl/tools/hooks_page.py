"""DELTA 2026-12-08b (商城 page): bridge_front.py / launch_mem.py edits, anchored on the files AFTER the first store drop was merged.
Applied with tools/hooks.py apply_text semantics (idempotent; LF/CRLF anchor variants). Every behaviour is behind OF_STORE_PAGE (default off)
and needs OF_STORE=1 (the existing store switch) for the rules side."""

BRIDGE_PAGE_PY = [
    # P1. import (after the store_flow import)
    ("    import store_flow as stf\nexcept ImportError:   # pragma: no cover\n    stf = None\n",
     "    import store_flow as stf\nexcept ImportError:   # pragma: no cover\n    stf = None\n"
     "try:   # store lane DELTA 2026-12-08b: 商城 page (InclusionShop window + injected rows); OF_STORE_PAGE=1 only\n"
     "    import store_page as stp\n"
     "except ImportError:   # pragma: no cover\n"
     "    stp = None\n"),
    # P2. chat: the bare keyword 「商城」 (a hotbar macro `/s 商城`) opens the page
    ("                if stf is not None and self._store_on() and text.split()[:1] == ['store']:\n",
     "                if stp is not None and self._store_on() and stp.enabled('OF_STORE_PAGE') and stp.parse_open(ch[1].strip().lstrip('!/')):\n"
     "                    self._store_page_open('chat')\n"
     "                    return\n"
     "                if stf is not None and self._store_on() and text.split()[:1] == ['store']:\n"),
    # P3. client packets: CT 0xF101 (MainCommand entry) and the page's own event handler 0x3A000C
    ("        if d and d.get('handler') == stf.INN_BED_HANDLER:\n            return self._store_bed(d)\n",
     "        if d and stp is not None and d.get('handler') == stp.SHOP_HANDLER and self.__dict__.get('store_page') is not None:\n"
     "            return self._store_page_event(d)\n"
     "        if d and d.get('handler') == stf.INN_BED_HANDLER:\n            return self._store_bed(d)\n"),
    ("            if t['cmd'] == stf.CT_STORE_BUY and stf.enabled('OF_STORE_FITTING_PATCH'):\n",
     "            if stp is not None and stp.is_open_trigger(t) and stp.enabled('OF_STORE_PAGE_MENU'):\n"
     "                self._store_page_open('main command')\n"
     "                return True\n"
     "            if t['cmd'] == stf.CT_STORE_BUY and stf.enabled('OF_STORE_FITTING_PATCH'):\n"),
    # P4. store-result: the page's pending purchase first
    ("    def r_store_result(self, m):\n",
     "    def _store_page_open(self, why):\n"
     "        if not stp.pages_ready():\n"
     "            self.L('STORE page refused: pages missing, hash mismatch or not injected by launch_mem (OF_STORE_PAGE)'); return\n"
     "        if self.__dict__.get('store_page') is not None and self.store_page.open:\n"
     "            self.L('STORE page reopened (%s): previous session dropped' % why)   # a failed client-side open must not lock it\n"
     "        self.store_page = stp.StorePageFlow(stf.ep.game_object_id(self.player), stp.load_map(), mail_fallback=stf.enabled('OF_STORE_MAIL'))\n"
     "        self._store_send(self.store_page.start(), 'store page open via %s (INF: measurement P1/P2)' % why)\n"
     "\n"
     "    def _store_page_event(self, d):\n"
     "        pg = self.store_page\n"
     "        if d['kind'] == 'yield':\n"
     "            msg, steps = pg.on_yield(d['scene'], d.get('yield_id', 0), d.get('params') or [], self.inv_alloc.next())\n"
     "            self.L('STORE page %s -> %s' % (pg.notes[-1] if pg.notes else d, msg))\n"
     "            if msg:\n"
     "                self.link.send(**msg)\n"
     "            self._store_send(steps, 'store page refusal')\n"
     "            return True\n"
     "        if d['kind'] in ('return', 'return_ext'):\n"
     "            steps = pg.on_return(d['scene'], d.get('params') or [])\n"
     "            self.L('STORE page %s' % pg.notes[-1])\n"
     "            if steps:\n"
     "                self._store_send(steps, 'store page close')\n"
     "                self.store_page = None\n"
     "                self._conditions_release('store page EventFinish')\n"
     "            return True\n"
     "        return False\n"
     "\n"
     "    def r_store_result(self, m):\n"
     "        pg = self.__dict__.get('store_page')\n"
     "        if pg is not None and pg.pending is not None and m.get('ctx') == pg.pending['ctx']:\n"
     "            if m.get('accepted') and self.inv_mirror is not None and m.get('changed'):\n"
     "                self.inv_mirror.apply(m.get('changed', []), None)\n"
     "            retry, steps = pg.on_result(m, self.inv_alloc.next)\n"
     "            if retry:\n"
     "                self.L('STORE page bag full -> mailbox'); self.link.send(**retry); return\n"
     "            self._store_send(steps, 'store page result %s' % m.get('reason'))\n"
     "            if m.get('state'):\n"
     "                self.store_state = m['state']\n"
     "            return\n"),
]

LAUNCH_PAGE_PY = [
    ("    for rva,orig,new in E3:\n",
     "    # store lane DELTA 2026-12-08b (work/lane-store-impl/HOOKS.md 8): 商城 page. OF_STORE_PAGE=1 (default OFF). Our sheet pages\n"
     "    # (tools/store/build_store_pages.py -> work/original-client-run/store-pages/, hash-checked against data/original-client/store/\n"
     "    # store-page-map.json) go into one RW block that is never freed; an 8-byte hook at 0x1f561bf (after the Excel page parser 0x1f56190\n"
     "    # got the page bytes from [res]+0x20) jumps to a 100-byte cave at 0x1fcdec0 that swaps a page whose first 0x28 bytes match. MS static.\n"
     "    try: os.remove(os.path.join(os.path.dirname(os.path.abspath(__file__)),'logs','store-page-injected.json'))   # stale marker of an older launch\n"
     "    except OSError: pass\n"
     "    if os.environ.get('OF_STORE_PAGE','0')=='1':\n"
     "        sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import store_page, store_page_cave\n"
     "        PG=store_page.launcher_pages()\n"
     "        if PG:\n"
     "            k.VirtualAllocEx.restype=ctypes.c_void_p; k.VirtualAllocEx.argtypes=[w.HANDLE,ctypes.c_void_p,ctypes.c_size_t,w.DWORD,w.DWORD]\n"
     "            SZ=len(store_page_cave.block_bytes(0,PG)); BA=k.VirtualAllocEx(pi.hp,None,SZ,0x3000,0x04); assert BA,ctypes.get_last_error()\n"
     "            BLK=store_page_cave.block_bytes(BA,PG)\n"
     "            assert k.WriteProcessMemory(pi.hp,BA,BLK,len(BLK),ctypes.byref(n)) and n.value==len(BLK)\n"
     "            E3+=store_page_cave.patches(BA)   # cave first, then the hook\n"
     "            store_page.write_marker(store_page.load_map()['mapSha256'],pi.pid)   # the bridge opens the page only for this map\n"
     "    for rva,orig,new in E3:\n"),
]

COPY = [  # lane drop -> final place
    ("drop/work/original-client-run/store_page.py", "work/original-client-run/store_page.py"),
    ("drop/work/original-client-run/store_page_cave.py", "work/original-client-run/store_page_cave.py"),
    ("drop/work/original-client-run/test_store_page.py", "work/original-client-run/test_store_page.py"),
    ("drop/tools/store/exdio.py", "tools/store/exdio.py"),
    ("drop/tools/store/build_store_pages.py", "tools/store/build_store_pages.py"),
    ("drop/data/original-client/store/store-page-map.json", "data/original-client/store/store-page-map.json"),
]
