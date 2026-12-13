"""Read static project data. --emit writes only adjacent snapshots."""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
Q = ROOT / 'data/original-client/quest-battles'


def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def key(qb, x):
    level = x.get('levelRow', x.get('placement', {}).get('levelRow'))
    check(type(qb) is int and type(level) is int and x['param'], 'invalid key')
    check(x.get('questBattleId', qb) == qb, 'battle mismatch')
    return qb, level, x['param']


def classify(k, bases, src):
    if len(set(bases)) > 1:
        return 'base-conflict'
    if not bases[0]:
        return 'no-base'
    if k not in src:
        return 'missing-key'
    row = src[k]
    if bases[0] != row['bnpcBaseId']:
        return 'base-conflict'
    if row['status'] == 'bound' and not (row['bnpcNameId'] and row['name']):
        return 'missing-name'
    return row['status']


def audit():
    p = Q / 'blk-qb-enemies/enemy-bindings.json'
    if not p.exists():
        p = ROOT / 'work/e27/lanes/blk-qb-enemies/stage' / p.relative_to(ROOT)
    print(p.relative_to(ROOT))
    roster = read(ROOT / 'work/codex/arr-base/quest-status.json')
    ids = {x['id']: x['kind'] for x in roster}
    check(len(ids) == len(roster) == 521, 'roster drift')
    src = {}
    for i, x in enumerate(read(p)['rows']):
        if x['role'] == 'enemy':
            k = key(x['questBattleId'], x)
            check(k not in src and x['nameplateCheck'] == 'OPEN', ('review source', k))
            src[k] = dict(x, index=i)
    lanes = defaultdict(list)
    quests = {}
    extra53 = []
    files = Counter()
    for lane in range(1, 5):
        for p in sorted((Q / f'e27-{lane}').glob('qb-*.json')):
            v = read(p)
            qb = v['questBattleId']
            files[qb] += 1
            check(p.stem == f'qb-{qb}', p)
            qs = sorted(t['questId'] for t in v['quests'])
            check(qs and quests.setdefault(qb, qs) == qs and set(qs) <= ids.keys(), ('quest mismatch', qb))
            if qb == 53:
                extra53 = sorted(set(v['uncoveredParams']) - {x['param'] for x in v['enemies']})
            for i, x in enumerate(v['enemies']):
                k = key(qb, x)
                base = x.get('bnpcBaseId', (x.get('base') or {}).get('bnpcBaseId'))
                bind = x.get('binding', {})
                check(x.get('role', x.get('side')) == 'enemy', k)
                if bind:
                    check(key(qb, bind) == k and bind['bnpcBaseId'] == base, k)
                candidate = (x.get('bnpcNameId') or (x.get('nameCandidate') or {}).get('bnpcNameId')
                             or bind.get('bnpcNameId') or bind.get('candidateBnpcNameId'))
                lanes[k].append([lane, i, base, candidate, x.get('status', bind.get('status'))])

    live = {}
    for v in read(Q / 'instance-bindings.json')['battles']:
        qb = v['questBattleId']
        check(v['questId'] in quests[qb], ('instance quest', qb))
        for i, x in enumerate(v['enemies']):
            k = key(qb, x)
            check(k in lanes and k not in live, ('instance key', k))
            check(classify(k, [x['bnpcBaseId']], src) == x['status'] == 'bound', k)
            check(x['bindingLevel'] == 'data' and all(x[t] == src[k][t] for t in
                  ('bnpcNameId', 'name', 'matchLevel', 'nameplateCheck')), ('instance drift', k))
            live[k] = [v['questId'], i]

    rows = []
    for k in sorted(src.keys() | lanes.keys()):
        x = src.get(k, {})
        refs = lanes.get(k, [])
        status = classify(k, [v[2] for v in refs], src) if refs else 'no-lane'
        if refs:
            check(status in ('bound', 'open', 'candidate', 'no-base'), (k, status))
            check(status != 'no-base' or (k[0] == 53 and k not in src), k)
        name = x.get('bnpcNameId') or x.get('candidateNameId')
        mismatch = bool(name and any(v[3] and v[3] != name for v in refs))
        rows.append(dict(key=k, result=status, lanes=refs, overlayIndex=x.get('index'),
                         overlayBase=x.get('bnpcBaseId'), overlayStatus=x.get('status'),
                         overlayNameId=name, matchLevel=x.get('matchLevel'), nameConflict=mismatch,
                         helperLike=bool(x.get('helperLike')), instance=live.get(k)))
    return dict(quests=quests, questKinds={i: ids[i] for i in sorted({j for qs in quests.values() for j in qs})},
                files=files, nonEnemyParams53=extra53, rows=rows)


