"""水晶商城 (adapted store, 改編) flow for the TC 7.3 client: try-on window purchase, chat purchase, mailbox claim, unlock packets after item
use, minion summon, facewear, PlayerSetup unlock bits, aesthetician (REF only). New file (work/lane-store-impl); HOOKS.md wires it in.

Pure functions only (no sockets, no files). Packets come from the existing builders (travel_packets, inventory_packets, inventory_flow,
event_packets); nothing is duplicated. Every flow returns `Step` tuples (name, opcode, payload, src) like travel_flow: src None = the player.
Rules-host messages are plain dicts for the Link (contract in StoreHost.cs).
ENGINEERING CHECK ONLY: nothing here was accepted by a running client (HOOKS.md section 5 lists the live measurements).

Tiers: MS = TC exe static (work/lane-store-impl/re, work/lane-store-re); SHEET = TC sheet value; REF = Kawari (never official);
INF = inferred; IC = implementation_choice (no source). Switches (all default OFF, read by bridge_front through `enabled`):
  OF_STORE=1                 store-sync at login, PlayerSetup unlock bits, item use of unlock items, chat `store ...`, minion / facewear triggers
  OF_STORE_FITTING_PATCH=1   launch_mem writes the option-B patch (try-on window 購買 -> ClientTrigger 0xF100); bridge accepts 0xF100
  OF_STORE_CONFIRM=1         two presses within CONFIRM_SECONDS buy (first press quotes the price); off = one press buys
  OF_STORE_MAIL=1            deliveries go to the store mailbox (claim with client 352 or chat `store mail`); off = straight to the bag
  OF_STORE_CURRENCY=1        戰利水晶 awards from kills and duty clears (rules side, Program.cs / DutyHost.cs)
  OF_STORE_SALON=1           aesthetician flow (REF-only, no placement yet)
"""
import os
import struct
import sys
import time
from collections import namedtuple

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import event_packets as ep      # noqa: E402
import inventory_flow as invf    # noqa: E402
import inventory_packets as ip   # noqa: E402
import travel_packets as tp      # noqa: E402

Step = namedtuple('Step', 'name opcode payload src', defaults=(None,))

SWITCHES = ('OF_STORE', 'OF_STORE_FITTING_PATCH', 'OF_STORE_CONFIRM', 'OF_STORE_MAIL', 'OF_STORE_CURRENCY', 'OF_STORE_SALON')


def enabled(name, env=None):
    """Every store switch is default OFF (owner turns them on)."""
    if name not in SWITCHES:
        raise KeyError(name)
    return (os.environ if env is None else env).get(name, '0') == '1'


# ---------------------------------------------------------------- constants
CURRENCY = 36656                    # 戰利水晶 (SHEET Item 36656, ItemUICategory 100, stack 20000)
SET_ID_BASE = 1000000               # FittingShopItemSet ids (MS 0xdd58dc)

# client -> server ClientTrigger 119 (+0 u16 cmd, +4 p1, +8 p2, +0xc p3, +0x10 p4, +0x18 u64 target)
CT_STORE_BUY = 0xF100               # option-B cave (work/lane-store-re/patch.json, MS by disassembly of the cave): p1 entry, p2 sub (0xff set), p3 category, p4 piece
CT_SUMMON_MINION = 102              # MS sender 0x89adb8 {Companion row}; name REF Kawari SummonMinion
CT_DESPAWN_MINION = 103             # MS (lea ecx,[rdx+0x67]); REF Kawari DespawnMinion
CT_EQUIP_GLASSES = 455              # MS sender 0x86ea23 {slot, Glasses row}; REF Kawari EquipGlasses
C_MAIL_REQUEST = 351                # INF RequestMailbox (REF Kawari letter list request); reply layout UNKNOWN in TC
C_MAIL_CLAIM = 352                  # MS sent after Addon 1811 Yes (8 B zero); REF Kawari RewardDeliveryRequest

# server -> client
AC_MINION = 270                     # ActorControl {row; 0 = despawn} from the owner; MS case 0xa745be (+0x6c8 of the source character); REF Kawari
AC_GLASSES = 944                    # ActorControl {slot, Glasses row} from the wearer; MS case 0xa7ff25 (+0x6e8); REF Kawari SetGlasses
ACS_UNLOCK = {                      # MS dispatcher 0xa73d80, jump table 0xa811a4 (re/acs_cases.py)
    'minion': 271,                  # {Companion row, 1}: UIState+0x19ecb bit; client prints LogMessage 609 when new
    'mount': 903,                   # {Mount.Order, 1, Mount row}: PlayerState+0x2ed; LogMessage 610
    'orchestrion': 919,             # {Orchestrion row, 1, Item id}: PlayerState+0x5f0; LogMessage 3430
    'facewear': 945,                # {GlassesStyle, 1}: PlayerState+0x31e (style <= 0x27); LogMessage 10549
    'unlock-link': 41,              # {UnlockLink, 1}: UIState+0x19e2c; NO log line in the case -> the server sends ItemAction Data1
}
S_DISPLAY_IDS = 281                 # try-on window display-id list (MS handler; 10 B; values INF, measure M3)
DISPLAY_IDS_DEFAULT = (4, 5, 6, 7, 8, 9)

