#!/usr/bin/env python
"""Join wakingsands sources.json to local TC data.

usage: python -I -B join.py <sources.json> <work-dir> <out-dir> [--offline]
  <work-dir> = D:/Download/remake/work   (reads lane-blu/spells.json, lane-mobdata/mobs-arr.json,
               lane-mobdata/blu-teachers.json)
Writes <out-dir>/joined.json. Garland CN docs are cached under <out-dir>/raw-garland/.
TC display names always come from the local sheets (mobs-arr.json / spells.json), never from the website.
"""
import difflib
import json
import os
import re
import subprocess
import sys
import time

# ---- simplified -> traditional (only characters occurring in the guide's names; hand-built) ----
PAIRS = ('万萬东東两兩个個丰豐丽麗义義乌烏乐樂习習书書乱亂争爭云雲亚亞产產亵褻仆僕从從伪偽体體侦偵兰蘭关關兹茲养養兽獸内內写寫冲衝决決净淨凯凱击擊刚剛刹剎剑劍剧劇务務动動区區卫衛历歷压壓厅廳参參双雙发發变變号號吨噸启啟员員哔嗶唤喚喷噴噜嚕园園围圍国國图圖圣聖场場坏壞坚堅复復头頭夺奪奥奧娅婭学學宫宮宽寬导導寿壽尔爾岁歲岛島币幣师師库庫废廢庙廟异異弃棄弹彈强強录錄彻徹忆憶恶惡惊驚惨慘战戰护護挥揮捣搗换換掷擲断斷无無时時术術机機杀殺极極枪槍栖棲树樹楼樓欢歡欧歐气氣没沒泽澤济濟渊淵渔漁灭滅灯燈灵靈灾災炼煉点點烧燒独獨狮獅狱獄猎獵猪豬玛瑪现現电電疗療痴癡监監盖蓋离離种種类類粪糞红紅约約级級纱紗纳納纵縱纷紛线線终終绒絨结結统統维維缇緹缝縫罗羅脉脈脚腳腾騰苏蘇获獲营營萨薩蓝藍虚虛蚂螞蜕蛻蝾蠑补補袭襲装裝视視觉覺讨討设設诅詛识識诗詩诡詭语語诺諾读讀贝貝财財贤賢败敗贪貪贯貫赌賭赛賽赞贊车車转轉轰轟达達迹跡连連遗遺钳鉗钻鑽铁鐵铃鈴铜銅锁鎖锋鋒锤錘镇鎮长長门門闪閃间間闷悶闻聞阁閣阳陽阵陣阶階陆陸陨隕隐隱难難雾霧静靜页頁顺順须須领領颈頸风風飞飛馆館马馬驻駐驼駝骑騎骚騷鱼魚鲁魯鲶鯰鸟鳥鸠鳩鸣鳴鸥鷗鹅鵝鹫鷲鹰鷹黄黃齐齊齿齒龙龍龟龜数數对對庄莊后後凶兇')
S2T = {PAIRS[i]: PAIRS[i + 1] for i in range(0, len(PAIRS), 2)}
# word-level overrides (TC sheet spelling differs from char-by-char conversion)
WORD = {'库尔扎斯': '庫爾札斯', '扎哈克': '札哈克'}


def s2t(s):
    for k, v in WORD.items():
        s = s.replace(k, v)
    return ''.join(S2T.get(c, c) for c in s)


def norm(s):
    return re.sub(r'\s+', '', (s or '').replace('·', '・').replace('\u00b7', '・'))


def tcn(s):
    return norm(s2t(s))


def lvrange(txt):
    nums = [int(x) for x in re.findall(r'\d+', str(txt or ''))]
    return (min(nums), max(nums)) if nums else None


def curl_cn(gid, cache, offline):
    f = os.path.join(cache, '%d.json' % gid)
    if os.path.exists(f):
        try:
            return json.load(open(f, encoding='utf8'))
        except Exception:
            pass
    if offline:
        return None
    url = 'https://www.garlandtools.cn/db/doc/mob/chs/2/%d.json' % gid
    time.sleep(0.3)
    try:
        r = subprocess.run(['curl.exe', '-sS', '-A', 'Mozilla/5.0', '-m', '30', url],
                           capture_output=True, timeout=45)
        txt = r.stdout.decode('utf8', 'replace')
        d = json.loads(txt)
        json.dump(d, open(f, 'w', encoding='utf8'), ensure_ascii=False)
        return d
    except Exception as e:
        return {'error': str(e)}


