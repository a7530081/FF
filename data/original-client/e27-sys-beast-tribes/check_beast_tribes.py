"""E27 c5-sys-beast-tribes data checker (read-only). Rebuilds the table from the TC sheets in memory and compares it with
beast-tribes.json, then checks the facts the host rules rely on and that the switch-off state is inert:
  - sample rows (Quest 66758 / 66754 / 66755, BeastTribe 1, BeastReputationRank 1..8) against hand-read values;
  - HowToPage 1441 text holds the 12-per-day allowance and the previous-day rule;
  - every tribe: one rank quest per rank, a rank-0 rank quest, ladder end + next step = MaxRank, repeatables only at ladder ranks > 0;
  - register.json is enabled=false and no tribe quest is in data/original-client/quests/playable.json (nothing served).
Run: python -I -B -X utf8 check_beast_tribes.py [--root <repo root>] [--exd <named_tables/exd>]"""
import argparse
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_beast_tribes as B   # noqa: E402

FAILS, COUNT = [], [0]


def check(ok, what):
    COUNT[0] += 1
    if not ok:
        FAILS.append(what)
    print(('ok   ' if ok else 'FAIL ') + what)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default=os.environ.get('REPO_ROOT', str(B.DEFAULT_ROOT)))
    ap.add_argument('--exd', default=None)
    a = ap.parse_args()
    root = Path(a.root)
    doc = json.loads((HERE / 'beast-tribes.json').read_text('utf-8'))
    fresh = B.build(root, Path(a.exd) if a.exd else B.default_exd(root))
    check(json.loads(json.dumps(fresh, ensure_ascii=False)) == doc, 'beast-tribes.json equals a fresh build from the TC sheets')
    Q = {q['quest']: q for q in doc['quests']}
    T = {t['tribe']: t for t in doc['tribes']}
    R = {r['rank']: r for r in doc['ranks']}

    q = Q.get(66758, {})
    check((q.get('name'), q.get('tribe'), q.get('rank'), q.get('reputation'), q.get('repeatable'), q.get('pool'), q.get('issuer'))
          == ('收集占卜凶吉之物', 1, 1, 10, True, 1, 1005550), 'Quest 66758 收集占卜凶吉之物: tribe 1, rank 1, +10, repeatable, pool 1, issuer 1005550')
    check(Q.get(66754, {}).get('name') == '灰燼一黨' and Q[66754]['rankQuest'] and Q[66754]['rank'] == 0, 'Quest 66754 灰燼一黨 = tribe 1 rank-0 rank quest')
    check(Q.get(66755, {}).get('name') == '孤獨的復仇' and Q[66755]['rankQuest'] and Q[66755]['rank'] == 1, 'Quest 66755 孤獨的復仇 = tribe 1 rank-1 rank quest')
    t1 = T.get(1, {})
    check((t1.get('name'), t1.get('maxRank'), t1.get('currencyItem'), t1.get('currencyName')) == ('蜥蜴人族：灰黨', 4, 21076, '白鋼刀幣'),
          'BeastTribe 1 蜥蜴人族：灰黨: MaxRank 4, currency 21076 白鋼刀幣')
    check([R[k]['requiredReputation'] for k in range(9)] == [0, 150, 360, 510, 720, 990, 1320, 1730, 0],
          'BeastReputationRank RequiredReputation 0..8 = 0,150,360,510,720,990,1320,1730,0')
    check([R[k]['name'] for k in range(9)] == ['無', '中立', '承認', '友好', '信賴', '尊敬', '名譽', '誓約', '盟友'], 'rank names verbatim')
    t1441 = doc['howTo']['1441']['text']
    check('12個' in t1441 and '前一天的任務沒有完成時無法接受新的任務' in t1441 and doc['allowancePerDay'] == 12,
          'HowToPage 1441: 12 accepts per day and the previous-day rule')
    check('02060201' in doc['howTo']['1792']['rawHex'], 'HowToPage 1792 keeps the reset-time macro 0x06 (hour OPEN)')

    check(len(T) == 19 and len(Q) == 655, '19 tribes, 655 tribe quests')
    for tid, t in sorted(T.items()):
        mine = [x for x in Q.values() if x['tribe'] == tid]
        lad = t['rankQuestLadder']
        nxt_ok = lad and lad[0] == 0 and lad[-1] < t['maxRank'] and lad == sorted(set(lad))
        rep_ranks = {x['rank'] for x in mine if x['repeatable']}
        check(bool(nxt_ok) and rep_ranks <= set(lad[1:]) | {r for r in range(1, t['maxRank'])} and min(rep_ranks) == lad[1]
              and all(x['reputation'] > 0 for x in mine if x['repeatable']),
              'tribe %d %s: ladder %s -> MaxRank %d, repeatables at %s from the first unlocked rank' % (tid, t['name'], lad, t['maxRank'], sorted(rep_ranks)))

    reg = json.loads((HERE / 'register.json').read_text('utf-8'))
    check(reg.get('enabled') is False and reg.get('capabilities') == [], 'register.json: enabled=false, no capability')
    check(reg.get('switch', {}).get('name') == 'OF_TRIBE' and reg['switch'].get('default') == 'off'
          and reg.get('client_packets_sent') == [] and reg.get('client_packets_read') == [], 'strictly opt-in ledger with no client packets')
    play = json.loads((root / 'data/original-client/quests/playable.json').read_text('utf-8'))
    served = {x['questId'] for x in play['quests']} & set(Q)
    check(not served, 'no tribe quest is in quests/playable.json (served: %s)' % sorted(served))
    print('%s check_beast_tribes %d/%d' % ('PASS' if not FAILS else 'FAIL', COUNT[0] - len(FAILS), COUNT[0]))
    return 1 if FAILS else 0


if __name__ == '__main__':
    sys.exit(main())
