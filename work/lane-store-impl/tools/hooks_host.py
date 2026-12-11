"""DELTA 2026-12-08e (商城 overlay, our own embedded host, HOOKS.md 11). No edit to any existing front/launcher file: section 10 is merged
and store_web.ensure_started -> store_overlay.install already picks the host. New and replaced files only, plus one local build."""

BRIDGE_HOST_PY = []      # nothing: chat `store web` already calls stw.open_store (section 10, merged)
LAUNCH_HOST_PY = []      # nothing: the WebURL rows already start overlay-ping.exe (section 10, merged)

COPY = [
    ("drop/tools/store/store-host/Program.cs", "tools/store/store-host/Program.cs"),
    ("drop/tools/store/build_store_host.py", "tools/store/build_store_host.py"),
    ("drop/work/original-client-run/store_host.py", "work/original-client-run/store_host.py"),
    ("drop/work/original-client-run/test_store_host.py", "work/original-client-run/test_store_host.py"),
    ("drop/work/original-client-run/store_overlay.py", "work/original-client-run/store_overlay.py"),     # install(): host -> Edge -> tab
    ("drop/work/original-client-run/store_web.py", "work/original-client-run/store_web.py"),             # aborted-write guard
    ("drop/work/original-client-run/store-web-src/", "work/original-client-run/store-web-src/"),         # host close path, scrollbar
]

# Local build (not in Git; work/ is ignored): the third-party DLLs are copied next to the exe after a SHA-256 check against SOURCE.md
BUILD = ("python -I -B tools/store/build_store_host.py work/original-client-run/store-host "
         "--wv2 work/lane-store-impl/third-party/webview2")
