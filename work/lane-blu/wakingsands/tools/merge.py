#!/usr/bin/env python
"""Build joined.md, merge-with-other-sources.md, stats.json from joined.json.

usage: python -I -B merge.py <joined.json> <work-dir> <out-dir>
"""
import json
import os
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from join import norm, tcn  # noqa: E402


def rows_of(md_path, ncols):
    out = []
    for ln in open(md_path, encoding='utf8'):
        if ln.startswith('|') and not ln.startswith('|---') and not ln.startswith('| No') and not ln.startswith('| #'):
            cells = [c.strip() for c in ln.strip().strip('|').split('|')]
            if len(cells) >= ncols:
                out.append(cells)
    return out


def main():
    jp, work, out = sys.argv[1:4]
    J = json.load(open(jp, encoding='utf8'))['spells']

    en_of = {}
    for r in json.load(open(os.path.join(work, 'lane-mobdata/mobs-arr.json'), encoding='utf8'))['rows']:
        en_of.setdefault(r['bnpcNameId'], set()).add(r['enName'].lower())
    for sl in json.load(open(os.path.join(work, 'lane-blu/spells.json'), encoding='utf8'))['spells']:
        for mm in sl['learn']['monsters']:
            for x in mm['bnpcNameIds']:
                en_of.setdefault(x['id'], set()).add(mm['en'].lower())
    # ---- other sources ----
    tt = {}
    for c in rows_of(os.path.join(work, 'lane-blu/teach-table.md'), 7):
        if c[0].isdigit():
            ids = [int(x) for x in re.findall(r'\((\d+)\)', c[4])]
            names = [re.sub(r'\(\d+\)', '', x).strip() for x in c[4].split(',')]
            en_only = [x.strip().lower() for x in c[4].replace('EN only:', '').split(',')] if 'EN only' in c[4] else []
            tt[int(c[0])] = {'conf': c[2], 'text': c[4], 'ids': ids, 'en': en_only, 'names': [norm(n) for n in names if n and 'EN only' not in n and 'totem' not in n and 'starter' not in n]}
    bh = defaultdict(list)  # spell -> list of (location, monster)
    for c in rows_of(os.path.join(work, 'lane-blu/bahamut-guide-teachers.md'), 5):
        nums = [int(x) for x in re.findall(r'\d+', c[0])] if re.match(r'^[\d／/]+$', c[0]) else []
        if not nums:
            continue
        if len(c) >= 6 and re.search(r'\d', c[4]):   # field table: # spell loc mon Lv note
            loc, mon = c[2], c[3]
        else:                                          # duty table: # spell duty mon Lv note
            loc, mon = c[2], c[3]
        for n in nums:
            bh[n].append((loc, mon))
    ge = {}
    G = json.load(open(os.path.join(work, 'lane-mobdata/ge/blu-teachers-ge.json'), encoding='utf8'))['spells']
    for g in G:
        ids = set()
        names = []
        for m in g['geTeachingMonsters']:
            names.append(m['geName'])
            for x in m.get('localLookupByEnglishNameOnly', []):
                ids.add(x['bnpcNameId'])
        ge[g['number']] = {'ids': ids, 'names': names, 'duties': [d['duty'] for d in g['geDuties']], 'res': g['resolution']}

    stats = Counter()
    lines = ['# 學技網 (thewakingsands blue-mage) × 本機 TC 資料對照 (joined)', '',
             '來源：https://thewakingsands.github.io/blue-mage/（簡體社群攻略，T3）；抓取 2026-12-08。TC 名稱一律取本機表（mobs-arr.json / spells.json），Garland CN 僅用來確認 id。', '',
             '狀態：confirmed = Garland CN 名稱與頁面相同且地點/等級相符；probable = 簡轉繁名稱相同且地點/等級相符但未取得 Garland CN 確認；candidate = 只有同名但地點不符（不計入）；unresolved。', '',
             '| No | TC 名稱 | 版本 | 來源 | 怪物 (CN → TC) | id | 狀態 |', '|---|---|---|---|---|---|---|']
    mrows = ['# 與其他來源合併 (merge-with-other-sources)', '',
             '比對對象：work/lane-blu/teach-table.md (TT)、work/lane-blu/bahamut-guide-teachers.md (BH)、work/lane-mobdata/ge/blu-teachers-ge.json (GE)。WS = 本次學技網。', '',
             '判定：agree = WS 與至少一個其他來源在怪物 id 或繁體名稱上有交集；disagree = 其他來源有怪物資料但與 WS 沒有交集；ws-only / other-only = 僅一方有資料；n/a = 圖騰或起始技能。', '',
             '| No | TC 名稱 | WS 已解 id | TT ids | BH 怪物 | GE 怪物 (EN)→id | 判定 | 備註 |', '|---|---|---|---|---|---|---|---|']
    spell_ok = {}
    verdicts = Counter()
    disagreements = []
    for sp in J:
        no = sp['no']
        ws_ids = []
        ws_names = []
        status_rank = {'confirmed': 4, 'probable': 3, 'name-unique': 2, 'name-multi': 1, 'candidate': 0, 'unresolved': 0}
        best = -1
        has_totem = any(s['kind'] == 'totem' for s in sp['sources'])
        has_auto = any(s['kind'] == 'auto' for s in sp['sources'])
        for s in sp['sources']:
            if s['kind'] in ('totem', 'auto'):
                lines.append('| %d | %s | %s | %s | %s | - | - |' % (no, sp['tcName'], sp['patch'], s['kind'], (s['note'] or '自動習得')))
                continue
            dtxt = ''
            if 'duty' in s:
                d = s['duty']
                dtxt = ' → %s (cfc %s, %s)' % (d['tcName'], d['cfcId'], d['status']) if d['cfcId'] else ' → (副本未對上)'
            for m in s['monsters']:
                ids = ['%d' % x['bnpcNameId'] for x in m['ids']] if m['status'] in ('confirmed', 'probable', 'name-unique', 'name-multi') else []
                tcn_ = '/'.join(sorted({x['tcName'] for x in m['ids']})) if m['ids'] else ''
                zone = (s['zoneCn'] or '') + ('(%s,%s)' % (s['x'], s['y']) if s['x'] is not None else '') + (' [%s]' % s['rank'] if s['rank'] else '')
                lines.append('| %d | %s | %s | %s %s%s | %s → %s | %s | %s |' % (
                    no, sp['tcName'], sp['patch'], s['kind'], zone, dtxt, m['cn'], tcn_ or '?', ','.join(ids) or '-', m['status']))
                stats['monster_' + m['status']] += 1
                if m['status'] in ('confirmed', 'probable', 'name-unique', 'name-multi'):
                    ws_ids += [x['bnpcNameId'] for x in m['ids']]
                    ws_names += [norm(x['tcName']) for x in m['ids']]
                    best = max(best, status_rank[m['status']])
        ws_ids = sorted(set(ws_ids))
        spell_ok[no] = best
        tti = tt.get(no, {'ids': [], 'names': [], 'en': [], 'text': ''})
        bhm = bh.get(no, [])
        bh_names = [tcn(m) for _, m in bhm]
        gei = ge.get(no, {'ids': set(), 'names': [], 'duties': [], 'res': ''})
        if has_totem and not ws_ids:
            v = 'n/a'
        elif has_auto:
            v = 'n/a'
        else:
            wsn, wsi = set(ws_names), set(ws_ids)
            ws_en = set()
            for i in wsi:
                ws_en |= en_of.get(i, set())
            other_en = set(tti['en']) | {x.lower() for x in gei['names']}
            other_ids = set(tti['ids']) | set(gei['ids'])
            other_names = set(tti['names']) | set(bh_names)
            has_other = bool(other_ids or other_names or bhm or other_en)
            overlap = bool(wsi & other_ids) or bool(ws_en & other_en) or any(a in b or b in a for a in ws_en for b in other_en if a and b) or any(a in b or b in a for a in wsn for b in other_names if a and b)
            if not wsn and not has_other:
                v = 'none'
            elif wsn and not has_other:
                v = 'ws-only'
            elif has_other and not wsn:
                v = 'other-only'
            elif overlap:
                v = 'agree'
            else:
                v = 'disagree'
        verdicts[v] += 1
        note = ''
        if v == 'disagree':
            note = 'WS 與其他來源無交集'
            disagreements.append(no)
        mrows.append('| %d | %s | %s | %s | %s | %s | %s | %s |' % (
            no, sp['tcName'], ','.join(map(str, ws_ids)) or '-', ','.join(map(str, tti['ids'])) or ('(%s)' % tti['text'][:30] if tti['text'] else '-'),
            '；'.join('%s/%s' % (a, b) for a, b in bhm) or '-',
            ('、'.join(gei['names']) or '-') + (' → ' + ','.join(map(str, sorted(gei['ids']))) if gei['ids'] else ''), v, note))
    open(os.path.join(out, 'joined.md'), 'w', encoding='utf8').write('\n'.join(lines) + '\n')

    # ---- ARR field teachers vs project spawn ----
    arr = []
    for sp in J:
        for s in sp['sources']:
            if s['kind'] in ('field', 'hunt', 'fate', 'leve') and s['level'] <= 50:
                for m in s['monsters']:
                    ok = [x for x in m['ids'] if m['status'] in ('confirmed', 'probable')]
                    arr.append((sp['no'], sp['tcName'], s['kind'], s['zoneCn'], s['level'], m['cn'], m['status'],
                                ok, any(x['projectSpawn'] for x in ok)))
    sp_yes = [a for a in arr if a[7] and a[8]]
    sp_no = [a for a in arr if a[7] and not a[8]]
    unres = [a for a in arr if not a[7]]
    mrows += ['', '## ARR 區域（Lv≤50 野外／FATE／狩獵／理符）教學怪與本專案已佈怪 (spawn 檔) 對照', '',
              '「已佈」= mobs-arr.json 的 inProjectSpawnFiles 對該 BNpcName id 非空（任一 id 即算；同名不同 id 時另列）。狩獵怪 [A/B/S] 與 FATE 通常不在一般 spawn 檔，結果以實際比對為準。', '',
              '| No | 法術 | 類型 | 地區 | Lv | 怪物(CN) | 狀態 | id(TC名) | 已佈 |', '|---|---|---|---|---|---|---|---|---|']
    for a in arr:
        ids = ', '.join('%d %s%s' % (x['bnpcNameId'], x['tcName'], '' if x['projectSpawn'] else '(未佈)') for x in a[7]) or '-'
        mrows.append('| %d | %s | %s | %s | %d | %s | %s | %s | %s |' % (a[0], a[1], a[2], a[3], a[4], a[5], a[6], ids, 'Y' if a[7] and a[8] else ('N' if a[7] else '?')))
    mrows += ['', '### WS 未解的 ARR 野外怪：其他來源是否有 id（僅供人工確認，未納入計數）', '', '| No | 法術 | 地區 | 怪物(CN) | TT ids/文字 | BH 同法術怪物 |', '|---|---|---|---|---|---|']
    for a in unres:
        mrows.append('| %d | %s | %s | %s | %s | %s |' % (a[0], a[1], a[3], a[5], (','.join(map(str, tt.get(a[0], {}).get('ids', []))) or tt.get(a[0], {}).get('text', '-')), '；'.join('%s/%s' % x for x in bh.get(a[0], [])) or '-'))
    mrows += ['', '## 統計', '', '- 判定分佈：' + json.dumps(dict(verdicts), ensure_ascii=False),
              '- 與其他來源 disagree 的法術：' + (', '.join(map(str, disagreements)) or '無'),
              '- ARR(Lv≤50) 野外類來源怪物筆數：%d；已解 id：%d；其中已佈 %d、未佈 %d；未解 %d' % (len(arr), len(sp_yes) + len(sp_no), len(sp_yes), len(sp_no), len(unres))]
    open(os.path.join(out, 'merge-with-other-sources.md'), 'w', encoding='utf8').write('\n'.join(mrows) + '\n')
    spells_with = [n for n, b in spell_ok.items() if b >= 3]
    conf_spells = [n for n, b in spell_ok.items() if b >= 4]
    nameonly = [n for n, b in spell_ok.items() if b in (1, 2)]
    st = {'spells': len(J), 'spellsWithConfirmedOrProbable': len(spells_with), 'spellsWithConfirmed': len(conf_spells), 'spellsOnlyNameEqualInSheet': nameonly,
          'monsterStatus': {k: v for k, v in stats.items()}, 'verdicts': dict(verdicts), 'disagreements': disagreements,
          'arrFieldMonsterRows': len(arr), 'arrResolved': len(sp_yes) + len(sp_no), 'arrSpawned': len(sp_yes),
          'arrNotSpawned': len(sp_no), 'arrUnresolved': len(unres),
          'spellsNoResolvedMonster': sorted(n for n, b in spell_ok.items() if b < 1)}
    json.dump(st, open(os.path.join(out, 'stats.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    print(json.dumps(st, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
