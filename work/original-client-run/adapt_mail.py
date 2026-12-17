"""莫古利信箱 (Moogle mail) adapted for the single-player route (lane adapt-mail, 改編). Front half: client packets and chat lines -> rules
`mail-op` messages; rules `mail-result` -> client packets (inventory 835 for changed slots + SystemLogMessage rows). New file; every use is behind
switches read at call time (default off):

  OF_ADAPT_MAIL=1           the whole feature (rules side reads the same name in Program.cs)
  OF_ADAPT_MAIL_352=1       client 352 (Addon 1810 配發 button, MEASURED-static) is answered by the mail lane instead of the store claim:
                            pending letters flow into the mailbox and every attachment that fits is taken (interim 改編 while the letter-list
                            packets are OPEN, so the player can never see a letter in the client window)
  OF_ADAPT_MAIL_STATUS_REF=1  build the REF MailboxStatus body (Sapphire 5.x 16 B layout). Sent only if S_MAILBOX_STATUS is set (OPEN: None)

Chat (改編, like `store ...`): `mail` (= request + take all), `mail list`, `mail read <id>`, `mail take <id|all>`, `mail delete <id|read>`,
`mail request`. Nothing here was run against the client: engineering only.
"""
import os
import struct
import sys
from collections import namedtuple

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import inventory_flow as invf    # noqa: E402
import inventory_packets as ip   # noqa: E402

SWITCHES = ('OF_ADAPT_MAIL', 'OF_ADAPT_MAIL_352', 'OF_ADAPT_MAIL_STATUS_REF')

# client -> server (TC 7.3)
C_MAIL_LIST_REQUEST = 351    # INF (work/lane-store-re/findings.md Q6.2: sent by InfoProxy vtable slots 3/11; list entries 0xe8 B)
C_REWARD_DELIVERY = 352      # MS-static (findings.md Q6.1: Addon 1811 Yes -> 8 B zero payload, 10 s client cooldown)
# server -> client (TC 7.3): every one OPEN. REF names/sizes: Kawari MailboxStatus 16, MailboxPreview 1168 (= 8 + 5 x 232), Letter 616,
# LetterUpdate 144 (global opcodes 995/933/907/966 do NOT apply to TC).
S_MAILBOX_STATUS = None
S_MAILBOX_PREVIEW = None
S_LETTER = None
S_LETTER_UPDATE = None

# LogMessage rows (TC sheet LogMessage_*_tc.exd Column5, MEASURED text; params INFERRED from the SeString macros like 750/751)
LOG_DELETED = 26             # 郵件已刪除。
LOG_TOOK_ITEM = 27           # 從郵件中獲得了<item><×qty>。 params [item, qty]
LOG_TOOK_GIL = 28            # 從郵件中獲得了<n>Gil。 params [gil]
LOG_CANNOT_OPERATE = 370     # 無法進行郵件操作。
LOG_FULL = 3902              # 郵箱已滿，未能收到新郵件。
LOG_NEARLY_FULL = 3903       # 郵箱剩餘空間較少，請及時刪除不必要的郵件。

Step = namedtuple('Step', 'name opcode payload src')
Step.__new__.__defaults__ = (None,)


def enabled(name, env=None):
    """Exactly '1' turns a switch on, as on the rules side (Program.cs HOOK H3 compares == "1") and in store_flow.enabled: a front that
    accepted 'on' while the rules stayed off would consume client 352 and leave the store claim unanswered (REVIEW fix M1)."""
    env = os.environ if env is None else env
    return env.get(name, '0') == '1'


def log_step(row, params=()):
    op, payload = ip.system_log_message(row, params)
    return Step('SystemLogMessage', op, payload)


# ---------------------------------------------------------------- client -> rules
def owns_delivery(env=None):
    """Keep store claims with the store until the mail host absorbs its pending list."""
    return (enabled('OF_ADAPT_MAIL', env) and enabled('OF_ADAPT_MAIL_352', env)
            and (not enabled('OF_STORE_MAIL', env) or enabled('OF_ADAPT_MAIL_STORE', env)))