# PlayerSetup (483, 2848 B) unlock fields, copy routine 0x9ddf90 (MS, re/setup_copy.py); LSB-first bits
PS_GLASSES_BITS, PS_GLASSES_LEN = 0x2fd, 5          # -> PlayerState+0x31e, bit = GlassesStyle
PS_LINK_BITS, PS_LINK_LEN = 0x363, 92               # -> UIState+0x19e2c, bit = UnlockLink (MEASURED live E15)
PS_ORCH_BITS, PS_ORCH_LEN = 0x9dd, 100              # -> PlayerState+0x5f0, bit = Orchestrion row
# minions 0x60b / 71 B and mounts 0x2cc / 41 B are tp.PS_MINION_BITS / tp.PS_MOUNT_BITS

# LogMessage rows (SHEET text; their store use is IC)
LOG_RECEIPT = 1946                  # 「用×交換了×」 params [currency, price, item, 1] (param order INF from the SeString; measure M6)
LOG_NOT_ENOUGH = 5282               # 無法進行交換，所持道具不足。
LOG_BAG_FULL = 1780                 # 無法進行交換，背包已滿。
LOG_OWNED = 1268                    # 已持有，無法再次獲得。
LOG_LEARNED = 1269                  # 已習得，無法再次獲得。
LOG_QUOTE = 1440                    # 正在確認「」的持有數量。 params [currency] (IC: shown on the first press in confirm mode)

# inn bed (REF Kawari CmnDefInnBed_00020.lua; handler MS/SHEET CustomTalk row 20 -> 0xB0014)
INN_BED_HANDLER = ep.handler_id('CustomTalk', 0x14)
BED_SCENE_MENU, BED_SCENE_SLEEP, BED_SCENE_FITTING, BED_SCENE_AWAKE = 0, 1, 3, 100
BED_RESULT_CANCEL, BED_RESULT_NOTHING, BED_RESULT_FITTING, BED_RESULT_LOGOUT, BED_RESULT_EXIT = 0, 1, 2, 3, 4
FLAGS_SLEEP = ep.SCENE_FLAGS['HIDE_UI'] | ep.SCENE_FLAGS['CONDITION_CUTSCENE']   # REF also has FADE_OUT (value unknown locally)
CONFIRM_SECONDS = 10.0              # IC


def acs(cat, *args):
    return Step('ActorControlSelf', tp.S_ACTOR_CONTROL_SELF, tp.p_acs(cat, *args))


def ac(cat, *args, src=None):
    return Step('ActorControl', tp.S_ACTOR_CONTROL, tp.p_actor_control(cat, *args), src)


def log_step(row, params=()):
    op, payload = ip.system_log_message(row, params)
    return Step('SystemLogMessage', op, payload)


# ---------------------------------------------------------------- client trigger decoding
def decode_trigger(payload):
    """ClientTrigger 119 payload -> dict(cmd, p1..p4, target) (layout MS 0xa6edbd)."""
    if len(payload) < 0x20:
        return None
    cmd, = struct.unpack_from('<H', payload, 0)
    p1, p2, p3, p4 = struct.unpack_from('<IIII', payload, 4)
    tgt, = struct.unpack_from('<Q', payload, 0x18)
    return dict(cmd=cmd, p1=p1, p2=p2, p3=p3, p4=p4, target=tgt)


def store_entry_of(trig):
    """0xF100 fields -> (entry, piece): p4 when p2 names one piece of a set (p2 != 0xff), else the entry itself."""
    p1, p2, p4 = trig['p1'], trig['p2'], trig['p4']
    if p1 == 0:
        return 0, 0
    if p1 >= SET_ID_BASE and p2 != 0xFF and p4:
        return p1, p4
    return p1, 0