VARIANT = {'鱼': '渔'}


def cn_eq(a, b):
    f = lambda x: ''.join(VARIANT.get(c, c) for c in norm(x))
    return f(a) == f(b)


def cn_name(doc):
    try:
        return doc['mob']['name']
    except Exception:
        return None


def main():
    src_path, work, out = sys.argv[1:4]
    offline = '--offline' in sys.argv
    cache = os.path.join(out, 'raw-garland')
    os.makedirs(cache, exist_ok=True)
    src = json.load(open(src_path, encoding='utf8'))['spells']
    spells_local = json.load(open(os.path.join(work, 'lane-blu/spells.json'), encoding='utf8'))['spells']
    mobs = json.load(open(os.path.join(work, 'lane-mobdata/mobs-arr.json'), encoding='utf8'))['rows']
    bt = json.load(open(os.path.join(work, 'lane-mobdata/blu-teachers.json'), encoding='utf8'))['spells']

    # ---- pool of candidate BNpcName rows (all names from local TC sheets) ----
    pool = {}  # key (bnpcNameId, garlandId or None)

    def add(gid, nid, tc, lvl, zone_tc, zone_en, origin, spawned=None, arr=None):
        k = (nid, gid)
        r = pool.get(k)
        if r is None:
            r = pool[k] = {'garlandId': gid, 'bnpcNameId': nid, 'tcName': tc, 'level': lvrange(lvl),
                           'zoneTc': zone_tc, 'zoneEn': zone_en, 'origins': [], 'spawn': None, 'arrField': None}
        if origin not in r['origins']:
            r['origins'].append(origin)
        if spawned is not None:
            r['spawn'] = spawned
        if arr is not None:
            r['arrField'] = arr

    for m in mobs:
        add(m['garlandId'], m['bnpcNameId'], m['tcDisplayName'], m['levelText'], m['tcPlaceName'],
            m['garlandZoneEn'], 'mobs-arr', bool(m.get('inProjectSpawnFiles')), m.get('arrFieldZone'))
    for s in bt:
        for c in s.get('garlandNameCandidates', []):
            for g in c['garlandCandidates']:
                add(g['garlandId'], g['bnpcNameId'], g['tcName'], g.get('level'), g.get('tcPlaceName'),
                    g.get('garlandZoneEn'), 'blu-teachers')
    # per-spell T3-EN-joined candidate ids (no garlandId, no level)
    spell_cand = {}
    for sp in spells_local:
        ids = set()
        for m in sp['learn']['monsters']:
            for x in m['bnpcNameIds']:
                ids.add(x['id'])
                if not any(k[0] == x['id'] for k in pool) and x.get('tcName'):
                    add(None, x['id'], x['tcName'], None, None, None, 'spells.json')
        spell_cand[sp['number']] = ids
    by_name = {}
    for r in pool.values():
        by_name.setdefault(norm(r['tcName']), []).append(r)
    # garlandId of a nameId pair known elsewhere? (same nameId may come with and without garlandId)
    gid_of = {}
    for r in pool.values():
        if r['garlandId']:
            gid_of.setdefault(r['bnpcNameId'], r['garlandId'])
    # spawn flag by nameId
    spawned_ids = {r['bnpcNameId'] for r in pool.values() if r['spawn']}

    bn_tc = json.load(open(os.path.join(out, 'bnpcname-tc.json'), encoding='utf8'))
    sheet_by_name = {}
    for k, v in bn_tc.items():
        sheet_by_name.setdefault(norm(v), []).append(int(k))
    cfc_full = json.load(open(os.path.join(out, 'cfc-tc.json'), encoding='utf8'))['rows']
    # ---- duty name pool ----
    duty_names = {int(k): v for k, v in cfc_full.items()}
    for sp in spells_local:
        l = sp['learn']
        if l.get('cfcId'):
            duty_names[l['cfcId']] = l['cfcNameTC']
    idx = json.load(open(os.path.join(work, '../data/original-client/duties/index.json'), encoding='utf8'))
    for d in idx['duties']:
        duty_names[d['cfc']] = d['tcName']

    def match_duty(cn):
        t = tcn(cn)
        best = None
        for cid, nm in duty_names.items():
            n = norm(nm)
            if n == t:
                return cid, nm, 1.0
            r = difflib.SequenceMatcher(None, n, t).ratio()
            if best is None or r > best[2]:
                best = (cid, nm, r)
        if best and best[2] >= 0.82 and ('零式' in cn) == ('零式' in best[1]):
            return best
        return (None, None, best[2] if best else 0)

    zone_cache = {}

    def level_ok(row, lv):
        rg = row['level']
        if rg is None:
            return None
        return rg[0] - 2 <= lv <= rg[1] + 2

    n_fetch = 0
    res_spells = []
    for sp in src:
        loc = spells_local[sp['no'] - 1]
        assert loc['number'] == sp['no']
        out_sp = {'no': sp['no'], 'cnName': sp['cnName'], 'tcName': loc['tcName'], 'enName': loc['enName'],
                  'actionId': loc['actionId'], 'patch': sp['patch'], 'minLevel': sp['minLevel'],
                  't1Learn': {'typeCodeC7': loc['learn']['typeCodeC7'], 'cfcId': loc['learn'].get('cfcId'),
                              'cfcNameTC': loc['learn'].get('cfcNameTC'),
                              'placeNameId': loc['learn'].get('placeNameId'),
                              'placeNameTC': loc['learn'].get('placeNameTC')},
                  'sources': []}
        for s in sp['sources']:
            o = {k: s[k] for k in ('kind', 'zoneCn', 'x', 'y', 'rank', 'fateCn', 'level', 'note')}
            o['monstersCn'] = s['monstersCn']
            zone_tc = tcn(s['zoneCn']) if s['zoneCn'] else None
            o['zoneTcConverted'] = zone_tc
            kind = s['kind']
            is_field = kind in ('field', 'hunt', 'fate', 'leve')
            if kind in ('duty', 'trial', 'raid'):
                cid, nm, ratio = match_duty(s['zoneCn'])
                o['duty'] = {'cfcId': cid, 'tcName': nm, 'matchRatio': round(ratio, 3),
                             'status': ('confirmed-name-equal' if ratio == 1.0 else 'probable-fuzzy') if cid else 'unresolved'}
            elif kind == 'carnivale':
                o['duty'] = {'cfcId': None, 'tcName': None, 'status': 'unresolved',
                             'note': 'Masked Carnivale stage; see work/lane-blu/carnivale.json'}
            if is_field:
                zr = [r for r in pool.values() if r['zoneTc']]
                zset = {r['zoneTc'] for r in zr}
                zt = zone_tc if zone_tc in {norm(z) for z in zset} else None
                if zt is None and zone_tc:
                    best = difflib.get_close_matches(zone_tc, [norm(z) for z in zset], 1, 0.9)
                    zt = best[0] if best else None
                o['zoneTcMatched'] = zt
            mons = []
            for mn in s['monstersCn']:
                m = {'cn': mn, 'status': 'unresolved', 'ids': [], 'notes': []}
                if kind == 'carnivale':
                    m['notes'].append('carnivale stage - not resolved here')
                    mons.append(m)
                    continue
                if mn == '?':
                    m['notes'].append('guide shows "?" for the monster name')
                    mons.append(m)
                    continue
                t = tcn(mn)
                cands = list(by_name.get(t, []))
                fuzzy = False
                if not cands:
                    close = difflib.get_close_matches(t, list(by_name.keys()), 3, 0.85)
                    for c in close:
                        cands += by_name[c]
                    fuzzy = bool(cands)
                t1place = norm(loc['learn'].get('placeNameTC') or '')

                def zone_ok(r):
                    if is_field:
                        mz = o.get('zoneTcMatched')
                        if mz is None:
                            return False
                        if r['zoneTc']:
                            return norm(r['zoneTc']) == mz
                        return t1place == mz   # row known only from the T3-EN join: use the spell's T1 PlaceName
                    zt2 = norm(r['zoneTc'] or '')
                    d = norm(o.get('duty', {}).get('tcName') or '') or tcn(s['zoneCn'] or '')
                    return bool((zt2 and (zt2 in d or zt2 in tcn(s['zoneCn']))) or r['bnpcNameId'] in spell_cand[sp['no']])

                def fetch_eq(r):
                    nonlocal n_fetch
                    gid = r['garlandId'] or gid_of.get(r['bnpcNameId'])
                    if not gid:
                        return gid, None, None
                    doc = curl_cn(gid, cache, offline)
                    n_fetch += 1
                    nm = cn_name(doc) if doc else None
                    return gid, nm, (None if nm is None else cn_eq(nm, mn))

                def rec(r, gid, nm, conf, basis):
                    return {'bnpcNameId': r['bnpcNameId'], 'garlandId': gid, 'tcName': r['tcName'],
                            'levelRange': r['level'], 'zoneTc': r['zoneTc'], 'garlandCnName': nm,
                            'garlandCnEqual': conf, 'projectSpawn': r['bnpcNameId'] in spawned_ids,
                            'basis': basis, 'origins': r['origins']}
                chosen = []
                comp = [r for r in cands if zone_ok(r) and level_ok(r, s['level']) is not False]
                for r in comp:
                    gid, nm, conf = fetch_eq(r)
                    chosen.append(rec(r, gid, nm, conf, 'fuzzy-name' if fuzzy else 'name-converted-equal'))
                status = None
                if chosen:
                    if any(c['garlandCnEqual'] for c in chosen):
                        chosen = [c for c in chosen if c['garlandCnEqual']]
                        status = 'confirmed'
                    else:
                        status = 'probable' if not fuzzy else 'candidate'
                        if any(c['garlandCnEqual'] is False for c in chosen):
                            m['notes'].append('Garland CN name differs from guide text for the rows listed')
                if status is None and is_field:
                    # pass 2: scan Garland rows of the zone (level +-2, then zone only); CN name decides
                    for lvl_rule in ('level', 'zone-only'):
                        rows = [r for r in pool.values() if r['garlandId'] and 'mobs-arr' in r['origins']
                                and zone_ok(r) and (lvl_rule == 'zone-only' or level_ok(r, s['level']))]
                        if len(rows) > (60 if lvl_rule == 'level' else 40):
                            m['notes'].append('zone scan (%s) skipped: %d rows' % (lvl_rule, len(rows)))
                            continue
                        hit = []
                        for r in rows:
                            gid, nm, conf = fetch_eq(r)
                            if conf:
                                hit.append(rec(r, gid, nm, conf, 'garland-cn-zone-scan(%s)' % lvl_rule))
                        if hit:
                            chosen = hit
                            status = 'confirmed' if lvl_rule == 'level' else 'probable'
                            if lvl_rule != 'level':
                                m['notes'].append('Garland CN name equal in zone but its level (%s) differs from the guide Lv.%d' % (hit[0]['levelRange'], s['level']))
                            break
                if status is None and cands:
                    # pass 3: converted name matches pool rows elsewhere; Garland CN name proves identity,
                    # zone/level of the guide taken as extra spawn (Garland keeps one zone per BNpcName)
                    hit = []
                    for r in cands[:12]:
                        if level_ok(r, s['level']) is False and is_field:
                            continue
                        gid, nm, conf = fetch_eq(r)
                        if conf:
                            hit.append(rec(r, gid, nm, conf, 'garland-cn-name-equal; Garland zone differs'))
                    if hit and is_field:
                        chosen, status = hit, 'probable'
                        m['notes'].append('Garland lists this BNpcName under another zone (%s); guide zone not in Garland' % hit[0]['zoneTc'])
                if status is None and not is_field:
                    # pass D (duty-like): rows of this duty's place or the spell's own T3-joined candidates;
                    # the Garland CN name decides (CN and TC boss names often differ)
                    rows = [r for r in pool.values() if r['garlandId'] and zone_ok(r)]
                    if len(rows) <= 90:
                        hit = []
                        for r in rows:
                            gid, nm, conf = fetch_eq(r)
                            if conf:
                                hit.append(rec(r, gid, nm, conf, 'garland-cn-duty-scan'))
                        if hit:
                            chosen, status = hit, 'confirmed'
                    else:
                        m['notes'].append('duty scan skipped: %d rows' % len(rows))
                if status is None and is_field and s['level'] <= 50:
                    # pass 3b (ARR only): scan every Garland row whose level range contains the guide level;
                    # the Garland CN name decides (handles CN/TC wording differences and multi-zone spawns)
                    rows = [r for r in pool.values() if r['garlandId'] and 'mobs-arr' in r['origins'] and r['arrField']
                            and r['level'] and r['level'][0] - 1 <= s['level'] <= r['level'][1] + 1]
                    rows.sort(key=lambda r: not zone_ok(r))
                    if len(rows) <= 260:
                        hit = []
                        for r in rows:
                            gid, nm, conf = fetch_eq(r)
                            if conf:
                                hit.append(rec(r, gid, nm, conf, 'garland-cn-level-scan'))
                        if hit:
                            chosen, status = hit, ('confirmed' if any(zone_ok(r) for r in pool.values() if r['garlandId'] == hit[0]['garlandId']) else 'probable')
                            m['notes'].append('found by Garland CN name over all ARR rows of this level; Garland zone: %s' % hit[0]['zoneTc'])
                    else:
                        m['notes'].append('level scan skipped: %d rows' % len(rows))
                if status is None:
                    # name-unique rows that Garland also knows: confirm identity through the CN name
                    for i in sheet_by_name.get(t, [])[:4]:
                        g2 = gid_of.get(i)
                        if g2:
                            doc = curl_cn(g2, cache, offline)
                            n_fetch += 1
                            nm = cn_name(doc) if doc else None
                            if nm is not None and cn_eq(nm, mn):
                                r = next(r for r in pool.values() if r['bnpcNameId'] == i and r['garlandId'] == g2)
                                chosen, status = [rec(r, g2, nm, True, 'garland-cn-name-equal (BNpcName sheet)')], 'probable'
                                m['notes'].append('identity confirmed by Garland CN name; zone/level of the guide not verifiable in Garland')
                                break
                if status:
                    m['status'] = status
                    m['ids'] = chosen
                else:
                    sheet_ids = sheet_by_name.get(t, [])
                    if not sheet_ids and not cands:
                        close = difflib.get_close_matches(t, list(sheet_by_name.keys()), 2, 0.9)
                        sheet_ids = [i for c in close for i in sheet_by_name[c]]
                        if sheet_ids:
                            m['notes'].append('fuzzy name against full BNpcName sheet')
                    if sheet_ids and len(sheet_ids) <= 8:
                        m['status'] = 'name-unique' if len(sheet_ids) == 1 else 'name-multi'
                        m['ids'] = [{'bnpcNameId': i, 'garlandId': gid_of.get(i), 'tcName': bn_tc[str(i)],
                                     'levelRange': None, 'zoneTc': None, 'garlandCnEqual': None,
                                     'projectSpawn': i in spawned_ids, 'basis': 'full-BNpcName-sheet name equal only',
                                     'origins': ['bnpcname-sheet']} for i in sheet_ids]
                        m['notes'].append('name equality in the TC BNpcName sheet only; no zone/level evidence; not counted as confirmed/probable')
                    elif cands:
                        m['status'] = 'candidate'
                        m['ids'] = [rec(r, r['garlandId'], None, None, 'name-only (zone/level not agreeing)') for r in cands[:8]]
                        m['notes'].append('same TC name exists but zone/duty/level do not agree; not counted')
                mons.append(m)
            o['monsters'] = mons
            out_sp['sources'].append(o)
        res_spells.append(out_sp)
        print('spell', sp['no'], 'done', flush=True)
    json.dump({'schema': 'wakingsands-blu-joined/1', 'fetched': '2026-12-08', 'garlandCnFetches': n_fetch,
               'spells': res_spells}, open(os.path.join(out, 'joined.json'), 'w', encoding='utf8'),
              ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
