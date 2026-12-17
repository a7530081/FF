"""Offline checks for e27_adapt_market_flow.py (E27 adapt-market, 改編). No sockets, no game; pure parsing and packet building."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e27_adapt_market_flow as mf   # noqa: E402
import inventory_packets as ip       # noqa: E402

FAILED = []


def check(name, cond):
    print(('PASS ' if cond else 'FAIL ') + name)
    if not cond:
        FAILED.append(name)


check('switches default off', not mf.enabled('OF_E27_MARKET', env={}) and not mf.enabled('OF_E27_MARKET_VIRTUAL_RETAINER', env={}))
for key in ('OF_E27_MARKET', 'OF_E27_MARKET_VIRTUAL_RETAINER'):
    check(key + ' accepts literal 1 only', all(mf.enabled(key, env={key: v}) == (v == '1')
                                              for v in ('', '0', 'true', 'yes', '1 ', ' 1', '1')))
check('not a market line', mf.parse_chat('store buy 5', 1) is None and mf.parse_chat('marketing', 1) is None)
check('status', mf.parse_chat('market', 3) == dict(type='market-op', ctx=3, op='status'))
check('board by id', mf.parse_chat('/market 5057', 4) == dict(type='market-op', ctx=4, op='board', item=5057))
check('board word', mf.parse_chat('market board 5057', 4)['item'] == 5057)
b = mf.parse_chat('market buy 5057 7713933045211070464', 5)
check('buy keeps the u64 listing id as a string', b == dict(type='market-op', ctx=5, op='buy', item=5057, listing='7713933045211070464'))
check('list default retainer 0', mf.parse_chat('market list 0 3 2 120', 6) == dict(type='market-op', ctx=6, op='list', c=0, s=3, qty=2, unit=120, retainer=0))
check('list with retainer', mf.parse_chat('market list 1 0 1 9 2', 6)['retainer'] == 2)
check('bad list refused', mf.parse_chat('market list 0 x 1 9', 6) is None)
check('withdraw/reprice/collect', mf.parse_chat('market withdraw 12', 1)['op'] == 'withdraw' and mf.parse_chat('market reprice 12 30', 1)['unit'] == 30
      and mf.parse_chat('market collect', 1)['op'] == 'collect')

for command in ('board 2147483648', 'buy 2147483648 2', 'buy 5057 18446744073709551616',
                'withdraw 18446744073709551616', 'reprice 22 2147483648', 'list 0 2 1 1_00',
                'list 4 0 1 5', 'list 0 2 0 5', 'list 0 1 2 -1', 'list 0 2 1 5 2147483648',
                'buy 5057 -3', 'reprice 22 0', chr(178)):
    check('reject malformed market command ' + ascii(command), mf.parse_chat('market ' + command) is None)
check('overlong decimal rejected safely', mf.parse_chat('market ' + '9' * 5000) is None)
check('large listing preserved without float conversion',
      mf.parse_chat('market reprice 18446744073709551615 300')['listing'] == '18446744073709551615')

lines = []
steps = mf.result_steps(dict(type='market-result', accepted=True, log=735, logParams=[5057],
                             changed=[dict(c=0, s=4, item=5057, qty=1, hq=False, cond=30000, primary=True),
                                      dict(c=2000, s=0, item=1, qty=900, hq=False, cond=0, primary=True)],
                             lines=['market: bought']), log=lines.append)
names = [s.name for s in steps]
check('accepted buy -> both slot updates (bag and gil 2000) then one log line',
      names == ['UpdateInventorySlot', 'UpdateInventorySlot', 'SystemLogMessage'] and 2000 in ip.KNOWN_CONTAINERS)
op, payload = ip.system_log_message(735, [5057])
check('log row 735 built by the shared builder', steps[-1].opcode == op and steps[-1].payload == payload)
check('rules lines go to the front log', 'market: bought' in lines)
refused = mf.result_steps(dict(type='market-result', accepted=False, reason='retainer-missing', log=491, changed=[]))
check('refusal -> log row only', [s.name for s in refused] == ['SystemLogMessage'])
check('no row -> nothing', mf.result_steps(dict(accepted=False, log=0)) == [])

for reason, row in [('not-enough-gil', 392), ('bag-full', 388), ('listing-gone', 387)]:
    reply = dict(type='market-result', accepted=False, reason=reason, log=row,
                 changed=[dict(c=2000, s=0, item=1, qty=0), dict(c=0, s=4, item=5057, qty=2)])
    check(reason + ' repeated refusal never changes gil or inventory',
          all([step.name for step in mf.result_steps(reply)] == ['SystemLogMessage'] for _ in range(2)))

print('%d failed' % len(FAILED))
sys.exit(1 if FAILED else 0)