def on_client(op, payload, ctx=0, env=None):
    """A client packet the mail lane consumes -> rules message, or None (not ours / switched off). 351 is only logged by the caller (no
    reply can be written: list layout OPEN), so it maps to a sync."""
    if not enabled('OF_ADAPT_MAIL', env):
        return None
    if op == C_REWARD_DELIVERY and owns_delivery(env):
        # Only the measured eight-byte confirmation may trigger a bulk claim.
        if payload != bytes(8):
            return None
        return dict(type='mail-op', ctx=ctx, op='request', take=True)
    if op == C_MAIL_LIST_REQUEST:
        return dict(type='mail-op', ctx=ctx, op='sync')
    return None


def parse_chat(text, ctx=0):
    """`mail ...` chat line -> rules message, ('usage', None) for a bad mail line, or None (not a mail line)."""
    words = text.strip().lstrip('!/').split()
    if not words or words[0].lower() != 'mail':
        return None
    rest = [w.lower() for w in words[1:]]
    if not rest:
        return dict(type='mail-op', ctx=ctx, op='request', take=True)
    if len(rest) > 2:
        return ('usage', None)
    cmd = rest[0]
    arg = rest[1] if len(rest) > 1 else ''
    if cmd == 'list' and not arg:
        return dict(type='mail-op', ctx=ctx, op='sync')
    if cmd == 'request' and not arg:
        return dict(type='mail-op', ctx=ctx, op='request', take=False)
    if cmd == 'take' and arg == 'all':
        return dict(type='mail-op', ctx=ctx, op='take', id=0)
    if cmd == 'delete' and arg == 'read':
        return dict(type='mail-op', ctx=ctx, op='delete', id=0)
    # MailHost reads a signed Int64 before handling the operation. Zero is
    # reserved for bulk actions, never a fallback for an invalid letter ID.
    if cmd in ('read', 'take', 'delete') and arg.isascii() and arg.isdecimal() and len(arg) <= 19:
        letter = int(arg)
        if 0 < letter <= (1 << 63) - 1:
            return dict(type='mail-op', ctx=ctx, op='view' if cmd == 'read' else cmd, id=letter)
    return ('usage', None)


USAGE = 'mail | mail list | mail read <id> | mail take <id|all> | mail delete <id|read> | mail request'


# ---------------------------------------------------------------- rules -> client
def result_steps(m, log=None):
    """mail-result -> 835 for every changed slot (server-side change, no client ctx) + one SystemLogMessage per rules log row, in order."""
    out = []
    if m.get('accepted') and m.get('changed'):
        for name, op, payload in invf.reply_to_server_change(dict(accepted=True, changed=m.get('changed') or []), log=log):
            out.append(Step(name, op, payload))
    for lg in m.get('logs') or []:
        out.append(log_step(int(lg['row']), [int(x) for x in lg.get('params') or []]))
    return out


def describe(m):
    """Front log lines for a mail-result (the client window cannot list letters yet)."""
    st = m.get('status') or {}
    lines = ['MAIL %s %s%s unread %s reward %s/%s system %s/%s pending %s' % (
        m.get('op'), 'accepted' if m.get('accepted') else 'refused',
        '' if m.get('accepted') else ' (%s)' % m.get('reason'), st.get('unread'), st.get('reward'), st.get('rewardMax'),
        st.get('system'), st.get('systemMax'), st.get('pending'))]
    for l in m.get('letters') or []:
        items = ','.join('%d%sx%d%s' % (a['item'], 'HQ' if a.get('hq') else '', a['qty'], '(taken)' if a.get('taken') else '') for a in l.get('items') or [])
        head = (l.get('senderRef') or {}).get('text') or l.get('sender') or ''
        subj = (l.get('subject') or {}).get('text') or ''
        lines.append('MAIL  #%d [%s/%s] %s%s %s gil %d%s%s' % (
            l['id'], l.get('category'), l.get('source'), '' if l.get('read') else '* ', head, subj, int(l.get('gil') or 0),
            '(taken)' if l.get('gilTaken') else '', (' items ' + items) if items else ''))
    return lines


