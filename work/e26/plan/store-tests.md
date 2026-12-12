# Store front tests: test_store_host.py / test_store_overlay.py

Labels: MEASURED / INFERRED / OPEN. Nothing was edited in the tree; the diff below is not applied.

## Result of running them now (MEASURED)
- 2026-12-12, `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8` on each file, this session: both ended `ALL PASS`
  (host: follow check PASS; overlay: `content margins ... (17, 84, 15, 16) dpi 288`, top margin > 0 PASS, follow PASS).
  A first overlay run also printed a `ConnectionResetError [WinError 10054]` traceback tail (from a helper thread in the test; the run still ended ALL PASS, a second run had none).
- Logged failures (MEASURED): `work/e26/s3/logs/py-test_store_host.py.log:18` FAIL follows the game window move/resize ((155,167,2565,1480) vs want (246,221,2128,1125));
  `py-test_store_overlay.py.log:8` FAIL top margin > 0 with inset (0,0,0,0), open took 3.3s (passing run: 0.4s); `:13` FAIL follows ((139,169,1421,918) vs (256,228,1188,711)).
  In both failing logs the "shown again with the game in front" line still PASSes (it is explicitly not asserted on foreground), so the test never noticed the dummy was not in front.

## Root cause
- MEASURED: the product code only positions/measures while the game (or the overlay itself) is the foreground window; otherwise it hides and returns:
  `tools/store/store-host/Program.cs:203-212` (`Follow`: `!mine` -> hide, return) and `work/original-client-run/store_overlay.py:322-335` (`_follow`, `mine` test; `_measure` is also called from this loop at :342). Poll is 30 ms (`poll=0.03`, `follow.Interval = 30`), so the fixed `time.sleep(0.4)` at `test_store_host.py:204` / `test_store_overlay.py:149` is not a timing problem when the dummy is in front.
- MEASURED: the failing rects equal the pre-move placement (stale), i.e. Follow did not run its SetWindowPos branch. The dummy only requests foreground once, in `dummy_thread` (`test_store_host.py:66`, `test_store_overlay.py:61`), a plain `SetForegroundWindow` which Windows refuses to a process not in front (suite/background runs). Passing runs happened with the dummy in front.
- INFERRED (consistent with the logs, not directly logged: no foreground HWND in old logs): same cause for the overlay's `inset == (0,0,0,0)` - the renderer child is measured by the follow thread, which is idle while not in front, plus a slow cold start (3.3s). Same conclusion as `work/codex/store/report.md` (which could not assert it either).
- Not a product bug: the host/overlay behaviour (do not move when not in front) is intended; the tests assumed foreground without ensuring it.
- OPEN: real-client behaviour of the store in the game is not covered by these dummy-window tests.

## Ready-to-apply patch (not applied)
Forces the dummy to the foreground (ALT tap + AttachThreadInput), asserts that it got it, and polls up to 8 s instead of a fixed 0.4 s; the overlay top-margin check polls for the measured inset. Apply from repo root: `git apply --ignore-whitespace work/e26/plan/store-tests.md`-style extraction is not possible, so copy the fenced diff into a .patch file first (paths a/ b/ relative to repo root). Syntax checked with ast.parse only; NOT run (needs interactive desktop).
Alternative already prepared by another lane: `work/codex/store/local-window-tests.patch` (same idea, imports a helper `store_window_test_checks`, not present in the tree; this diff is self-contained).

