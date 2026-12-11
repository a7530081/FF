"""DELTA 2026-12-08c (商城 web front): bridge_front.py edits. Apply AFTER hooks_page.BRIDGE_PAGE_PY (same apply_text semantics). The
launcher edit LAUNCH_WEB_PY is anchored on the MERGED section-8 page block (one block, one cave for both). Behind OF_STORE_WEB (default OFF) and OF_STORE=1."""

BRIDGE_WEB_PY = [
    # W1. import
    ("    import store_page as stp\nexcept ImportError:   # pragma: no cover\n    stp = None\n",
     "    import store_page as stp\nexcept ImportError:   # pragma: no cover\n    stp = None\n"
     "try:   # store lane DELTA 2026-12-08c: 商城 web front (loopback HTTP, same rules); OF_STORE_WEB=1 only\n"
     "    import store_web as stw\n"
     "except ImportError:   # pragma: no cover\n"
     "    stw = None\n"),
    # W2. attach the bridge that is in the world (starts the loopback server once per front process)
    ("    def _store_on(self):\n        return stf is not None and self.link is not None and stf.enabled('OF_STORE')\n",
     "    def _store_on(self):\n"
     "        on = stf is not None and self.link is not None and stf.enabled('OF_STORE')\n"
     "        if on and stw is not None and stw.CURRENT is not self and self.__dict__.get('in_world') and stw.enabled('OF_STORE_WEB'):\n"
     "            try:\n"
     "                stw.attach(self, self.L)\n"
     "            except OSError as e:\n"
     "                self.L('STORE web server not started: %r' % (e,))\n"
     "        return on\n"),
    # W3. chat `store web`: the OS opens our loopback page (never another URL)
    #     (anchored before the merged page check, outside its replaced block, so both stay idempotent)
    ("                if stp is not None and self._store_on() and stp.enabled('OF_STORE_PAGE') and stp.parse_open(ch[1].strip().lstrip('!/')):\n",
     "                if stw is not None and self._store_on() and stw.enabled('OF_STORE_WEB') and text == 'store web':\n"
     "                    self._store_web_open()\n"
     "                    return\n"
     "                if stp is not None and self._store_on() and stp.enabled('OF_STORE_PAGE') and stp.parse_open(ch[1].strip().lstrip('!/')):\n"),
    # (no edit inside r_store_result: store_web.attach wraps the instance's r_store_result so web purchases wake first)
    # W4. method
    ("    def r_store_state(self, m):\n",
     "    def _store_web_open(self):\n"
     "        srv = stw._SERVER\n"
     "        if srv is None:\n"
     "            self.L('STORE web: server not running'); return\n"
     "        try:\n"
     "            self.L('STORE web opened %s' % stw.open_in_browser(srv.url()))\n"
     "        except (OSError, ValueError) as e:\n"
     "            self.L('STORE web open failed: %r' % (e,))\n"
     "\n"
     "    def r_store_state(self, m):\n"),
]

LAUNCH_WEB_PY = [
    ("    if os.environ.get('OF_STORE_PAGE','0')=='1':\n"
     "        sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import store_page, store_page_cave\n"
     "        PG=store_page.launcher_pages()\n",
     "    # DELTA 2026-12-08c (HOOKS.md 9): OF_STORE_WEB=1 adds the WebURL page (every TC web link -> our loopback store URL; a new token\n"
     "    # per launch in logs/store-web.json) to the same block and cave.\n"
     "    if os.environ.get('OF_STORE_PAGE','0')=='1' or os.environ.get('OF_STORE_WEB','0')=='1':\n"
     "        sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import store_page, store_page_cave, store_web\n"
     "        PGP=store_page.launcher_pages() if os.environ.get('OF_STORE_PAGE','0')=='1' else []\n"
     "        PG=PGP+([store_web.weburl_page(store_web.new_session())] if os.environ.get('OF_STORE_WEB','0')=='1' else [])\n"),
    ("            store_page.write_marker(store_page.load_map()['mapSha256'],pi.pid)",
     "            if PGP: store_page.write_marker(store_page.load_map()['mapSha256'],pi.pid)"),
]

COPY = [
    ("drop/work/original-client-run/store_web.py", "work/original-client-run/store_web.py"),
    ("drop/work/original-client-run/test_store_web.py", "work/original-client-run/test_store_web.py"),
    ("drop/work/original-client-run/store-web-src/", "work/original-client-run/store-web-src/"),
    ("drop/tools/store/build_web_data.py", "tools/store/build_web_data.py"),
]