def render(out):
    rows = out['rows']
    total = Counter(r['result'] for r in rows)
    live = {r['key'][0] for r in rows if r['instance']}
    scoped = [r for r in rows if r['lanes']]
    stats = defaultdict(Counter)
    for r in scoped:
        c = stats[r['key'][0]]
        c[r['result']] += 1
        c['instance'] += bool(r['instance'])
        c['diff'] += r['nameConflict']
        c['helper'] += r['helperLike']
        c['all'] += 1
    full = {q for q, c in stats.items() if c['bound'] == c['all']}
    nbound = total['bound']
    valid = nbound + total['candidate'] + total['open']
    conflict = sum(r['nameConflict'] for r in scoped)
    helper = sum(r['helperLike'] and r['result'] == 'bound' for r in scoped)
    method = Counter(r['matchLevel'] for r in scoped if r['result'] == 'bound')
    kinds = Counter(out['questKinds'].values())
    shortlist = sorted(q for q in full - live if any(out['questKinds'][t] == 'main' for t in out['quests'][q])
                       and all(r['matchLevel'] == 'position' and not (r['helperLike'] or r['nameConflict'])
                               for r in scoped if r['key'][0] == q))
    lines = [
        '# 2.0 任務戰鬥敵人比對',
        '',
        f'**OPEN。** {len(out["files"])} 場中有 {len(full)} 場的每個敵人都有 bound 資料，'
        f'其中 {len(full-live)} 場不在 instance 表。現有 instance 表的 QB {sorted(live)} 共 '
        f'{sum(bool(r["instance"]) for r in rows)} 列均符合三元鍵、基底、名稱 ID、文字、證據級別與 OPEN 名牌狀態。'
        '未啟用、未登記，未驗證進場、勝敗、獎勵或實機名牌。',
        '',
        f'從 work/codex/arr-base/quest-status.json 的 521 任務按 quests[].questId 交集，涉及 '
        f'{len(out["questKinds"])} 個任務（主線 {kinds["main"]}、職業 {kinds["class"]}）。'
        f'{sum(out["files"].values())} 份檔共 {sum(len(r["lanes"]) for r in scoped)} 列，'
        f'跨組 QB {sorted(q for q,n in out["files"].items() if n>1)} 去重後 {len(scoped)} 鍵。',
        '',
        f'- 三元鍵與基底一致 {valid}，其中 bound {nbound}（位置 {method["position"]}、同區同基底 {method["territory-base"]}），'
        f'candidate {total["candidate"]}，open {total["open"]}。後兩類需要獨立位置與名稱對應。',
        f'- QB53 有 {total["no-base"]} 個敵人參數不具有效台服 Level 與 base，不能據同區觀察反填。'
        f'另 {out["nonEnemyParams53"]} 不在敵人清單。反查 QB87、88 共 {total["no-lane"]} 個 overlay 鍵沒有 e27 檔，未推定任務歸屬。',
        f'- 舊候選與 overlay 有 {conflict} 鍵的非空名稱 ID 相異，見 nameConflict。bound 中有 {helper} 鍵標為 helperLike，'
        '仍需辨別輔助物件與擊殺目標。bound 僅代表來源表的資料層級，國際版觀察不能代替台服實機確認。',
        '',
        f'- 可先核對主線 QB {shortlist}。這 {len(shortlist)} 場未列入 instance，敵人全為位置級 bound，且無名稱差異或 helperLike。'
        f'名稱差異集中在 QB {sorted(q for q,c in stats.items() if c["diff"])}，須獨立核對。',
        '',
        '在儲存庫根目錄執行 `python -I -B -X utf8 work/codex/takeover3/arr-battle-coverage/audit.py` 比對快照。'
        '加 `--emit` 只更新本目錄兩份結果。讀取 data/original-client/quest-battles 下的 e27-1 至 e27-4、instance-bindings.json 和 '
        'blk-qb-enemies/enemy-bindings.json。最後一檔缺少時以 work/e27/lanes/blk-qb-enemies/stage 下相同相對路徑替代。',
        '',
        'results.json 的 key 依序為 questBattleId、levelRow、param。lanes 每列依序是組號、敵人索引、基底、舊名稱候選 ID、舊狀態。'
        'overlayIndex 指向 rows，instance 記任務 ID 與敵人索引，索引自 0 起。只納入 enemy。表中資料齊全仍須逐場檢查入口與勝敗規則。',
        '',
        '| QB | 任務 | bound | candidate | open | 缺基底 | instance 列 | 名稱差異 | 疑似輔助 |',
        '|---:|---|---:|---:|---:|---:|---:|---:|---:|']
    for qb, c in sorted(stats.items()):
        lines.append(f'| {qb} | {", ".join(map(str,out["quests"][qb]))} | {c["bound"]} | {c["candidate"]} | '
                     f'{c["open"]} | {c["no-base"]} | {c["instance"]} | {c["diff"]} | {c["helper"]} |')
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--emit', action='store_true')
    args = parser.parse_args()
    k = (1, 2, 'test')
    sample = {k: dict(bnpcBaseId=3, status='bound', bnpcNameId=4, name='test')}
    for bad in [(0, 2, 'test'), (1, 0, 'test'), (1, 2, 'other')]:
        check(classify(bad, [3], sample) == 'missing-key', bad)
    for bases, expected in [([3], 'bound'), ([4], 'base-conflict'), ([3, 4], 'base-conflict'), ([None], 'no-base')]:
        check(classify(k, bases, sample) == expected, bases)
    output = audit()
    report = render(output)
    for filename, content in [('report.md', report), ('results.json', json.dumps(output, ensure_ascii=False, sort_keys=True) + '\n')]:
        p = HERE / filename
        if args.emit:
            p.write_text(content, encoding='utf-8', newline='\n')
        else:
            check(p.read_text(encoding='utf-8') == content, 'snapshot drift: ' + filename)
    print(report.split('\n\n')[1])