# ---------------------------------------------------------------- try-on window session
class FittingSession:
    """The open 「幻想試穿」 window. 0xF100 is accepted only while it is open (cmd collision guard, patch-proposal 5); confirm mode keeps the
    first press for CONFIRM_SECONDS. on_buy_press returns (link_message | None, steps)."""

    def __init__(self, confirm=False, mail=False, clock=time.time):
        self.open = False; self.handler = 0; self.confirm = confirm; self.mail = mail; self.clock = clock
        self.pending = None          # (entry, piece, until)

    def opened(self, handler=INN_BED_HANDLER):
        self.open = True; self.handler = handler; self.pending = None

    def closed(self):
        self.open = False; self.pending = None

    def on_buy_press(self, trig, ctx):
        if not self.open:
            return None, []                                   # not ours: ignore (another feature may use the cmd)
        entry, piece = store_entry_of(trig)
        if entry == 0:
            return None, []                                   # nothing selected (row for 「請選擇」 is a gap: silent)
        msg = dict(type='store-op', ctx=ctx, op='buy', entry=entry, piece=piece, via='fitting', mail=self.mail, category=trig['p3'])
        if not self.confirm:
            return msg, []
        now = self.clock()
        if self.pending and self.pending[:2] == (entry, piece) and now <= self.pending[2]:
            self.pending = None
            return msg, []
        self.pending = (entry, piece, now + CONFIRM_SECONDS)
        return dict(msg, op='quote'), []


def display_ids_payload(ids=DISPLAY_IDS_DEFAULT):
    """281, 10 B: u8 display ids, zero padded (INF from the handler; measure M3)."""
    ids = list(ids)[:10]
    return bytes(ids + [0] * (10 - len(ids)))


def fitting_open_steps(target, handler=INN_BED_HANDLER, ids=DISPLAY_IDS_DEFAULT, start=True):
    """Server-initiated open (chat `store open`, INF, measure M2): EventStart(player, 0xB0014) + 281 + EventPlay scene 3 {0}. From the bed
    the EventStart already exists (start=False). The Lua's scene 3 calls OpenLuaUI(FITTING_SHOP) (REF)."""
    out = []
    if start:
        op, pl = ep.event_start(target, handler, ep.EVENT_TYPE['Talk'])
        out.append(Step('EventStart', op, pl))
    out.append(Step('FittingDisplayIds', S_DISPLAY_IDS, display_ids_payload(ids)))
    op, pl = ep.event_play(target, handler, BED_SCENE_FITTING, [0])
    out.append(Step('EventPlay', op, pl))
    return out


class InnBedFlow:
    """CustomTalk 0xB0014 (REF Kawari CmnDefInnBed_00020.lua): scene 0 menu -> result 2 (夢境試穿) -> scene 1 sleep {2} -> scene 3 (window)
    -> scene 100 awaken -> EventFinish. Results 0/1/4 finish at once; 3 (logout) is left to the existing logout path (not handled here)."""

    def __init__(self, target, session, opened_by_server=False):
        self.target = target; self.session = session; self.decision = None
        self.opened_by_server = opened_by_server      # chat `store open`: no sleep / awaken scenes, scene 3 return finishes at once

    def start(self):
        op, pl = ep.event_play(self.target, INN_BED_HANDLER, BED_SCENE_MENU, [])
        return [Step('EventPlay', op, pl)]

    def on_return(self, scene, params):
        h = INN_BED_HANDLER
        if scene == BED_SCENE_MENU:
            self.decision = params[0] if params else BED_RESULT_CANCEL
            if self.decision != BED_RESULT_FITTING:
                return self.finish()
            op, pl = ep.event_play(self.target, h, BED_SCENE_SLEEP, [self.decision], flags=FLAGS_SLEEP)
            return [Step('EventPlay', op, pl)]
        if scene == BED_SCENE_SLEEP:
            self.session.opened(h)
            return fitting_open_steps(self.target, h, start=False)
        if scene == BED_SCENE_FITTING:
            self.session.closed()
            if self.opened_by_server:
                return self.finish()
            op, pl = ep.event_play(self.target, h, BED_SCENE_AWAKE, [], flags=FLAGS_SLEEP)
            return [Step('EventPlay', op, pl)]
        return self.finish()

    def finish(self):
        self.session.closed()
        op, pl = ep.event_finish(INN_BED_HANDLER, ep.EVENT_TYPE['Talk'], 1)
        return [Step('EventFinish', op, pl)]


