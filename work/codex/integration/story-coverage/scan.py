"""Static MSQ coverage. Default checks the snapshots, --write only refreshes this directory."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import importlib.util
import re
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
DATA = ROOT / 'data'
CLIENT = DATA / 'original-client'
Q = CLIENT / 'quests'
MSQ = DATA / 'story/msq'
PY = ROOT / 'work/original-client-run'
HOST = ROOT / 'src/Reimagined.OriginalFront'
EXP = HERE.parent / 'expansion-quest'
XDEFS = {'hw': '3.x', 'sb': '4.x', 'shb': '5.x', 'ew': '6.x', 'dt': '7.0–7.3'}
SPECIAL = {65645: 'quests/e27-gap-data-2/65645.json', 65665: 'quests/e27-gap-order-4/65665.json',
           65697: 'quest-battles/instance-qb14.json', 65917: 'quests/e27-gap-cap-2/65917.json',
           65923: 'quests/e27-gap-cap-3/65923.json', 65981: 'quest-battles/instance-qb11.json',
           65983: 'quests/e27-gap-cap-2/65983.json'}


def require(test, msg):
    if not test:
        raise ValueError(msg)


def read(path):
    resolved = path.resolve(strict=True)
    require(resolved == path and resolved.is_relative_to(ROOT) and
            (resolved == ROOT / 'Play-Trial.cmd' or resolved.relative_to(ROOT).parts[0] in ('data', 'work', 'src')), f'Unexpected source {path.name}')
    return path.read_text(encoding='utf-8-sig')


def doc(path):
    return json.loads(read(path))


def rows(entries, key='id'):
    result = {}
    for row in entries:
        i = row[key]
        require(type(i) is int and 0 < i and i not in result, f'Bad or duplicate {key} {i}')
        result[i] = row
    return result


def constant(path, name):
    module = ast.parse(read(path))
    values = [ast.literal_eval(node.value) for node in module.body if isinstance(node, ast.Assign)
              and any(isinstance(t, ast.Name) and t.id == name for t in node.targets)]
    require(len(values) == 1, f'Check {path.name} {name}')
    return values[0]


def exclusions(program):
    # Parse only the unconditional prefix. A condition such as (id!=... || flag) is optional.
    prefix = program.split('QuestTrialIds.Where(id=>', 1)[1].split('(id!=', 1)[0]
    blocked = set()
    for test in filter(None, map(str.strip, prefix.split('&&'))):
        one = re.fullmatch(r'id!=(\d+)', test)
        span = re.fullmatch(r'\(id<(\d+) \|\| id>(\d+)\)', test)
        require(one or span, 'Review host trial filter')
        if one:
            blocked.add(int(one[1]))
        else:
            blocked.update(range(int(span[1]), int(span[2]) + 1))
    return blocked


def profile_ids():
    # This pure module takes an explicit dictionary, never a player's environment or saves.
    sys.path.insert(0, str(PY))
    try:
        import arr_profile as ap
        require(Path(ap.__file__).resolve() == PY / 'arr_profile.py', 'Unexpected profile module')
        groups = [{int(i) for i in ap.resolve({ap.SELECTOR: p})['OF_QUEST_TRIAL'].split(',')}
                  for p in ap.PROFILES]
        return len(groups), set().union(*groups)
    finally:
        sys.path.pop(0)


def possible(allowed, chain, aliases):
    """Least fixed point for prerequisite IDs alone, not a path for one character."""
    seen = set()
    while True:
        more = set()
        for i in allowed - seen:
            row = chain[i]
            test = any if row['prevJoin'] == 'any' else all
            if not row['prev'] or test(({p} | aliases.get(p, set())) & seen for p in row['prev']):
                more.add(i)
        if not more:
            return seen
        seen |= more


def vanilla_blockers(registered):
    legacy = rows(doc(Q / 'playable-e14.json')['quests'], 'questId')
    require(legacy.keys() <= registered.keys(), 'Unexpected legacy-only quest')
    # Mirror QuestPlans and _available with all optional switches unset, before actor/prereq gates.
    supported = set(constant(PY / 'event_flow.py', 'SUPPORTED_CAPABILITIES'))
    supported -= {'hand-over', 'cutscene', 'quest-var-sync', 'quest-battle', 'event-abort-cleanup'}
    caps, scenes = set(), set()
    for i, quest in (registered | legacy).items():
        if set(quest.get('capabilities') or ()) - supported:
            caps.add(i)
        if any(s.get('scenesBlocked') or (i not in legacy and not s.get('scenes')
                and any(a.get('completesStep') for a in s.get('interactions', []))) for s in quest['steps']):
            scenes.add(i)
    return caps, scenes


def trial_sources(msq):
    front = read(PY / 'quest_trial.py')
    host = read(HOST / 'QuestTrial.cs')
    direct = {int(p.stem) for p in (Q / 'trial').glob('*.json') if p.stem.isdigit()} & msq
    for i in direct:
        source = doc(Q / 'trial' / f'{i}.json')
        require(source['questId'] == i and isinstance(source.get('trial'), dict), f'Trial {i}')
    for i, rel in SPECIAL.items():
        source = doc(CLIENT / rel)
        source = source.get('questTrial', source)
        require(str(i) in front and str(i) in host and source['questId'] == i, f'Special {i}')
    require(not direct.intersection(SPECIAL), 'Reconcile overlapping trial sources')
    return direct, set(SPECIAL)


def xdef_lanes(chain, groups):
    lanes = {}
    complete, scenes, simple = set(), set(), set()
    for path in sorted(Q.glob('e28-xdef-*/register.json')):
        lane = path.parent.name.split('-')[2]
        reg = doc(path)
        require(not any(reg.get(k) for k in ('registered', 'enabled', 'live')), 'Recheck enabled E28 lane')
        for row in reg['quests']:
            i = row.get('questId', row.get('id'))
            require(i not in lanes and row['previous'] == chain[i]['prev'], f'XDEF predecessor {i}')
            require(not any(row.get(k) for k in ('registered', 'enabled', 'live')), f'Recheck XDEF status {i}')
            require((path.parent / f'{i}.json').is_file(), f'Missing XDEF {i}')
            lanes[i] = path.parent
            groups[XDEFS[lane]].add(i)
            if (path.parent / 'scenes' / f'{i}.json').is_file():
                scenes.add(i)
            if 'definitionComplete' in row:
                good = row['definitionComplete'] is True
            else:
                good = not row['missingByKind']
            if good:
                complete.add(i)
                if len(row['previous']) == 1 and set(row.get('capabilities', [])) <= {'cutscene'}:
                    simple.add(i)
    return lanes, complete, scenes, simple


def signature(*files):
    return hashlib.sha256('\0'.join(read(p) for p in files).encode()).hexdigest()


def reviewed(lanes, program):
    plans = EXP / 'plans.json'
    routes = rows(doc(plans)['quests'], 'questId')
    source = read(ROOT / 'src/Reimagined.Runs/ExpansionQuestTrials.cs')
    expected = {int(i): digest for i, digest in re.findall(r'\[(\d{5})\]\s*=\s*"([a-f0-9]{64})"', source)}
    order = constant(PY / 'expansion_quests.py', 'ALLOWED')
    require(tuple(routes) == tuple(order) and routes.keys() == expected.keys(), 'Trial lists diverge')
    require('ExpansionQuestBridge.Attach(' in program, 'No host attachment')
    require(signature(plans) == constant(PY / 'expansion_quests.py', '_DIGEST'), 'Client plan seal changed')
    require(f'Manifest = "{signature(plans)}"' in source, 'Plan seal changed')
    exp_file = CLIENT / 'e27-level-cap/quest-exp-1-100.json'
    require(f'Experience = "{signature(exp_file)}"' in source, 'EXP seal changed')
    for i, route in routes.items():
        folder = lanes[i]
        require(route['lane'] == folder.name, f'Lane {i}')
        files = [base / f'{i}.json' for base in (folder, folder / 'scenes', MSQ / 'quests')]
        require(signature(*files) == expected[i], f'Unreviewed definition {i}')
    for i in (67149, 67778):
        clip = signature(DATA / f'story/scenes/{i}.json')
        require(i in routes and re.search(rf'if \(id=={i}\)\s+Verify\("{clip}"', source),
                f'Native scene seal changed {i}')
    return routes


def read_module(path):
    require(path.resolve(strict=True) == path and path.is_relative_to(ROOT / 'work'), 'Unexpected import path')
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def npc_gated(routes):
    source = read(ROOT / 'src/Reimagined.Runs/ExpansionQuestTrials.cs')
    host = re.search(r'if \(site\.Territory is ([\d or]+)\)\s+Require\(Environment\.GetEnvironmentVariable\("OF_E27_EXPANSION_NPCS"', source)
    require(host, 'Check host NPC placement gate')
    host_ids = {int(z) for z in host[1].split(' or ')}
    front = read(PY / 'event_flow.py')
    placements = re.search(r'EXPANSION_PLACEMENTS = frozenset\((\{[^}]*\})\)', front)
    require(placements, 'Check NPC placement table')
    client_ids = ast.literal_eval(placements[1])
    ids = set()
    for i, route in routes.items():
        zones = {s['territory'] for s in route['steps']}
        require(zones & host_ids == zones & client_ids, f'Different host and client placements {i}')
        if zones & host_ids:
            ids.add(i)
    return ids


def terrain_trials(territories, routes):
    """A per-route exception. Never add 398 to the global index or infer other trial fields."""
    terrain = read(ROOT / 'src/Reimagined.Server/Territories.ReviewedField.cs')
    server = read(ROOT / 'src/Reimagined.Server/Territories.cs')
    host = read(ROOT / 'src/Reimagined.Runs/ExpansionQuestTrials.cs')
    front = read(PY / 'expansion_quests.py')
    require('catalog.TryReviewedField398(entries)' in server and
            'ExpansionQuestTrials.RequestsTerrain398(' in terrain and
            'ParseSelection(selection)?.Contains(67149)==true' in host and
            'requested.Contains(67149)' in host and '!served(398)' in host and
            'requested.Remove(67149)' in host and '(q != 67149 or area_398)' in front,
            'Check route-specific territory gate')
    host += read(HOST / 'ExpansionQuestBridge.cs')
    for switch in ('OF_E27_HW_398', 'OF_SCENES_NEW', 'OF_E27_EXPANSION_NPCS', 'OF_EXPANSION_QUEST_TRIAL'):
        require(all(switch in source for source in (terrain, host, front)), f'Check {switch}')
    expected = doc(CLIENT / 'e27-xter-hw/served-expected.json')
    require(expected['schema'] == 'e27-xter-hw-served-expected/1', 'Unexpected terrain manifest')
    old, field = territories['d2f1'], expected['territories']['d2f1']
    require(all(r['territoryId'] == 398 and r['intendedUse'] == 1 and r['city'] is None and
                r['bgPath'] == 'ex1/02_dra_d2/fld/d2f1' for r in (old, field)) and
            old['served'] is None and field['served'] == 'field' and
            old['placeName'] == field['placeName'] and field['collision'] is True and
            field['markers'] is True and {s['territory'] for s in routes[67149]['steps']} == {398} and
            routes[67149]['previous'] == [67148], 'Recheck field 398 and quest 67149')
    return {67149: {398}}


def screen(simple, scenes, lanes, routes, banned):
    """Narrow by index before reading any NPC or scene tables. No game or server startup."""
    territories = doc(DATA / 'territories/served-index.json')['territories']
    served = {r['territoryId'] for r in territories.values() if isinstance(r.get('served'), str)}
    trial_zones = terrain_trials(territories, routes)
    items = {r['id']: r.get('canHq', False) for r in doc(CLIENT / 'items/items.json')['rows']}
    # Both modules are data-only at import. Never call apply(), ids() or any runner.
    planner = read_module(EXP / 'verify_plans.py')
    frontend = read_module(PY / 'expansion_quests.py')
    require(npc_gated(routes) == frontend._PLACEMENT_ROUTES, 'Check client NPC switches')
    require(__debug__ and set(planner.LANES) == routes.keys(), 'Run without -O and check reviewed lanes')
    checks = {}
    zone_gaps = {}
    for i in sorted(simple & scenes):
        steps = doc(lanes[i] / f'{i}.json')['steps']
        if i in banned:
            checks[i] = 'host_deny'
        elif any(len(s.get('targetEnpc', [])) != 1 for s in steps):
            checks[i] = 'target'
        elif missing := {s['targetEnpc'][0]['territoryId'] for s in steps} - served - trial_zones.get(i, set()):
            checks[i] = 'zone'
            if len(missing) == 1:
                zone_gaps.setdefault(next(iter(missing)), []).append(i)
        else:
            lane = lanes[i].name.removeprefix('e28-xdef-')
            try:
                plan = planner.candidate(i, lane)
                frontend._load(plan)
            except (AssertionError, FileNotFoundError, KeyError, TypeError, ValueError):
                if i in routes:
                    raise
                checks[i] = 'definition_or_interaction'
                continue
            if i in routes:
                require(plan == routes[i] and planner.LANES[i] == lane, f'Changed reviewed steps {i}')
            rewards = doc(MSQ / 'quests' / f'{i}.json')['rewards']
            prizes = rewards['items'] + rewards['optionalItems']
            if any(r['count'] <= 0 or r['itemId'] not in items or
                   r.get('hq') and not items[r['itemId']] for r in prizes):
                checks[i] = 'item'
            else:
                checks[i] = 'match'
    return checks, zone_gaps, trial_zones


def scan():
    chain = rows(doc(MSQ / 'chain.json')['quests'])
    msq = set(chain)
    require(all(r['prevJoin'] in ('any', 'all') and set(r['prev']) <= msq for r in chain.values()),
            'Bad dependencies')
    require(possible(msq, chain, {}) == msq, 'Unexpected prerequisite cycle')
    arr = set(rows(doc(Q / 'msq-arr.json')['quests'], 'questId'))
    post = set(rows(doc(ROOT / 'work/codex/arr-post/scope.json')['quests']))
    require(post <= arr, 'Invalid 2.x partition')
    groups = {'2.0': arr - post, '2.x': post, **{v: set() for v in XDEFS.values()}}
    lanes, complete, scenes, simple = xdef_lanes(chain, groups)
    require(sum(map(len, groups.values())) == len(chain) and set.union(*groups.values()) == msq,
            'MSQ and version partitions diverge')
    flags = dict(re.findall(r'^set (OF_\w+)=(\S+)', read(ROOT / 'Play-Trial.cmd'), flags=re.MULTILINE))
    require(flags.get('OF_SCENES_NEW') == '1' and not any(flags.get(k) for k in
            ('OF_QUEST_TRIAL', 'OF_ARR_PROFILE', 'OF_EXPANSION_QUEST_TRIAL')), 'Check launcher defaults')
    catalog = doc(Q / 'playable.json')
    registered = rows(catalog['quests'], 'questId')
    aliases = {int(k): set(v) for k, v in catalog.get('aliases', {}).items()}
    default = msq & registered.keys()
    for i in default:
        req = registered[i]['requirements']
        require(req['previous'] == chain[i]['prev'] and req['previousJoin'] == chain[i]['prevJoin'],
                f'Catalog prerequisite {i}')
    caps, blocked_scenes = vanilla_blockers(registered)
    no_flags = default - caps - blocked_scenes
    direct, special = trial_sources(msq)
    trial = direct | special
    host = read(HOST / 'Program.cs')
    banned = exclusions(host)
    profile_count, presets = profile_ids()
    extra = HERE.parent / 'arr-continuation/continuation.py'
    stages = constant(extra, 'STEPS')
    cities = constant(extra, 'CITIES')
    continuation = {i for _, _, quests, _ in stages for i in quests}
    require(stages[-1][1] == (66346,) and 66347 not in presets | continuation and
            not presets & continuation and continuation <= (trial - banned) & arr,
            'Check ARR continuation')
    ops = read(HOST / 'QuestHost.cs')
    require('_ when q == 66347 && name != "abandon"' in ops and 'qb59-outcome-unavailable' in ops,
            'Recheck QB59 outcome and operation gate')
    require(presets <= (trial - banned) & arr, 'ARR presets changed')
    routes = reviewed(lanes, host)
    expansion = set(routes)
    require(not (default & trial or (default | trial) & expansion), 'Overlapping delivery modes')
    require(banned <= trial, 'Review missing host exclusions')
    selectable = (trial | expansion) - banned
    screened, zone_gaps, trial_zones = screen(simple, scenes, lanes, routes, banned)
    matched = {i for i, reason in screened.items() if reason == 'match'}
    require(expansion <= matched, f'Check enabled candidates {sorted(expansion - matched)}')
    short = matched - expansion - default - trial - banned
    npc_switch = npc_gated(routes)
    statuses = {'default': default, 'host_deny': banned, 'trial_source': trial - banned,
                'expansion_trial': expansion, 'arr_no_source': arr - default - trial,
                'candidate': short, 'xdef_only': set(lanes) - default - trial - expansion - short}
    require(set.union(*statuses.values()) == msq and sum(map(len, statuses.values())) == len(msq),
            'Categories must form a partition')
    overlays = {'no_flag_scene_cap_pass': no_flags, 'no_flag_cap_block': default & caps,
                'no_flag_scene_block': default & blocked_scenes, 'preset_union': presets,
                'trial_file': direct, 'special_source': special, 'scene_index': scenes,
                'definition_complete': complete, 'simple': simple, 'npc_switch': npc_switch,
                'default_id_closure': possible(default, chain, aliases),
                'no_flag_closure': possible(no_flags, chain, aliases),
                'source_id_closure': possible(default | selectable, chain, aliases)}
    available = default | selectable
    reachable = overlays['source_id_closure']
    require(66347 in reachable, 'Recheck QB59 prerequisites')
    without_contest = possible(available - {66347}, chain, aliases)
    overlays.update(continuation_added=continuation, terrain_switch=set(trial_zones),
                    source_entries=available, unregistered=msq - available,
                    excluding_qb59_closure=without_contest)
    frontier = set()
    for i in msq - available:
        previous = chain[i]['prev']
        gate = any if chain[i]['prevJoin'] == 'any' else all
        if not previous or gate(({p} | aliases.get(p, set())) & reachable for p in previous):
            frontier.add(i)
    require(all((Q / 'scenes' / f'{i}.json').is_file() for i in statuses['arr_no_source']),
            'Recheck ARR gap scenes')

    def tally(members):
        return {'total': len(members), **{k: len(v & members) for k, v in (statuses | overlays).items()}}
    linked = {i for i in expansion if set(chain[i]['prev']) <= expansion | default}
    return {
        'schema': 1, 'catalog_entries': len(registered), 'profiles': profile_count,
        'continuation_profiles': len(stages) * len(cities),
        'conditional_zones': {str(i): sorted(zones) for i, zones in trial_zones.items()},
        'reviewed_zones': len({s['territory'] for r in routes.values() for s in r['steps']}),
        'reviewed_scenes': sum(len(s['scenes']) for r in routes.values() for s in r['steps']),
        'reviewed_steps': sum(len(r['steps']) for r in routes.values()),
        'versions': {k: tally(v) for k, v in groups.items()}, 'all': tally(msq),
        'screen': dict(sorted(Counter(screened.values()).items())),
        'single_zone_rechecks': {str(k): v for k, v in sorted(zone_gaps.items(), key=lambda p: (-len(p[1]), p[0]))},
        'ids': {k: sorted(v) for k, v in {
            'frontier': frontier, 'remaining_arr_20': groups['2.0'] - reachable,
            'host_deny': banned, 'special_source': special, 'arr_no_source': statuses['arr_no_source'],
            'expansion_trial': expansion, 'already_linked_to_another_catalog_entry': linked,
            'candidate': short, 'npc_switch': npc_switch}.items()},
        'closure_gain_if_formalized': {str(i): sorted(possible(available | {i}, chain, aliases) - reachable)
                                      for i in sorted(frontier)},
        'prerequisites': {str(i): chain[i]['prev'] for i in sorted(expansion | short)}
    }


def ids(values):
    return '、'.join(map(str, values)) or '無'


def render(report):
    total = report['all']
    cases = report['ids']
    selection = set(cases['expansion_trial'])
    npc = set(cases['npc_switch'])
    linked = set(cases['already_linked_to_another_catalog_entry'])
    score = report['screen']
    zone_head = '、'.join(f"{z} 區 {len(qs)} 筆" for z, qs in list(report['single_zone_rechecks'].items())[:3])
    candidates = '額外待審 ID 為 ' + ids(cases['candidate']) if cases['candidate'] else '未發現可直接增列的額外項目'
    lines = [
        '# 2.0 至 7.3 主線接入盤點',
        '',
        f"共 {total['total']:,} 個主線 ID。預設目錄登錄 {total['default']} 筆，另有 "
        f"{total['trial_source']} 筆 ARR 試驗來源未遭主機直接排除、{total['expansion_trial']} 筆資料片指定試驗。"
        f"合計 {total['source_entries']} 筆有登錄或可選來源，仍有 {total['unregistered']} 筆未接入。"
        "前置、角色條件、場景與副本仍會逐項檢查。本表不代表實機通關。",
        '',
        '## 各版本的互斥分類',
        '',
        '| 版本 | 主線 | 預設登錄 | ARR 試驗來源 | 資料片指定試驗 | 主機排除 | ARR 缺入口 | 待審候選 | 僅資料片定義 |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|',
    ]
    columns = ('total', 'default', 'trial_source', 'expansion_trial', 'host_deny', 'arr_no_source',
               'candidate', 'xdef_only')
    for version, row in (report['versions'] | {'合計': total}).items():
        lines.append('| ' + version + ' | ' + ' | '.join(str(row[k]) for k in columns) + ' |')
    lines += [
        '',
        f"- playable.json 共 {report['catalog_entries']} 筆，其中 {report['catalog_entries'] - total['default']} 筆在主線之外。"
        f"主線試驗檔 {total['trial_file']} 筆加上 {total['special_source']} 筆特殊載入來源，已扣除主機明確排除的 {total['host_deny']} 筆才計入 ARR 試驗。",
        f"- Play-Trial.cmd 一般路徑開啟新場景，沒有直接選取 ARR 設定組或資料片試驗。"
        f"OF_ARR_PROFILE 的 {report['profiles']} 組設定合併去重僅涵蓋 {total['preset_union']} 個試驗 ID。"
        f"獨立的 arr-continuation 有 {report['continuation_profiles']} 組，另涵蓋 {total['continuation_added']} 個試驗 ID，止於 66346。"
        "其他來源另需逐筆檢查 OF_QUEST_TRIAL、戰鬥、地形和事件條件。",
        f"- 若完全不帶開關，依 event_flow.py 的舊場景與能力篩選，{total['no_flag_scene_cap_pass']} 個預設主線 ID 通過兩項靜態條件。"
        "此情境與 Play-Trial.cmd 的設定不同。",
        '',
        '## 主線斷點與優先順序',
        '',
        f"- 依 chain.json 的 all / any、playable.json 的別名逐輪合併。只算預設 ID 可串 {total['default_id_closure']} 筆。"
        f"再計入全部未排除的試驗來源，依賴圖可串 {total['source_id_closure']} 筆。"
        "不同起始城、互斥分支與設定組合併計算，僅檢查前置 ID，未代入角色、職業或通關結果。",
        f"- 66347 的 QB59 勝負尚未驗證，QuestHost 目前只接受放棄。從前置圖排除它後只剩 "
        f"{total['excluding_qb59_closure']} 筆可能串起。此數仍未扣除其他執行條件。"
        "後段用預置進度重播，不能當作自然連續通關。",
        f"- 第一批缺入口的 ID 為 {ids(cases['frontier'])}。2.0 未串起的 ID 為 {ids(cases['remaining_arr_20'])}。",
        f"- ARR 缺入口的 {total['arr_no_source']} 筆為 {ids(cases['arr_no_source'])}。"
        "皆有場景索引，仍缺正式登錄或一般試驗載入入口。不能單憑場景檔推定任務條件已完成。",
    ]
    for i, more in report['closure_gain_if_formalized'].items():
        lines.append(f"- 若 {i} 經驗收並正式接入，僅按前置圖可多串 {len(more)} 筆，含該任務本身。"
                     "這是記憶體內的圖計算，沒有授予任務或更動進度。")
    lines += [
        '',
        '## 資料片的可選接入',
        '',
        f"- 資料片 {total['scene_index']} 筆有場景索引，{total['definition_complete']} 筆定義標為完整。"
        f"其中 {total['simple']} 筆符合單一前置且只需對話或過場的初篩。"
        f"依序排除主機禁用 {score.get('host_deny', 0)} 筆、非單一 NPC {score.get('target', 0)} 筆、"
        f"扣除專用地圖試驗後仍缺區域的 {score.get('zone', 0)} 筆。符合現有檢查 {score.get('match', 0)} 筆，"
        f"{candidates}。",
        f"- 若只缺一個區域索引，最值得先重查的三區為 {zone_head or '無'}。"
        "這只統計缺少哪些區域，補地形後仍要檢查 NPC、場景、獎勵與前置。",
        f"- 已以試驗清單、前後端允許 ID、檔案摘要、NPC 點位、演出順序與獎勵表核對 "
        f"{len(selection)} 個任務、{report['reviewed_steps']} 次互動、{report['reviewed_scenes']} 段場景，"
        f"涉及 {report['reviewed_zones']} 區。未載入任何區域快取。",
        f"- 需 OF_SCENES_NEW=1 並用 OF_EXPANSION_QUEST_TRIAL 指定 ID。"
        f"原有 {len(selection - npc)} 筆為 {ids(sorted(selection - npc))}。"
        f"另 {len(npc)} 筆 {ids(sorted(npc))} 還需要 OF_E27_EXPANSION_NPCS=1。",
        "- 67149 還需要 OF_E27_HW_398=1、398 地形與雙向落點檢查通過。"
        "只在該任務選取時檢查專用地圖，通用 served-index 不變。前置 67148 仍需另行接通。",
        f"- 僅 {ids(sorted(linked))} 的直接前置也已列入試驗或預設清單。其餘 {len(selection - linked)} 筆缺對應的已接入前置。"
        "前置 ID 詳見 counts.json，保留原進度檢查。",
        '',
        '## 留給實機的項目',
        '',
        '有合法前置進度時，確認區域切換後 NPC 出現、對話結束後回到操作狀態、交付與獎勵只結算一次。'
        '67778 第 2 段需觀察兩段演出能否依序播完、回到交付階段。'
        '67149 待前置可用後，確認 397 往返 398、三次互動、四段場景及五選一獎勵。'
        '缺入口、地圖未登錄、主機排除等先在離線環境處理。',
        '',
        '## 重跑',
        '',
        '在本目錄執行 `python -B -X utf8 scan.py`。預設只讀，比對 counts.json 與本報告。'
        '更新快照時加 `--write`，只會更新本目錄的兩份輸出。'
        '使用專案現有 Python 3.10 以上版本，保留斷言。沒有啟動客戶端或服務，也不讀存檔。',
        '',
        '索引以 data/story/msq/chain.json 為母表。2.x 採 work/codex/arr-post/scope.json，'
        '資料片採 data/original-client/quests/e28-xdef-*/register.json。'
        '接入核對依據為 Program.cs 的 QuestTrialIds 過濾、QuestTrial.cs、quest_trial.py、'
        'QuestHost.cs、arr-continuation/continuation.py、ExpansionQuestTrials.cs、Territories.ReviewedField.cs、'
        'expansion_quests.py 與 expansion-quest/verify_plans.py。',
    ]
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument('--write', action='store_true', help='Refresh counts.json and report.md here')
    options.add_argument('--check', action='store_true', help='Read-only snapshot check (default)')
    args = parser.parse_args()
    require(__debug__, 'Do not use -O')
    report = scan()
    outputs = {'counts.json': json.dumps(report, indent=2, ensure_ascii=False) + '\n',
               'report.md': render(report)}
    for name, content in outputs.items():
        path = HERE / name
        require(path.resolve() == path, f'Refusing linked output {name}')
        if args.write:
            path.write_text(content, encoding='utf-8', newline='\n')
        elif not path.is_file() or read(path) != content:
            raise SystemExit(f'{name} differs. Check integration changes before refreshing snapshots.')
    info = report['all']
    print(f"MSQ {info['total']}, catalog {info['default']}, ARR trial sources {info['trial_source']}, "
          f"expansion trials {info['expansion_trial']}, host exclusions {info['host_deny']}, "
          f"candidate IDs {info['candidate']}. Snapshots {'updated' if args.write else 'match'}.")


if __name__ == '__main__':
    main()
