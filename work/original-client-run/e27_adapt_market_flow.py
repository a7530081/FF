"""E27 adapt-market (改編): front side of the NPC-simulated market board. New file (work/e27/lanes/adapt-market); HOOKS.md wires it in.

The original market board window (CustomTalk 720935 CmnDefMarketBoardGridania_00039 scene 0 -> ItemSearchWidget, MEASURED from the
decoded script data/story/scenes/custom/cmndefmarketboardgridania_00039.json) talks to the server with packets whose TC layouts are not
measured (STATUS.md lists every opcode). Until they are, the only reachable surface is a chat command, the same pattern as the store
lane's `store ...` chat path. Pure functions only: no sockets, no files, no clock.

  market <item id>                               board (simulated listings + own) and history; the rules log prints the first rows
  market buy <item id> <listing id>              buy one whole listing (ids come from the board answer)
  market list <bag 0-3> <slot> <qty> <unit gil> [retainer]   needs a retainer (none exist yet: refused with LogMessage 491)
  market withdraw <listing id> | market reprice <listing id> <unit gil> | market collect | market status

Answers (`market-result`, contract in src/Reimagined.OriginalFront/E27AdaptMarketHost.cs) become 835 slot updates for every changed
slot (bag and gil, inventory_flow.reply_to_server_change) and one SystemLogMessage with the TC LogMessage row the rules chose.
Switch: OF_E27_MARKET=1 (default off; read by the bridge hook through `enabled`). ENGINEERING CHECK ONLY: never accepted by a client.
"""
import os
import sys
from collections import namedtuple

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import inventory_flow as invf      # noqa: E402
import inventory_packets as ip     # noqa: E402

Step = namedtuple('Step', 'name opcode payload src', defaults=(None,))
SWITCHES = ('OF_E27_MARKET', 'OF_E27_MARKET_VIRTUAL_RETAINER')

# Market-board opcodes known to docs (data/original-client/opcodes-tc-7.3.json); layouts OPEN, nothing below sends them.
SERVER_OPCODES = {146: 'MarketBoardPurchase', 362: 'MarketBoardItemListing', 381: 'ItemMarketBoardInfo',
                  493: 'MarketBoardItemListingHistory', 923: 'MarketBoardItemListingCount', 993: 'MarketBoardSearchResult',
                  693: 'RetainerInformation'}
CLIENT_OPCODES = {544: 'MarketBoardPurchaseHandler (8 B at two send sites; label conflict)'}


def enabled(name, env=None):
    if name not in SWITCHES:
        raise KeyError(name)
    return (os.environ if env is None else env).get(name, '0') == '1'


def _numbers(parts, listing=None):
    """Host fields are Int32 except listing IDs, which travel as UInt64 strings."""
    values = []
    for i, text in enumerate(parts):
        if not text.isascii() or not text.isdecimal():
            return None
        digits = text.lstrip('0') or '0'
        limit = '18446744073709551615' if i == listing else '2147483647'
        if (len(digits), digits) > (len(limit), limit):
            return None
        values.append(digits if i == listing else int(digits))
    return values


def parse_chat(text, ctx=0):
    """Chat line -> market-op link message, or None when the text is not a valid `market ...` command."""
    t = (text or '').strip().lstrip('!/')
    words = t.split()
    if not words or words[0].lower() != 'market':
        return None
    rest = words[1:]
    head = rest[0].lower() if rest else 'status'
    args = rest[1:]
    if head == 'status' and not args:
        return dict(type='market-op', ctx=ctx, op='status')
    if head == 'collect' and not args:
        return dict(type='market-op', ctx=ctx, op='collect')
    if not args and head.isdecimal():
        head, args = 'board', [head]
    if head == 'board' and len(args) == 1 and (v := _numbers(args)):
        return dict(type='market-op', ctx=ctx, op='board', item=v[0])
    if head == 'buy' and len(args) == 2 and (v := _numbers(args, listing=1)):
        return dict(type='market-op', ctx=ctx, op='buy', item=v[0], listing=v[1])
    if head == 'list' and len(args) in (4, 5) and (v := _numbers(args)):
        if v[0] > 3 or not v[2] or not v[3]:
            return None
        return dict(type='market-op', ctx=ctx, op='list', c=v[0], s=v[1], qty=v[2], unit=v[3], retainer=v[4] if len(v) == 5 else 0)
    if head == 'withdraw' and len(args) == 1 and (v := _numbers(args, listing=0)):
        return dict(type='market-op', ctx=ctx, op='withdraw', listing=v[0])
    if head == 'reprice' and len(args) == 2 and (v := _numbers(args, listing=0)) and v[1]:
        return dict(type='market-op', ctx=ctx, op='reprice', listing=v[0], unit=v[1])
    return None


USAGE = ('market <item id> | market buy <item id> <listing id> | market list <bag> <slot> <qty> <unit> [retainer] | '
         'market withdraw <listing id> | market reprice <listing id> <unit> | market collect | market status')


def result_steps(m, log=None):
    """market-result -> Steps: 835 for every changed slot (server-side change), then SystemLogMessage(log row, logParams) when the rules
    named a row. Lines from the rules go to the front log only (there is no free-text server chat builder)."""
    out = []
    if m.get('accepted') is True and m.get('changed'):
        for name, op, payload in invf.reply_to_server_change(dict(accepted=True, changed=m['changed']), log=log):
            out.append(Step(name, op, payload))
    row = int(m.get('log') or 0)
    if row:
        op, payload = ip.system_log_message(row, [int(x) for x in (m.get('logParams') or [])])
        out.append(Step('SystemLogMessage', op, payload))
    if log is not None:
        for line in m.get('lines') or []:
            log(line)
    return out