# ---------------------------------------------------------------- rules results -> packets
def store_result_steps(m, log=None):
    """store-result -> 835 for every changed slot (inventory_flow.reply_to_server_change: server-side change, no client ctx) + log lines:
    accepted buy -> one 1946 receipt per item (mailed: the receipt only); quote -> 1440 {currency} and the price as a chat line is the
    front's own log; refusal -> the rules' LogMessage row."""
    out = []
    if m.get('op') == 'quote':
        if m.get('accepted'):
            out.append(log_step(LOG_QUOTE, [CURRENCY]))
        return out
    if not m.get('accepted'):
        if int(m.get('log') or 0):
            # E21: 1268/1269 take the item ({item} macro); without it the chat showed 「已習得 ，無法再次獲得。」 (MEASURED e21-store-web frame 55)
            item = int(m.get('entry') or 0) if int(m['log']) in (1268, 1269) and int(m.get('entry') or 0) < 1000000 else 0
            out.append(log_step(int(m['log']), [item] if item else ()))
        return out
    for name, op, payload in invf.reply_to_server_change(dict(accepted=True, changed=m.get('changed') or []), log=log):
        out.append(Step(name, op, payload))
    if m.get('op') == 'buy':
        for b in m.get('bought') or []:
            out.append(log_step(LOG_RECEIPT, [CURRENCY, int(b['price']), int(b['item']), int(b.get('qty') or 1)]))
    elif m.get('op') == 'claim':
        for b in m.get('bought') or []:
            out.append(log_step(ip.LOG_OBTAINED_ITEM, [int(b['item'])]))
    return out


def unlock_steps(unlock):
    """After an accepted unlock item use (item-result.unlock): the ACS that sets the client bit. Only when the unlock is new (the rules refuse a
    second use, so `newly` is false only for a mount already known by an older path). UnlockLink items also get their ItemAction Data1 row
    (SHEET: 5211 emote 「學會了新的情感動作「」！」, 4659 hairstyle 「美容師增加了新的髮型！」, ...) because case 41 prints nothing (MS)."""
    if not unlock or not unlock.get('newly'):
        return []
    kind = unlock['kind']; args = [int(a) for a in unlock.get('args') or []]
    if kind == 'mount':
        order = int(unlock.get('order', -1))
        if not 0 <= order <= tp.MOUNT_ORDER_MAX:
            return []
        return [Step('ActorControlSelf', tp.S_ACTOR_CONTROL_SELF, tp.acs_mount_unlock(order, int(unlock['row']), 1))]
    out = [acs(ACS_UNLOCK[kind], *args)]
    if kind == 'unlock-link' and int(unlock.get('log') or 0):
        lp = unlock.get('logParams')
        params = [int(x) for x in lp] if lp else ([int(unlock['emoteRow'])] if int(unlock.get('emoteRow') or 0) else [])
        out.append(log_step(int(unlock['log']), params))
    return out


def item_refusal_steps(m):
    """A refused unlock use carries the rules' LogMessage row (1269 already learned); the bridge still sends its ACS 700 first."""
    return [log_step(int(m['log']))] if not m.get('accepted') and int(m.get('log') or 0) else []


# ---------------------------------------------------------------- minion and facewear (client triggers)
def minion_steps(cmd, row, owned_minions, player_actor=None):
    """CT 102 {row} -> AC 270 {row} from the player; CT 103 -> AC 270 {0}. A row the character has not unlocked is ignored (the client lists
    only unlocked minions; INF). Returns (steps, summoned_row | None | 0)."""
    if cmd == CT_DESPAWN_MINION:
        return [ac(AC_MINION, 0, src=player_actor)], 0
    if cmd == CT_SUMMON_MINION and row in set(owned_minions):
        return [ac(AC_MINION, row, src=player_actor)], row
    return [], None


def load_glasses_styles(path=None):
    """Glasses row -> GlassesStyle (SHEET Glasses col 1, every row) from data/original-client/store/unlock-items.json glassesRowStyle."""
    import json
    path = path or os.path.join(HERE, '..', '..', 'data', 'original-client', 'store', 'unlock-items.json')
    try:
        with open(path, encoding='utf-8') as f:
            return {int(k): int(v) for k, v in json.load(f).get('glassesRowStyle', {}).items()}
    except OSError:
        return {}


def glasses_steps(slot, glasses_row, owned_styles, style_of_row, player_actor=None):
    """CT 455 {slot, Glasses row} -> AC 944 {slot, row} from the player. Row 0 = take off. A row whose style is not unlocked is ignored.
    style_of_row: Glasses row -> GlassesStyle (SHEET Glasses col 1; unlock-items.json facewear entries carry it)."""
    if glasses_row == 0:
        return [ac(AC_GLASSES, slot, 0, src=player_actor)]
    style = style_of_row.get(glasses_row)
    if style is None or style not in set(owned_styles):
        return []
    return [ac(AC_GLASSES, slot, glasses_row, src=player_actor)]