```diff
--- a/work/original-client-run/test_store_host.py
+++ b/work/original-client-run/test_store_host.py
@@ -36,6 +36,35 @@
 DATA = next((p for p in (REPO / 'work/lane-store-impl/web/out', HERE / 'store-web') if (p / 'data.json').is_file()), HERE / 'store-web')
 u32, k32, gdi = so.u32, so.k32, so.gdi
 so.set_dpi_aware()
+
+def force_foreground(hwnd, secs=5.0):
+    """SetForegroundWindow is refused for a process that is not in front (suite runs). Follow in the host/overlay only
+    positions while the game is in front, so make the dummy foreground (ALT tap + thread attach)."""
+    end = time.time() + secs
+    while time.time() < end:
+        fg = u32.GetForegroundWindow()
+        if fg == hwnd:
+            return True
+        me = k32.GetCurrentThreadId()
+        other = u32.GetWindowThreadProcessId(fg, None) if fg else 0
+        if other and other != me:
+            u32.AttachThreadInput(me, other, True)
+        u32.keybd_event(0x12, 0, 0, 0); u32.keybd_event(0x12, 0, 2, 0)
+        u32.BringWindowToTop(hwnd); u32.SetForegroundWindow(hwnd)
+        if other and other != me:
+            u32.AttachThreadInput(me, other, False)
+        time.sleep(0.2)
+    return u32.GetForegroundWindow() == hwnd
+
+
+def wait_until(pred, secs=8.0):
+    end = time.time() + secs
+    while time.time() < end:
+        v = pred()
+        if v:
+            return v
+        time.sleep(0.1)
+    return pred()
 u32.GetWindowRgn.argtypes = [w.HWND, w.HANDLE]
 gdi.DeleteObject.argtypes = [w.HANDLE]
 
@@ -201,9 +230,11 @@
         check('still on our page after the blocked navigation', json.loads(ov.eval('location.origin') or 'null') == 'http://127.0.0.1:%d' % web.port)
         # ---- follow / hide
         u32.SetWindowPos(G, None, 160, 100, 2300, 1300, so.SWP_NOZORDER | so.SWP_NOACTIVATE)
-        time.sleep(0.4)
-        c = so.client_rect_screen(G); want = so.layout(c, u32.GetDpiForWindow(G) or 96)
-        check('follows the game window move/resize', wrect(h) == (want[0], want[1], want[0] + want[2], want[1] + want[3]), (wrect(h), want))
+        check('dummy is foreground (Follow only positions while the game is in front)', force_foreground(G))
+        def _want():
+            c = so.client_rect_screen(G); want = so.layout(c, u32.GetDpiForWindow(G) or 96)
+            return (want[0], want[1], want[0] + want[2], want[1] + want[3])
+        check('follows the game window move/resize', bool(wait_until(lambda: wrect(h) == _want())), (wrect(h), _want()))
         u32.ShowWindow(G, 6); time.sleep(0.4)
         check('hidden while the game is minimised', not u32.IsWindowVisible(h))
         u32.ShowWindow(G, 9); time.sleep(0.6)
--- a/work/original-client-run/test_store_overlay.py
+++ b/work/original-client-run/test_store_overlay.py
@@ -34,6 +34,35 @@
 u32, k32, gdi = so.u32, so.k32, so.gdi
 so.set_dpi_aware()
 
+def force_foreground(hwnd, secs=5.0):
+    """SetForegroundWindow is refused for a process that is not in front (suite runs). Follow in the host/overlay only
+    positions while the game is in front, so make the dummy foreground (ALT tap + thread attach)."""
+    end = time.time() + secs
+    while time.time() < end:
+        fg = u32.GetForegroundWindow()
+        if fg == hwnd:
+            return True
+        me = k32.GetCurrentThreadId()
+        other = u32.GetWindowThreadProcessId(fg, None) if fg else 0
+        if other and other != me:
+            u32.AttachThreadInput(me, other, True)
+        u32.keybd_event(0x12, 0, 0, 0); u32.keybd_event(0x12, 0, 2, 0)
+        u32.BringWindowToTop(hwnd); u32.SetForegroundWindow(hwnd)
+        if other and other != me:
+            u32.AttachThreadInput(me, other, False)
+        time.sleep(0.2)
+    return u32.GetForegroundWindow() == hwnd
+
+
+def wait_until(pred, secs=8.0):
+    end = time.time() + secs
+    while time.time() < end:
+        v = pred()
+        if v:
+            return v
+        time.sleep(0.1)
+    return pred()
+
 # ---------------------------------------------------------------- dummy "game" window (own thread + message loop)
 WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
 u32.DefWindowProcW.restype = ctypes.c_ssize_t
@@ -123,6 +152,8 @@
         check('no caption / frame styles, popup', not (st & (so.WS_CAPTION | so.WS_THICKFRAME)) and st & so.WS_POPUP, hex(st))
         check('tool window (no taskbar / alt-tab entry)', ex & so.WS_EX_TOOLWINDOW and not ex & so.WS_EX_APPWINDOW, hex(ex))
         check('owner = game window', u32.GetWindow(h, 4) == G)
+        force_foreground(G)
+        wait_until(lambda: ov.inset[1] > 0)      # follow thread measures the renderer child once the game is in front
         c = so.client_rect_screen(G); want = so.layout(c, u32.GetDpiForWindow(G) or 96)
         got = ov.page_rect()
         print('content margins cut by the window region (l,t,r,b):', ov.inset, 'dpi', u32.GetDpiForWindow(G))
@@ -146,10 +177,11 @@
         check('refuses a non-loopback start URL', bad)
         # follow a move/resize of the game window (our dummy)
         u32.SetWindowPos(G, None, 200, 120, 1300, 860, so.SWP_NOZORDER | so.SWP_NOACTIVATE)
-        time.sleep(0.4)
-        c = so.client_rect_screen(G); want = so.layout(c, u32.GetDpiForWindow(G) or 96)
-        got = ov.page_rect()
-        check('follows the game window move/resize', got == (want[0], want[1], want[0] + want[2], want[1] + want[3]), (got, want))
+        check('dummy is foreground (Follow only positions while the game is in front)', force_foreground(G))
+        def _want():
+            c = so.client_rect_screen(G); want = so.layout(c, u32.GetDpiForWindow(G) or 96)
+            return (want[0], want[1], want[0] + want[2], want[1] + want[3])
+        check('follows the game window move/resize', bool(wait_until(lambda: ov.page_rect() == _want())), (ov.page_rect(), _want()))
         u32.ShowWindow(G, 6)                     # SW_MINIMIZE on OUR dummy
         time.sleep(0.4)
         check('hidden while the game is minimised', not u32.IsWindowVisible(h))
```
