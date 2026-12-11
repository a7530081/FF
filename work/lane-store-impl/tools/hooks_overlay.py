"""DELTA 2026-12-08d (商城 in-game overlay, HOOKS.md 10): edits on top of the MERGED section 8 and 9 code (same apply_text semantics).
Behind OF_STORE_OVERLAY (default OFF); needs OF_STORE=1 and OF_STORE_WEB=1. With the switch off every path is the section-9 behaviour."""

BRIDGE_OVERLAY_PY = [
    # O1. chat `store web`: overlay toggle when OF_STORE_OVERLAY=1 (falls back to the browser tab by itself), else the browser tab
    ("            self.L('STORE web opened %s' % stw.open_in_browser(srv.url()))\n",
     "            self.L('STORE web %s' % stw.open_store(srv))   # DELTA 2026-12-08d (HOOKS.md 10): overlay when OF_STORE_OVERLAY=1\n"),
]

LAUNCH_OVERLAY_PY = [
    # L1. the WebURL rows start overlay-ping.exe (toggle) instead of a browser, and the session file gets the game pid
    ("        PG=PGP+([store_web.weburl_page(store_web.new_session())] if os.environ.get('OF_STORE_WEB','0')=='1' else [])\n",
     "        # DELTA 2026-12-08d (HOOKS.md 10): OF_STORE_OVERLAY=1 -> every WebURL row is the path of our overlay-ping.exe (the client's own\n"
     "        # ShellExecute starts it; it toggles the in-game overlay over loopback). Without the exe the rows stay loopback URLs.\n"
     "        SW=store_web.new_session() if os.environ.get('OF_STORE_WEB','0')=='1' else None\n"
     "        OVT=store_web.overlay_ping_target(store_web.OVERLAY_PING) if SW and store_web.overlay_on() and store_web.OVERLAY_PING.is_file() else None\n"
     "        PG=PGP+([store_web.weburl_page(SW,target=OVT)] if SW else [])\n"
     "        if SW: store_web.note_game_pid(pi.pid)   # the front finds the game window from this pid (read-only) for the overlay\n"),
]

COPY = [
    ("drop/work/original-client-run/store_overlay.py", "work/original-client-run/store_overlay.py"),
    ("drop/work/original-client-run/test_store_overlay.py", "work/original-client-run/test_store_overlay.py"),
    ("drop/work/original-client-run/store_web.py", "work/original-client-run/store_web.py"),            # overlay endpoint, ping target
    ("drop/work/original-client-run/store-web-src/", "work/original-client-run/store-web-src/"),        # ?overlay=1 mode, Esc / close
    ("drop/tools/store/overlay-ping/Program.cs", "tools/store/overlay-ping/Program.cs"),
    ("drop/tools/store/build_overlay_ping.py", "tools/store/build_overlay_ping.py"),
    # then: python -I -B tools/store/build_overlay_ping.py  -> work/original-client-run/overlay-ping/overlay-ping.exe (local build, not in Git)
]
