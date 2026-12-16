"""Recompute ARR v2 statuses without loading the game, runtime saves, or any candidate registrations."""
import argparse
import ast
from collections import Counter
from datetime import date
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
QUESTS = Path('data/original-client/quests')
OLD = 'work/e27/lanes/arr-quest-status-v2.json'
REPLAY = Path('tests/fixtures/e28-replay')
WALK = 'work/e27/lanes/tool-walker/evidence/walk-results-compact.json'
LIVE = 'work/e28/live3.md'
CLIENT = 'src/Reimagined.Runs/ClientQuests.cs'
FRONT = 'work/original-client-run/event_flow.py'
QB = 'data/original-client/quest-battles/instance-bindings.json'
STATES = 'arr-quest-status-v3.json'


def text(p):
    return (ROOT / p).read_text('utf-8-sig')


def load(p):
    return json.loads(text(p))


def ensure(ok, message):
    if not ok:
        raise ValueError(message)


def index(rows, key='questId'):
    out = {x[key]: x for x in rows}
    ensure(len(out) == len(rows), 'duplicate ' + key)
    return out


def write(path, obj, check):
    out = obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False, indent=1) + '\n'
    if check:
        ensure(text(HERE / path) == out, f'stale status: {path}')
    else:
        (HERE / path).write_bytes(out.encode())


def verify_stations(rows, listed):
    guide = text(HERE.parent / 'arr-cities/live-checklist.md')
    lines = [line.split('|') for line in guide.splitlines() if re.match(r'^\|\d+', line)]
    layout = [(city, pos) for city, count in [('uldah',23),('gridania',10),('limsa',10)]
              for pos in range(1, count+1)]
    ensure(len(lines) == len(layout), 'station checklist length changed')
    for (city, number), fields in zip(layout, lines, strict=True):
        pos, qid, label = int(fields[1]), int(fields[2].split()[0]), fields[4]
        ensure(pos == number and rows[qid]['cities'].get(city) == pos + 2,
               f'{city} station {pos}: {qid} out of order')
        trial = (ROOT / QUESTS / 'trial' / f'{qid}.json').is_file()
        if qid == 65981:
            trial = load('data/original-client/quest-battles/instance-qb11.json')['questTrial']['questId']==qid
        if qid == 65665:
            trial = load(QUESTS/'e27-gap-order-4/65665.json')['questId']==qid
        expected = 'P' if qid in listed else f'T{qid}' if trial else '未列'
        ensure(label.startswith(expected), f'{city} {qid} expected {expected}, found {label}')


def fourth_session(rows, full):
    guide = 'work/codex/takeover3/arr-cities/live-checklist.md'
    field = 'work/codex/takeover3/sastasha-live4.md'
    handover = 'docs/claude/handover-2026-12-15.md'
    lines = text(guide).splitlines()
    evidence = {}
    for pos, qid in enumerate((66086, 65839, 69388), 3):
        line = next(x for x in lines if x.startswith(f'|{pos}|{qid} '))
        ensure('第四場' in line and rows[qid]['cities']['uldah']==pos+2, f'check station {pos}')
        ensure(any('第四場' in x and str(qid) in x and '已交件' in x for x in text(handover).splitlines()), 'review turn-in')
        evidence[qid] = dict(scope='turn-in', source=handover, stationAfterIntro=pos, city='uldah')
    ensure(any('第四場已見伊達' in line and '完成 69393' in line for line in lines), 'review emote')
    evidence[69393] = dict(scope='turn-in', source=guide)
    ensure(all(marker in text(field) for marker in ('F29013 已用跳點','未見互動 766','F39020')), 'review assisted duty')
    evidence[65781] = dict(scope='assisted-duty-only', source=field)
    ensure(not full.intersection(evidence), 'partial evidence counted as complete')
    for qid,item in evidence.items():
        ensure(not rows[qid]['liveEvidence'], f'preserve prior evidence for {qid}')
        label = '僅副本片段，曾跳點，未證本任務交件' if item['scope']=='assisted-duty-only' else '已交件，未證同場自然全程'
        rows[qid]['liveEvidence'] = f"第四場部分紀錄，{label}。見 {item['source']}。"
    return evidence