def on_result(front, m):
    """Bridge hook body (HOOKS.md B4): apply the changed slots to the front's inventory mirror, send the steps, log the letters.
    `front` needs .L(str) and .c.ipc(name, payload, opcode=, src=); .inv_mirror is optional."""
    mirror = getattr(front, 'inv_mirror', None)
    if m.get('accepted') and mirror is not None and m.get('changed'):
        mirror.apply(m.get('changed', []), None)
    # Even a refused take (e.g. bag full) can move a purchase from the store queue to an unclaimed letter.
    delivery = m.get('storeDelivery')
    if isinstance(delivery, dict):
        state = dict(getattr(front, 'store_state', None) or {})
        state.update(mailbox=list(delivery.get('mailbox') or ()), inDelivery=list(delivery.get('inDelivery') or ()))
        front.store_state = state
    steps = result_steps(m, log=front.L)
    for s in steps:
        front.c.ipc(s.name, s.payload, opcode=s.opcode, src=s.src)
    for line in describe(m):
        front.L(line)
    if steps:
        front.L('MAIL sent %s' % [(s.name, s.opcode, len(s.payload)) for s in steps])
    return steps


def on_chat(front, raw):
    """Bridge hook body (HOOKS.md B3): True when the chat line was a mail line (consumed)."""
    if not enabled('OF_ADAPT_MAIL') or getattr(front, 'link', None) is None:
        return False
    mm = parse_chat(raw)
    if mm is None:
        return False
    if isinstance(mm, dict):
        front.link.send(**mm)
    else:
        front.L('MAIL chat usage: ' + USAGE)
    return True


def on_client_packet(front, op, payload):
    """Bridge hook body (HOOKS.md B2): True when the client packet was consumed by the mail lane. 351 (identification INFERRED, no reply
    possible) is only observed: a sync goes to the rules and the packet continues to the other handlers (returns False)."""
    if getattr(front, 'link', None) is None:
        return False
    # A malformed confirmation must not fall through to the store handler,
    # which also treats 352 as a claim. Preserve routing when mail is disabled.
    if op == C_REWARD_DELIVERY and payload != bytes(8) and owns_delivery():
        front.L('MAIL refused malformed delivery confirmation')
        return True
    mm = on_client(op, payload)
    if mm is None:
        return False
    front.L('MAIL client %d -> %s' % (op, mm['op']))
    front.link.send(**mm)
    return mm['op'] != 'sync'


# ---------------------------------------------------------------- REF builders (not sent while the TC opcodes are OPEN)
def mailbox_status_ref(status, sendback=0):
    """REF Sapphire 5.x FFXIVIpcMailLetterNotification (16 B; Kawari MailboxStatus is also 16 B): +0 u32 sendbackCount, +4 u16 friendLetters,
    +6 u16 unreadCount, +8 u16 rewardLetters, +0xa u8 isGmLetter, +0xb u8 isSupportDesk, +0xc 4 B unknown. TC 7.3 layout NOT verified."""
    b = bytearray(16)
    struct.pack_into('<IHHHBB', b, 0, sendback, 0, int(status.get('unread') or 0), int(status.get('reward') or 0),
                     1 if int(status.get('system') or 0) else 0, 0)
    return bytes(b)


def status_step(status, env=None):
    """The MailboxStatus step, or None while S_MAILBOX_STATUS is OPEN or the switch is off."""
    if S_MAILBOX_STATUS is None or not enabled('OF_ADAPT_MAIL_STATUS_REF', env):
        return None
    return Step('MailboxStatus', S_MAILBOX_STATUS, mailbox_status_ref(status))