# ---------------------------------------------------------------- PlayerSetup
def patch_player_setup(ps, state):
    """OR the store-state unlock lists into a PlayerSetup payload (never clears a bit set by another lane): minions 0x60b, glasses 0x2fd,
    unlock links 0x363, orchestrion 0x9dd, mounts 0x2cc (mountOrders; zone_c already does this from travel-state, repeating is harmless)."""
    if not state or state.get('error'):
        return ps
    b = bytearray(ps)
    fields = ((tp.PS_MINION_BITS, tp.PS_MINION_BITS_LEN, state.get('minions')),
              (PS_GLASSES_BITS, PS_GLASSES_LEN, state.get('glassesStyles')),
              (PS_LINK_BITS, PS_LINK_LEN, state.get('unlockLinks')),
              (PS_ORCH_BITS, PS_ORCH_LEN, state.get('orchestrion')),
              (tp.PS_MOUNT_BITS, tp.PS_MOUNT_BITS_LEN, state.get('mountOrders')))
    for base, length, bits in fields:
        for i in bits or []:
            i = int(i)
            if 0 <= i < length * 8:
                tp._bit_set(b, base, length, i)
    return bytes(b)


# ---------------------------------------------------------------- chat
def parse_chat(text, ctx=0, mail=False):
    """`store buy <item id | TC name> [mail]`, `store mail`, `store balance`, `store open` (改編 chat commands; the owner uses
    data/original-client/store/catalogue-by-category.md). Returns a link message, ('open', None) or None when the text is not a store command."""
    t = (text or '').strip()
    if not t.lower().startswith('store'):
        return None
    rest = t[5:].strip()
    low = rest.lower()
    if low.startswith('buy '):
        arg = rest[4:].strip(); m = mail
        if arg.lower().endswith(' mail'):
            arg = arg[:-5].strip(); m = True
        msg = dict(type='store-op', ctx=ctx, op='buy', via='chat', mail=m)
        if arg.isdigit():
            msg['entry'] = int(arg)
        else:
            msg['name'] = arg
        return msg
    if low == 'mail':
        return dict(type='store-op', ctx=ctx, op='claim')
    if low in ('', 'balance'):
        return dict(type='store-sync')
    if low == 'open':
        return ('open', None)
    return None


def mail_claim_message(ctx=0):
    """Client 352 (after Addon 1811 Yes) -> claim. The mailbox LIST reply (351) is a gap: the TC server opcodes for MailboxStatus /
    MailboxPreview / Letter were not found (REF Kawari layouts: 16 B / 1168 B = header + 5 x 232 / 616 B), so the client shows no letters;
    the claim still works and the chat `store mail` does the same."""
    return dict(type='store-op', ctx=ctx, op='claim')


# ---------------------------------------------------------------- aesthetician (REF only, default off)
BEAUTY_SALON_HANDLER = ep.handler_id('CustomTalk', 148)


class BeautySalonFlow:
    """REF Kawari CmnDefBeautySalon_00148.lua: scene 0 (greeting/menu) -> 1 (open the aesthetician UI) -> 2 yields id 27 with the 26 customize
    bytes -> rules store-op customize -> resume -> 3 -> finish. No aesthetician / inn bell placement exists on this route yet (no npcs entry),
    so hairstyle items unlock but cannot be applied: GAP. OF_STORE_SALON=1 only."""

    def __init__(self, target):
        self.target = target

    def start(self):
        op, pl = ep.event_play(self.target, BEAUTY_SALON_HANDLER, 0, [])
        return [Step('EventPlay', op, pl)]

    def on_return(self, scene, params):
        if scene == 0:
            op, pl = ep.event_play(self.target, BEAUTY_SALON_HANDLER, 1, [])
            return [Step('EventPlay', op, pl)], None
        if scene in (1, 3):
            op, pl = ep.event_finish(BEAUTY_SALON_HANDLER, ep.EVENT_TYPE['Talk'], 1)
            return [Step('EventFinish', op, pl)], None
        return [], None

    def on_yield(self, scene, yield_id, params, ctx=0):
        """Yield 27: params = customize bytes (26). Answer: resume, and the rules message to persist them."""
        if yield_id != 27 or len(params) < 26:
            return [], None
        op, pl = ep.event_resume(BEAUTY_SALON_HANDLER, scene, yield_id, [1])
        return [Step('EventResume', op, pl)], dict(type='store-op', ctx=ctx, op='customize', customize=[int(x) & 0xFF for x in params[:26]])
