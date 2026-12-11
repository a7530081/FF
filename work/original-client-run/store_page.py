"""商城 page: the client's own InclusionShop window, opened by our server with injected sheet rows (改編; strings 新製, items TC).

Flow (labels: MS = TC exe disassembly, REF = Kawari / ClientStructs, INF = inferred, needs the live check named in HOOKS.md 8.6):
  open    EventStart(player, 0x3A000C, Talk)          REF Kawari HandlerType::InclusionShop = 0x3A, row id = handler id
          EventPlay(player, 0x3A000C, scene 1, [], HIDE_HOTBAR)                    REF Kawari SCENE_SHOW_MENU
          client: 0xb67ff0 resolves the target through the object table (0x99b4e0) and fails when it is missing (MS) -> the player's own
          actor id is used as target (INF, measurement P2).
  buy     client EventYield(handler, scene 1, params): params[2] = SpecialShop row, params[4] = entry index (REF Kawari on_yield)
          -> store-op buy {entry: item} (the rules do every check: currency, owned, bag, EquipRestriction, held)
          <- store-result -> the normal store steps (835 + 1946 receipt / refusal LogMessage) + EventPlay scene 2 (REF SCENE_BOUGHT_ITEM)
          bag full and OF_STORE_MAIL=1 -> the same buy again with mail=true (mailbox), so the press still completes.
  close   client EventReturn(handler, scene 1) -> EventFinish(handler)   (the player is event-locked until then)
Switches (default OFF): OF_STORE_PAGE (rows + cave + this flow), OF_STORE_PAGE_MENU (MainCommand entry hook, address UNK).
"""
import hashlib
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import store_flow as stf            # noqa: E402  (sets the sibling path in the lane drop)
import event_packets as ep          # noqa: E402

SWITCHES = ('OF_STORE_PAGE', 'OF_STORE_PAGE_MENU')
HANDLER_TYPE_INCLUSION_SHOP = 0x3A
SHOP_ROW = 3801100
SHOP_HANDLER = SHOP_ROW                         # (0x3A << 16) | 0x000C
SCENE_MENU, SCENE_BOUGHT = 1, 2
FLAGS_MENU = ep.SCENE_FLAGS['HIDE_HOTBAR']
FLAGS_BOUGHT = ep.SCENE_FLAGS['NO_DEFAULT_CAMERA'] | ep.SCENE_FLAGS['HIDE_HOTBAR']
YIELD_SHOP, YIELD_INDEX = 2, 4                  # REF Kawari results[2] / results[4]
LOG_UNAVAILABLE = 4523                          # same row the rules use for 暫停販售 / cannot equip (IC)
CT_STORE_OPEN = 0xF101                          # MainCommand entry cave (OF_STORE_PAGE_MENU; HOOKS.md 8.4)
CHAT_KEYWORDS = ('商城',)                       # a hotbar macro `/s 商城` reaches parse_open (INF: say text is sent to the server)
ROOT = Path(__file__).resolve().parents[2]
MAP_PATH = ROOT / 'data' / 'original-client' / 'store' / 'store-page-map.json'
PAGES_DIR = Path(__file__).resolve().parent / 'store-pages'
MARKER = Path(__file__).resolve().parent / 'logs' / 'store-page-injected.json'   # written by launch_mem after the block is in place


def enabled(name, env=None):
    if name not in SWITCHES:
        raise KeyError(name)
    return (os.environ if env is None else env).get(name, '0') == '1'


def _sha(b):
    return hashlib.sha256(b).hexdigest()


def map_digest(pm):
    return _sha(json.dumps([pm['pages'], pm['entries']], ensure_ascii=False, sort_keys=True).encode('utf-8'))


def load_map(path=MAP_PATH):
    """The page map is the server's only source for (SpecialShop row, index) -> item. A map whose digest does not match is refused."""
    pm = json.loads(Path(path).read_text(encoding='utf-8'))
    if pm.get('schema') != 'store-page-v1' or map_digest(pm) != pm.get('mapSha256'):
        raise ValueError('store page map digest mismatch: %s' % path)
    return pm


def launcher_pages(map_path=MAP_PATH, pages_dir=PAGES_DIR):
    """[(fingerprint 0x28, page bytes)] for store_page_cave.block_bytes. Empty (= no substitution) when any page is missing or its hash
    differs from the map, so the client and the server always agree on the rows (or the page is not offered at all)."""
    try:
        pm = load_map(map_path)
    except (OSError, ValueError):
        return []
    out = []
    for p in pm['pages']:
        f = Path(pages_dir) / p['source']
        if not f.is_file():
            return []
        b = f.read_bytes()
        if _sha(b) != p['outSha256']:
            return []
        out.append((bytes.fromhex(p['fingerprintHex']), b))
    return out