def supported():
    cs = text(CLIENT)
    caps = set(re.findall(r'"([^"]+)"', next(l for l in cs.splitlines() if ' FrontServedCapabilities = ' in l)))
    front = ast.literal_eval(next(l.split('=', 1)[1].strip() for l in text(FRONT).splitlines() if l.startswith('SUPPORTED_CAPABILITIES =')))
    ensure(caps == front and len(caps) == 7, 'front and host capabilities changed, review gates')
    ensure('ServedFor(q, c)' in cs and 'aliases.TryGetValue(p' in cs, 'review Reachable()')
    profile = dict(re.findall(r'(?im)^set (OF_\w+)=(.*)$', text('Play-Trial.cmd')))
    for key, value in {'OF_QUEST_INTRO':'1', 'OF_QUEST_VARS':'1', 'OF_QUEST_ALLOW_HANDOVER':'1',
                       'OF_QUEST_BATTLE':'instance', 'OF_DUTY':'1', 'OF_QB_PROMPT':'1'}.items():
        ensure(profile.get(key) == value, f'{key} profile changed')
    ensure(not profile.get('OF_QUEST_TRIAL') and not profile.get('OF_QB_BIND') and not profile.get('OF_QB_WIRE'),
           'verify profile changes, never grant test candidates')
    return caps


def served_battle(row):
    # QuestBattlePrompt.BattleTable.Load / qb_prompt.battle_entry_served, no names=candidate.
    enemies = (row or {}).get('enemies', [])
    return bool(enemies) and row.get('waive') is not False and all(
        e.get('status') == 'bound' and int(e.get('bnpcNameId') or 0) > 0 for e in enemies)


def graph(rows, eligible, aliases):
    """Least fixed point of all/any previous checks, with one-step aliases and a cycle guard."""
    reached = set()

    def missing(row):
        return [q for q in row['prerequisites'] if q not in reached and not reached.intersection(aliases.get(str(q), []))]

    while True:
        added = set()
        for q in eligible - reached:
            r = rows[q]
            prev = r['prerequisites']
            ensure(r['prerequisiteJoin'] in ('all', 'any'), str(q))
            absent = missing(r)
            if not absent or (r['prerequisiteJoin'] == 'any' and len(absent) < len(prev)):
                added.add(q)
        if not added:
            break
        reached.update(added)
    return reached, {i:missing(r) for i,r in rows.items()}


def boundary_impact(rows, eligible, aliases, reached, boundary):
    # Counterfactual only. Never insert completion flags or relax the upstream requirements.
    out = {}
    for qid in sorted(boundary):
        ensure(qid not in reached, 'already reachable at boundary')
        after, missing = graph(rows, eligible | {qid}, aliases)
        ensure(reached <= after, 'reachability lost')
        out[qid] = dict(stillMissing=missing[qid] if qid not in after else [],
                        wouldReachSelf=qid in after,
                        additionalEligible=sorted(after - reached - {qid}))
    return out


def controls():
    rows = {k:dict(prerequisites=v, prerequisiteJoin='any' if k==4 else 'all')
            for k,v in {1:[],2:[99],3:[1,2],4:[1,2],5:[6],6:[5],7:[8],8:[]}.items()}
    ensure(graph(rows, set(rows)-{8}, {'99':[1]})[0] == {1,2,3,4}, 'alias/all/any/external/cycle/off')
    ensure(graph(rows, set(rows)-{8}, {})[0] == {1,4}, 'unlisted predecessor')
    impact = boundary_impact(rows, {1,3,4,6,7}, {'99':[8]}, {1,4}, [2,5,8])
    ensure(impact[2]['stillMissing']==[99] and not impact[5]['wouldReachSelf'], 'blocked alias or cycle')
    ensure(impact[8]['additionalEligible']==[7] and impact[8]['wouldReachSelf'], 'single candidate only')
    enemy = dict(status='bound', bnpcNameId=42)
    ensure(served_battle(dict(enemies=[enemy])), 'positive QB')
    for b in [None, {}, dict(enemies=[enemy], waive=False), dict(enemies=[enemy, {}]),
              dict(enemies=[dict(status='candidate', candidate={'bnpcNameId':42})])]:
        ensure(not served_battle(b), 'negative QB')


def evidence(rows, listed):
    replay = index(load(REPLAY / 'index.json')['quests'])
    ensure(set(replay) == {k for k,r in rows.items() if r['kind']=='main'}, 'all 298 main quests required')
    steps = 0
    for q, r in replay.items():
        path = r['file']
        ensure(re.fullmatch(r'msq-(?:1|2|3|gap)/'+str(q)+r'\.json', path), path)
        fixture = load(REPLAY / path)
        ensure(fixture['questId']==q and fixture['replayStatus']=='OPEN' and
               fixture['playableListed']==(q in listed) and len(fixture['steps'])==r['steps'], 'fixture drift '+str(q))
        steps += len(fixture['steps'])
    walker = {}
    for job in load(WALK):
        r = job['results']
        walker[job['abbr']] = dict(
            reached=[x['questId'] for x in r if x['reachableNormal']],
            completed=[x['questId'] for x in r if x['completedNormal']],
            aidedOnly=[x['questId'] for x in r if x['completedAided'] and not x['completedNormal']],
            trialOnlyNormal=[x['questId'] for x in r if x['reachableNormal'] and x['questId'] not in listed])
    ensure(len(walker)==8 and steps==1240, 'walker/fixture baseline changed')
    return walker


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true', help='compare both snapshots without writing')
    check = parser.parse_args().check
    controls()
    v = load(OLD)
    rows = index(v['quests'], 'id')
    ensure(len(rows)==521, 'ARR scope')
    old = {i:r['state'] for i,r in rows.items()}
    data = load(QUESTS/'playable.json')
    listed = index(data['quests'])
    ensure(set(listed) <= rows.keys(), 'new scope outside ARR')
    defs = index(load(QUESTS/'definitions-e25d.json')['quests'])
    intro = index(load(QUESTS/'intro-tour.json')['quests'])
    variables = index(load(QUESTS/'quest-vars.json')['quests'])
    battles = {b['questId']:b for b in load(QB)['battles']}
    caps = supported()
    walker = evidence(rows, listed)
    live3 = text(LIVE)
    ensure('accept -> [1,0,0]' in live3 and 'QuestCompleteFlag '+chr(96)+'27000101' in live3 and 'Verdict 8: MEASURED-live' in live3, 'review session C')
    full = {q for q,r in rows.items() if r['state']=='playable-live-verified'}
    ensure(full == {66104,66105,66130}, 'review v2 live evidence')
    full.add(65575)
    rows[65575]['liveEvidence'] = 'E28 live3 C，work/e28/live3.md:155–158，接取、場景 5、QuestCompleteFlag、LNC Lv2。交付過場未呈現。'
    live4 = fourth_session(rows, full)
    notes = {
        65939:'試驗限定。兩職業放籠、點火、指定擊殺與交貨通過離線重播。物品選擇回傳仍待實測。',
        65942:'兩職業接續 65939 驗過規則與重載。場景 100 取消重談及三種選獎有前端離線檢查。',
        65950:'試驗限定。兩職業三波 13 名敵人通過規則重播，隊長場景 4 為推定，兩名友軍職責為改編。待實機。',
        66225:'由 65950 離線戰鬥接續驗證領獎與重載，回城與實機對話未驗。',
        65951:'船件試驗限定。兩職業六場守衛戰與重載拾取、交付通過。敵人名稱和觸發時機待實機。',
        65948:'兩職業接續 65942 驗過規則與重載。場景 100 與提示 1 的選擇仍待實測。',
        66002:'試驗限定。三人救援六種順序及兩段交易有離線測試，場景與敵人時機待實機。',
        66005:'試驗限定。依角色、任務監聽及唯一詢問，將第 4 段 1002647 對應場景 19。過場 26 時機與戰鬥名牌待實機。',
        66080:'試驗限定。雙職業交信、五波 16 敵與 5 友軍、戰後領獎重播通過。10 個未辨識位置與場景 10 時機仍待驗。',
        66226:'兩職業從 66080 接續驗過對話與飄羽靴獎勵。自然行走及選單未驗。',
        66081:'試驗限定。兩職業穿脫 66226 獎勵、檢查提督室進出及交件重載通過，遺失補發及旅店醒來待核對。',
        66082:'試驗限定。兩職業驗過兩次到站、交信、模型獎勵及重載。場景與登船回傳待實機。',
        66210:'利姆薩兩職及格里達尼亞弓箭手完成離線接取、單次扣款、選獎和重載。客戶端換區未驗。',
        65856:'試驗限定。三職離線交付四人、戰敗重試、擊倒魔像、回程與交件。場景 26、名牌和戰後時機待實機。',
        65843:'試驗限定。三職離線放置、三次擊殺、重載與選獎通過。BH 初值、道具回傳和出怪時機待實機。',
        66086:'第四場首次失敗，重試成功交件。修正過場計時後仍待完整過場複驗。',
        65839:'第四場兩段交付取消後重談完成。未驗無輔助前置。',
        69388:'第四場補齊頭部裝備後交件。伺服器五部位品級檢查待核對。',
        65643:'live3 C:142–148 試驗 65643 有接取、升降梯、回報及下一站提供。未列正式清單，需核對 HUD 與過場。',
        65644:'live3 C:147 試驗前置後已接受並換區，未見本任務完整回報。',
        66069:'live3 B:25–33 由既有進度開始，第三種怪使用定位輔助，驗到升級與回報。',
        66131:'live3 B:62 觀察取消獎勵後再對話，未以同場接取至交付計。',
        66003:'live3 B:43–61 前置使用 questgrant，有物件與交付證據。',
        66207:'live3 B:64–75 試驗名單下三名守衛與回報均完成，標記未清。',
        66079:'live3 B:77–88 舊提示模式卡住，非目前 instance 路徑實測。',
        66895:'預設關閉。五個範圍，前三關選路需擊殺 2/4/3，場 1 和 44 淡出恢復待驗。',
        66979:'預設關閉。兩名衛兵分開計數，安撫後交件。場 2 尾淡出待驗。',
        66993:'預設關閉。三城招募 5/4/5 人，場 1、35 尾淡出與場 36 時機待驗。',
        66995:'預設關閉。冰壁範圍、兩名異端者、兩次騎兵對話，場 6 警告與過場待驗。',
        66996:'預設關閉。八件制服分別交付，場 30、39、41 待核對。',
        65588:'預設關閉。場 2、6、9，場 1 尾淡出阻擋實機，606、607 待驗。',
        65589:'預設關閉。救援三人敵群與三區 3/3/5，敵名推定，場 2、12、40 待驗。',
        65957:'場 5→6 動作 41 推定，旁邊物件不計，未實機。',
        65958:'監視後按位置 5584488 擊殺，動作 56 和名稱仍待驗。',
        65959:'三次監視後分別驗 3、3、5 個位置，名稱和實際生成時機待驗。',
        65960:'場 3→4 推定，三種獎勵已離線核對。',
        65962:'同座標兩次等待分實例，取一瓶交一瓶。場 15 與動作派送待驗。',
        65963:'明示確認與跨區對話僅離線。換區實際位置、轉場待驗。',
        65956:'離線驗搜尋與跨區對話。場 3 綁動作 41 為推定，場 1、7 淡出待驗。',
        70127:'IC 5063 僅離線模擬。第 1 段戰果和第 2 段回區分開。場 3、9、保護機制與生成待驗。',
        65954:'伺服器離線試驗。兩波各六個獨立位置。名稱、等級、觸發時機和場 6 尾淡出待驗。',
        65965:'伺服器離線試驗。物件 2005045 場 6→7 推定，場 13 領獎，14 及實機待驗。',
        65905:'八人 CFC 84 模擬通關。分開驗證初抵、回程、三選一。尾王與演出待驗。',
        65904:'兩段各三敵，已區分 3566 的兩個位置，場 17、名稱及實機觸發待驗。',
        65902:'四人模擬 CFC 32 通關、回區和交件。尾王及場 19、20 未驗。',
        65901:'伺服器離線驗一箱、場 9→10 交件與領獎。場 5 與尾淡出待驗。',
        65900:'伺服器離線驗四個獨立位置、等待、報告。前端未接入，場 11、12 待驗。',
        65899:'試驗在接取前核對三場歷史。場 3 淡出及三場前提待實機。',
        65624:'僅離線重播 QB101。五波清場為改編，實際判勝與場 11→12 待驗。',
        65620:'八人離線驗登記、模擬通關及回區。場 2→3 推定，尾王未綁定。',
        65618:'指定位置等待及場 15→16 領獎僅離線，等待時長和淡出恢復待驗。',
        65614:'場 6 明確同意才進 7，回傳假設與場 1 淡出待驗。',
        65613:'指定腳印與兩處生成點離線驗證。雙殺規則推定，場 2、36 尾淡出未驗。',
        65611:'只供離線。四人試驗使用模擬通關，場 26 回區與領獎分開。缺區域 1062 尾王生成依據。',
        65610:'預設關閉。五個位置、四筆名稱觀測。分波與搜尋時機推定，場 22 淡出待驗。',
        65605:'預設關閉。等待三次後張望，場 3、22 尾淡出待驗。',
        69419:'預設關閉。七個獨立生成點，場 2 開戰、15 戰後、21 報告，波次待驗。',
        66894:'預設關閉。用藥、三敵、回收兩具遺體與交付。953 回覆待驗。',
        66888:'預設關閉。兩名同名車夫、Level 4622373 場地擊殺與四選一。場 18 銜接待驗。',
        66883:'預設關閉。御道分層與旋轉範圍、兩種交件順序和重登。第 2 段場 4 尾淡出待驗。',
        66882:'預設關閉。監視物件觸發四個不同位置，死亡後重登，三選一。場 3、11、14 尾淡出待實機。',
        69415:'預設關閉。66881 衝突、兩名 NPC、四選一與重登。場 5、6 待實機。',
        66728:'預設關閉。八職隔離驗證，五次範圍、十個場地擊殺與重登。場 4 尾淡出待驗，實機不送進度。',
        69410:'預設關閉。兩種訪談順序、區域 137 場地擊殺和重登。警告與名牌待實機。',
        66335:'雙前置、指定場地死亡與 NPC 回收，場 2 與 3 時機待實機。',
        66336:'四次出示紐扣，末次後重登不重交。',
        66337:'莊園候選 422/255@3632938，撤退、通關、返回重登、回報與 66052 接取。搜尋器及演出待實機。',
        69399:'指定梅德羅德安撫，重登保留。',
        69400:'三處場地席茲擊殺，回報後兩條支線可接。',
        66322:'預設關閉。搜尋後擊倒指定敵人，名牌和物件待實機。',
        66323:'預設關閉。指定道具、五點去重、交付五份。物件與選物待實機。',
        66318:'預設關閉。五線索、兩物、QB58 三波及重登。場 12、名牌、友軍時序待實機。',
        66319:'離線接續 QB58 回報，未驗移動。',
        66311:'預設關閉。場 3 伏擊與場 4 再談，名稱和觸發待實機。',
        66312:'單件交信後重登不重交，交易畫面待實機。',
        66313:'前端重播四人訪談全部 24 種順序。',
        66314:'預設關閉。兩名同名敵人依生成點分開計數，名牌待實機。',
        66292:'預設關閉。驗點火、場地敵人、同一生命取物、重登和交件。選物回覆與名牌待實機。',
        66297:'三人各一份，離線驗六種順序與重登。',
        66310:'沿用正式入口。OF_BEACON 試驗驗四次場地擊殺和 4、4、1 交付。交易畫面待實機。',
        66280:'預設關閉。張望、交信、重登後領獎離線驗證。半徑與鏡頭待實機。',
        66282:'預設關閉。兩道門、212 入區、場 3 與 33 張券離線驗證，過場待實機。',
        66283:'沿用正式入口，八職從 66282 連跑至橋上。',
        66284:'沿用正式入口，離線驗三人六種順序與重登。',
        66050:'預設關閉。CFC1 八職離線驗尾王死亡、離場、153 場 4 和交件。全程行走、機關及過場待實機。',
        66279:'沿用正式定義。連接 66050 驗一份精油交付、重登後領獎。客戶端待驗。',
        69398:'預設關閉。追查、守衛死亡、再談、QB13 八敵與交件離線驗證。場景、波次及五名友軍的職能待實機。',
        66274:'預設關閉。五調查與三擊殺的規則驗 6720 種順序，八職離線場地驗重登、倖存者與交件。方向、場景、敵人分組待實機。',
        69397:'OF_WINE 試驗。八職離線場地六個有效生成點，三次死亡、重登與三份交件。實機未驗。',
        66273:'OF_WINE 試驗。交一份濁酒與重登領獎四種選項通過，實機未驗。',
        69396:'分段交件試驗預設關閉。離線八職驗雞蛋、耳飾各一次、四種選獎與重登。取得時間與跨區待實機。',
        69395:'木桶試驗預設關閉。八職離線核對指定目標、重登、放棄重接及領獎。初始數量與使用訊息 953 為推定，讀條及離場待實機。',
        66260:'預設關閉。八職離線 QB57 四波與兩名友軍、失敗重試、重登及交件。4261155 名稱、勝利條件與場景回傳待實機。',
        66261:'接續 66260 八職離線四區指定站位及重登領獎。換區與場景 4 淡出待實機。',
        66255:'預設關閉。前端 24 種訪談順序，八職離線場地四殺、重登倖存者、木箱與交付選獎。觸發高度、場景 8 回傳待實機。',
        69394:'預設關閉。規則及前端各驗五項目標 120 種順序，八職離線場地擊殺、採集去重、重登交件通過。採集 3、4、8 對應與顯示待實機。',
        66251:'試驗限定。八職離線確認雙物品交件、跳舞、重登與三種獎勵。發放時點、場景 3 至 6、90 和 9 尾段淡出待實機。',
        66246:'試驗限定。八職使用藥液、場地擊殺與死亡驗證、交件前後重登和領獎離線通過。交件腳本只收乳根一份，自動取得與場景回傳待實機。',
        66216:'試驗限定。QB46 八職離線四波九敵、三友軍、互斥、敗退重試及交件已核對。乘務員場景與友軍分工待實機。',
        66219:'以前置 66216 同分支接取，八職離線核對交件後軍籍與重登互斥。軍票和過場待實機。',
        66217:'試驗限定。QB48 八職離線四波九敵、三友軍、互斥、敗退重試及交件已核對。乘務員場景與友軍分工待實機。',
        66220:'以前置 66217 同分支接取，八職離線核對交件後軍籍與重登互斥。軍票和過場待實機。',
        66218:'試驗限定。QB47 八職離線四波九敵、三友軍、互斥、敗退重試及交件已核對。乘務員場景與友軍分工待實機。',
        66221:'以前置 66218 同分支接取，八職離線核對交件後軍籍與重登互斥。軍票和過場待實機。',
        66047:'試驗限定。八職各六種演說順序、重登、同位交付與 133 局部步行已離線核對。133 等待點依 Level 生成，場景 6、8、34 及三城過場待實機。',
        65879:'試驗限定。八職離線驗 QB45 四名友軍、四波 22 敵與 CFC56 指定首領、回報。名牌、勝利落點及過場待實機，火獄之楔未啟用。',
        65808:'正式表已列，另有 OF_QUEST_EXCHANGE 試驗。八職離線驗兩次交付各一件、重登不重扣與領獎。場景 1 到 2 過場 83、3 到 4 待實機。',
        66110:'試驗限定。八職驗變裝、訪談去重、重登及 212 報告。五人對話分支、21 退場及 24 確認待實機，遺失裝備補發未啟用。',
        66157:'試驗限定。八職離線驗範圍、兩名敵人分別擊倒與重載。救援場景 9 依說話者推定，待實機。',
        66158:'試驗限定。八職離線驗傳單先出示再交付。場景 2 空回傳與 6、8 確認後的接續場景待實機。',
        66156:'試驗限定。八職離線驗物件切換、重登防重扣與三種選獎。墓地三段地形重播通過，搜尋確認與領獎過場待實機。',
        66154:'試驗限定。六種回收順序與逐站重載，擊殺和回收分開。兩隻敵人時機、遺體互動和交付待實機。',
        66155:'離線接續交信和訪談，重載後拒絕重複訪談。實機對話與選獎待驗。',
        66196:'試驗限定。八職連續三個指定尾王、單人 QB44 三波三敵與交付。戰後場景 10 的 NPC 為推定，影片 12 與全程路線待驗。',
        66045:'八職由銅鈴及 QB44 接續，離線規則驗證選擇第一份獎勵，實際移動待驗。',
        66046:'八職離線由 66045 接續，重新載入後確認七項任務完成。實機待驗。',
        66213:'試驗限定。八職接續森都的工作，指定尾王位置，驗證退出、重入與交付。沿途機關未驗。',
        66214:'八職離線由 66213 接續，驗證 131103 票價及 197 Gil 交付。實際航程待驗。',
        65781:'試驗限定。八職離線指定尾王接敵，完成離場和回報。入口碰撞、機關及自然全程待驗。',
        66212:'八職離線接續交付，使用合成使節前置，付費搭機待實機。',
        66064:'試驗限定。三職離線驗過兩段免費登船、抵達回呼與交信，落點推定，原版過場待驗。',
        66209:'三職接續 66064 驗過付費回海都、選獎與重載，前端確認場景待實機。',
        66087:'試驗限制下三職各完成五波 16 殺、一次交付與重載。友軍和戰後場景 10 時機待實機。',
        66177:'三職接續 66087 驗過對話順序、交貨與耳飾入袋。未驗實機。',
        66088:'試驗限定。三職接續 66177，驗過耳飾裝卸、重載與入場。晚宴過場待實機。',
        65872:'試驗限定。三職離線驗過 QB39 四波、一名友軍、重試、回程與領獎。友軍職責、名牌及波次待實機。',
        66164:'三職接續 65872 離線交件一封，重載後領獎。未驗原版客戶端交易與換區。',
        66039:'三職試驗離線搜尋三處、擊殺、自動取石與交易。待核對名牌與取石時機。',
        65865:'三職離線在 140 擊倒四群光蚊，合成接敵位置。',
        65866:'三職離線送信一次，確認消耗後重載完成。換區待實機。',
        65868:'三職離線護身刀交付一件，重載領獎，實機數量待核。',
        65869:'三職離線接取、回報與重載，未驗走路。',
        65870:'三職離線接取、回報與重載，未驗走路。',
        69389:'live3 B:89–99 試驗事件敵人生成、擊殺與回報。三職離線接續 65866 擊殺男爵。',
        69393:'live3 B:105–111 計數完成，回報被阻擋。第四場已交件，未計為同場完整通過。ArrContact 八職各六種跳舞順序與重登離線通過。'}
    no_switch = set()
    for i, r in rows.items():
        q = listed.get(i)
        definition = q or defs.get(i)
        if definition:
            req = definition['requirements']
            r['prerequisites'] = req['previous']
            r['prerequisiteJoin'] = req.get('previousJoin') or 'all'
        r['inPlayableJson'] = q is not None
        if r['definitionFile'] and not (ROOT / r['definitionFile']).is_file():
            r['definitionFile'] = None
        if q:
            tokens = set(q['capabilities'])
            if tokens <= (caps - {'quest-var-sync','quest-battle','event-abort-cleanup','hand-over'}):
                no_switch.add(i)
            closed = tokens - caps
            gates = []
            if 'attune' in tokens and i in intro:
                closed.discard('attune')
                gates.append('OF_QUEST_INTRO=1 導覽專用路徑')
            if 'hand-over' in tokens:
                gates.append('OF_QUEST_ALLOW_HANDOVER=1')
            if 'quest-var-sync' in tokens:
                gates.append('OF_QUEST_VARS=1')
                if i not in variables:
                    closed.add('quest-var-sync')
            if 'quest-battle' in tokens:
                gates.append('OF_QB_PROMPT=1、OF_QUEST_BATTLE=instance、OF_DUTY=1')
                if not served_battle(battles.get(i)):
                    closed.add('quest-battle')
                    gates.append('缺可用的本任務戰鬥綁定，未採候選名稱。')
                else:
                    gates.append('本任務敵人綁定通過預設資料門檻。實際提示、進場、返回仍 OPEN。')
            ensure(i not in full or not closed, 'historically live has a new blocker')
            r['closedTokens'] = sorted(closed)
            r['state'] = ('waiting-capability:'+','.join(sorted(closed)) if closed else
                          'playable-live-verified' if i in full else 'playable-untested')
            r['remaining'] = gates + (['正式登記但仍受阻，缺 '+','.join(sorted(closed))] if closed else
                                     ['已實機完成，現版仍待回歸。'] if i in full else ['待實機由接取走到回報。'])
        else:
            # Keep v2 findings that are more specific than definitions-e25d (trade, scene and target gates).
            ensure(not old[i].startswith('playable-'), f'removed official entry {i}: review')
            if i==65643:
                r['state']='definition-ready-pending-integration'
                r['remaining']=['trial/65643.json 已有試驗交付紀錄，須另審正式整合。']
            elif old[i].startswith('waiting-capability:'):
                r['remaining']=['未正式登記。既有資料閘門：'+', '.join(r['closedTokens'])]+[
                    s for s in r['remaining'] if not s.startswith(('封閉能力：','主線已有的開關：'))]
            if i==65981:
                file='data/original-client/quest-battles/instance-qb11.json'
                scenes='data/original-client/quests/scenes/65981.json'
                trial=load(file)['questTrial']
                ensure(trial['questId']==load(scenes)['questId']==i and
                       [(s['seq'],s['type']) for s in trial['steps']]==[(0,'accept'),(1,'interact-eobj'),
                           (2,'quest-battle'),(3,'interact-eobj'),(255,'report')] and
                       trial['steps'][2]['questBattleId']==11, 'review QB11 trial and scenes')
                r['sceneMapFile']=scenes
                r['remaining']=[s for s in r['remaining'] if not s.startswith('三波支線都沒有')]
                r['remaining'].append('試驗來源 '+file+' 的 questTrial。第 3 段場景 5 仍待實機，未列正式表。')
            if 'quest-battle' in r['closedTokens']:
                if served_battle(battles.get(i)):
                    r['closedTokens'].remove('quest-battle')
                    if old[i].startswith('waiting-capability:'):
                        r['state'] = ('waiting-capability:'+','.join(r['closedTokens']) if r['closedTokens']
                                      else 'needs-live-measurement')
                        r['remaining'][0] = '本任務戰鬥綁定符合預設檢查。尚未正式登記，入口場景與交付待驗。'
                    if i == 66005:
                        r['remaining'].append('原始提示段落 3 與步驟段落 4 不一致，正式清單仍未登記。')
                elif battles.get(i,{}).get('waive') is False:
                    r['remaining'].append('waive=false，綁定存在仍不開放任務戰鬥。')
                else:
                    r['remaining'].append('QB11 試驗勝利一次寫入第 1 至 3 段，物件與回報檢查已離線重播。實戰 OPEN。' if i==65981 else
                                          'QB38 僅在指定試驗可用，未正式登記。' if i==66087 else
                                          '能力 token 已存在，尚缺正式任務與可用的逐任務戰鬥路徑。')
        if i in notes:
            r['remaining'].append(notes[i])
    eligible = {i for i,r in rows.items() if r['inPlayableJson'] and r['state'].startswith('playable-')}
    reached, blocked = graph(rows, eligible, data['aliases'])
    off,_ = graph(rows, no_switch, data['aliases'])
    for i,r in rows.items():
        r['naturallyReachable'] = i in reached
        r['upstreamNotPlayable'] = blocked[i] if r['prerequisiteJoin']!='any' or len(blocked[i])==len(r['prerequisites']) else []
        if i in eligible - reached:
            r['remaining'].append('前置未通，正式圖中無法自然抵達。')
    ensure(reached <= set(listed) and full <= reached and 65643 not in reached and 66207 not in reached, 'scope leakage')
    v['date'] = date.fromisoformat(load(HERE / STATES)['date']).isoformat() if check else date.today().isoformat()
    v['status'] = '沿用 v2 結構。正式名單搭配 Play-Trial.cmd 明列開關的靜態前置圖。實機依歷史記錄，不表示本版通過。'
    v['sources'] = ['data/original-client/quest-battles/instance-qb11.json', 'data/original-client/quests/scenes/65981.json', OLD, 'Play-Trial.cmd', CLIENT, FRONT, QB, 'src/Reimagined.Runs/QuestBattlePrompt.cs',
                    'work/original-client-run/qb_prompt.py', *[str(QUESTS / f).replace(chr(92), '/') for f in
                    ['playable.json','definitions-e25d.json','intro-tour.json','quest-vars.json']],
                    'docs/original-client-play.md', LIVE, WALK, REPLAY.as_posix()+'/index.json']
    v['sources'].extend(sorted({x['source'] for x in live4.values()}))
    v['landedInMainTree'] = f'playable.json 共 {len(listed)} 筆。其餘資料夾、單獨開關、trial、候選及測試輔助不視為正式登記。未登記任務沿用 v2 的缺資料及實測分流，非重新驗證所有場景。'
    v['servedCapabilities'] = sorted(caps)
    v['reachabilityRule'] = '只從正式可用項開始，依 previousJoin、直接 aliases 求最小閉包。含七筆 intro 導覽例外。未模擬等級、移動、職業、物件、戰鬥或劇情。'
    v['rules'].update({'playable-live-verified':'正式清單內歷史同場完整接取至回報，含 65575。',
                       'playable-untested':'正式清單與能力門檻通過，但缺完整實機。可能受上游阻擋。',
                       'definition-ready-pending-integration':'v2 指定候選或試驗完成未合入，仍需審查。',
                       'waiting-capability':'缺服務能力、逐任務綁定或 v2 未整合門檻；靜態 token 不等於已開通。'})
    v['countsByStateFull'] = dict(sorted(Counter(r['state'] for r in rows.values()).items()))
    v['countsByState'] = dict(sorted(Counter(r['state'].split(':')[0] for r in rows.values()).items()))
    v['naturallyReachableCount'] = len(reached)
    summary = {}
    for city in ('uldah','gridania','limsa'):
        by_position = {}
        for i,r in rows.items():
            pos = r['cities'].get(city)
            if pos and r['kind']=='main':
                by_position.setdefault(pos,[]).append(i)
        pos=1
        while pos in by_position and reached.intersection(by_position[pos]):
            pos+=1
        blocked_here = by_position.get(pos, [])
        after_intro = max(0,pos-3)
        summary[city] = dict(lastStation=pos-1, lastStationAfterIntro=after_intro,
                             firstBlocked=blocked_here, introCompleteInGraph=pos>2)
        ensure(blocked_here and all(q not in reached for q in blocked_here), f'{city} missing boundary')
    first = {q for city in summary.values() for q in city['firstBlocked']}
    impact = boundary_impact(rows,eligible,data['aliases'],reached,first)
    report = dict(hypotheticalSingleGate=impact,profile='Play-Trial.cmd, no trial injection or test aids', registered=len(listed), eligible=len(eligible),
                  staticReached=len(reached), staticWithSwitchesOff=len(off), liveFull=sorted(full), fourthSession=live4, cities=summary,
                  partialOrTrial=notes, historicalWalker=walker, changes={i:[old[i],r['state']] for i,r in rows.items() if old[i]!=r['state']})
    verify_stations(rows, listed)
    write(STATES, v, check)
    write('evidence.json', report, check)
    print(v['countsByState'], {k:t for k,t in report.items() if k not in ('historicalWalker','partialOrTrial')})


if __name__=='__main__':
    main()