def write_marker(digest, pid=0, path=MARKER):
    """launch_mem: record which map the running client got (the bridge refuses to open the page against any other)."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(dict(mapSha256=digest, pid=pid)), encoding='utf-8')


def pages_ready(map_path=MAP_PATH, pages_dir=PAGES_DIR, marker=MARKER):
    """True only when the pages verify AND the launcher injected this very map (OF_STORE_PAGE read separately by launcher and bridge:
    without the marker the client still has TC's empty row 3801100 and the window would open blank)."""
    if not launcher_pages(map_path, pages_dir):
        return False
    try:
        mk = json.loads(Path(marker).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return False
    return mk.get('mapSha256') == load_map(map_path)['mapSha256']


def parse_open(text):
    """True when a chat line asks for the page: `store open` (existing) or the bare keyword 「商城」 (hotbar macro)."""
    t = (text or '').strip()
    return t in CHAT_KEYWORDS or t.lower() == 'store open'


def is_open_trigger(trig):
    return trig is not None and trig.get('cmd') == CT_STORE_OPEN


class StorePageFlow:
    """One open 商城 window. start() -> steps; on_yield -> (store-op | None, steps); on_result -> (retry store-op | None, steps);
    on_return -> steps (EventFinish when the window closes)."""

    def __init__(self, target, page_map, mail_fallback=False):
        self.target = target
        self.map = page_map
        self.by_slot = {(e['specialShop'], e['index']): e for e in page_map['entries']}
        self.mail_fallback = mail_fallback
        self.pending = None
        self.open = False
        self.notes = []

    def start(self):
        self.open = True
        op, pl = ep.event_start(self.target, SHOP_HANDLER, ep.EVENT_TYPE['Talk'])
        out = [stf.Step('EventStart', op, pl)]
        op, pl = ep.event_play(self.target, SHOP_HANDLER, SCENE_MENU, [], flags=FLAGS_MENU)
        out.append(stf.Step('EventPlay', op, pl))
        return out

    def _resume(self):
        op, pl = ep.event_play(self.target, SHOP_HANDLER, SCENE_BOUGHT, [], flags=FLAGS_BOUGHT)
        return [stf.Step('EventPlay', op, pl)]

    def on_yield(self, scene, yield_id, params, ctx=0):
        params = list(params or [])
        self.notes.append('yield scene %d id %d params %s' % (scene, yield_id, params))   # full vector logged for measurement P3
        if not self.open or len(params) <= YIELD_INDEX:
            return None, self._refuse()
        e = self.by_slot.get((params[YIELD_SHOP] & 0xFFFFFFFF, params[YIELD_INDEX] & 0xFFFF))
        if e is None:
            return None, self._refuse()
        self.pending = dict(ctx=ctx, entry=e['item'], mailed=False)
        return dict(type='store-op', ctx=ctx, op='buy', entry=e['item'], piece=0, via='page', mail=False), []

    def _refuse(self):
        return [stf.log_step(LOG_UNAVAILABLE)] + self._resume()

    def on_result(self, m, next_ctx=None):
        """store-result for our pending ctx. Returns (retry message | None, steps). The mail retry gets a FRESH ctx (next_ctx()): the
        rules key receipts by operation, so reusing the ctx could return the cached bag-full refusal."""
        if self.pending is None or m.get('ctx') != self.pending['ctx']:
            return None, []
        if (not m.get('accepted') and m.get('reason') == 'bag-full' and self.mail_fallback and not self.pending['mailed']):
            self.pending['mailed'] = True
            self.pending['ctx'] = next_ctx() if next_ctx is not None else (m['ctx'] + 1)
            return dict(type='store-op', ctx=self.pending['ctx'], op='buy', entry=self.pending['entry'], piece=0, via='page', mail=True), []
        self.pending = None
        return None, stf.store_result_steps(m) + self._resume()

    def on_return(self, scene, params):
        """Scene 1 returning = the window closed -> EventFinish. A return of scene 2 (the bought scene) keeps the window (INF; the
        returned scene is logged for P3/P7)."""
        self.notes.append('return scene %d params %s' % (scene, list(params or [])))
        if scene == SCENE_BOUGHT:
            return []
        self.open = False
        self.pending = None
        op, pl = ep.event_finish(SHOP_HANDLER, ep.EVENT_TYPE['Talk'], 1, 0)
        return [stf.Step('EventFinish', op, pl)]
