from pathlib import Path
import json,hashlib,re,ast
O=Path(__file__).resolve().parent;rd=lambda n:json.loads((O/n).read_text(encoding='utf-8-sig'));d=rd('roadmap.json');before=rd('roadmap-before-925374a.json');counts={x['token']:x for x in d['counts']};citykeys=['uldah','gridania','limsa'];cells=lambda cs:' / '.join(str(cs[k]['min']) if cs[k]['min']==cs[k]['max'] else f"{cs[k]['min']}–{cs[k]['max']}" for k in citykeys)
proof=d['source_lines'];line=lambda file,term:next((x['line'] for x in proof[file] if x['term']==term),None)
front='work/original-client-run/event_flow.py';rules='src/Reimagined.Runs/ClientQuests.cs';builder='work/e25d/tools/build_playable_e25d.py';commonfront=f'{front}:{line(front,"if unsupported_capabilities(q):")}（cap清單:{line(front,"SUPPORTED_CAPABILITIES =")}）';commonrules=f'{rules}:{line(rules,"Capabilities.Any")}（cap清單:{line(rules,"FrontServedCapabilities =")}）'
gates={
'cutscene':('已在02/E26開啟，仍需場景旗標/畫面驗收',commonfront,commonrules),
'scene-order':('合成缺口名，沒有同名runtime cap；須證明順序，不能加常數放行',f'{front}:365消費已產生play plan；信心閘門在{builder}:180附近',f'{rules}:100只看已載清單/能力/前置；順序可信度由產生器擋'),
'eobj':('runtime eobj-interact；規則Interact已有，前端任務物件路由/讀條/到達仍缺',commonfront,commonrules+f'；Interact在{rules}:{line(rules,"Interact(")}'),
'event-enemy':('runtime event-enemies；03只接K1，04仍缺15組普通計數專用群組+1組野外群組',commonfront,commonrules+f'；IsK1Step:{line(rules,"IsK1Step")}、EventEnemyKilled:{line(rules,"EventEnemyKilled")}'),
'quest-battle':('runtime quest-battle；won結果已修，battle-enter路由/入口場景/部分內容未接',commonfront,commonrules+'；QuestHost.cs:98結果與:104 unknown-op路徑'),
'instance-duty':('runtime instance-duty；聊天指令進副本不代表任務搜尋器/故事鏈cap已完成',commonfront,commonrules+'；OriginalFront/Program.cs:2066 DutyWorldEnter'),
'data':('合成聚合名；歷史56拆3類，另7筆attune雙端cap未對齊',f'{front}:358/386；attune的aetheryte-op流程已存在',f'{rules}:{line(rules,"attune-first")}已有attune-first；缺口不能等同整套未實作'),
'kill-binding':('合成資料缺口；BNpcBase不能猜BNpcName，37任務仍有多重缺口',f'{front}:365只載合格清單；沒有kill-binding cap',f'{builder}:241前後拒絕無名稱/計數器；規則按名稱/配置讀值'),
'kill-k2':('合成語意缺口；同seq不證明先殺後談；28項仍OPEN',f'{front}:365沒有kill-k2 cap',f'{rules}:{line(rules,"K2")}、{builder}:244–247只允許已證明的K1'),
'emote':('runtime emote；需確認前端送ENpcBase而非規則角色ID，維持後段',commonfront,commonrules+'；QuestHost已有emote handler但ID語義要對齊'),
'event-npc':('runtime event-npc；兩筆位置有資料不代表前端已生成/可交談',commonfront,commonrules+'；事件NPC配置與可見窗口另驗')}
md=['|能力|擋住幾個：舊／基準模型|只缺此項／同缺別項|聚合反事實順序|修完後三城連續長度：烏／格／利|','|---|---:|---:|---:|---|',f'|cutscene|62／0|0／0|已由02/E26處理|{cells(d["baseline"]["cities"])}|']
for step in d['greedy']:
 c=counts[step['token']];md.append(f'|{step["token"]}|{c["historical_blocked"]}／{c["baseline_blocked"]}|{c["only_this"]}／{c["multiple"]}|{step["order"]}|{cells(step["cities"])}|')
md+=['','結論：固定基準改採Claude已提交的 `5235e88c02f0f0576cc5b366dd34287ec1b456c6`（E26，含takeover01–03與四項審查修正）。上表是「所有同類缺口真的補齊」的反事實上界（INFERRED），不是只加能力常數、不是新可玩清單，更不是實機成果。下一層建議05只做可切出的 `attune-align`，不啟動整包data修復。此輪停在第一部分完整交付，未開始05或20B–D/21。','', '## 基準、口徑與與舊模型差異','', '任務12的固定口徑521任務：主線298、職業183、其他40；含ARR後續任務，不把這個範圍冒充僅最初上市2.0。187是E26實際清單列項。當前雙端served set為guild-join、scene-zone-move、hand-over、cutscene；187列中只有170筆通過這一道cap過濾，17筆仍held。這個170也未檢查等級/前置/陣營，不稱為可接或可玩數。','', '舊模型925374a加01–03在記憶體重建的187列項、cap170、三城基準與greedy數字，與5235e88直接讀取結果一致；source line/hash已換新基準。四項E26規則修正不因此被宣稱行為完全相同。before差異摘要見evidence.json；未讀共用目錄未提交的程式作基準。','', '舊任務12只對未列項補missing，漏了部分R0保留任務的實際cap。補上runtime定義後：eobj137→144、quest-battle91→99、emote9→10、data56→63；新增data七筆是65621/65644/65659/65660/66104/66105/66106的attune gate。其餘表中「舊／基準模型」可逐ID在roadmap.json counts/input_graph查核。data56原集合獨立分類，不把新增七筆混進56。','', 'attune不是coverage與runtime的同義映射錯誤：definitions與playable都寫attune；產生器155行從attune-aetheryte加attune；前端358/386與規則93/104確實缺這項。另一方面ClientQuests.Talk已有attune-first/attune-aetheryte，前端也有aetheryte-op attune流程，故不把它說成整套尚未實作。精確應共鳴哪個aetheryte仍有既有INFERRED政策，未在此輪改寫。','', '連續長度：依ScenarioTree的city route逐站走，六組alternativeGroups只算一站；八起始職業分別選定。只在前一站可完成後才往下一站，任何未知前置為false；any要至少一個實際已完成的候選，循環無免費起點。非主線的支援前置可沿同規則求閉包，但不加進主線長度；不把任意全域reachable加總代替連續prefix。軍團變體每次只走一支，依實際Previous約束保持連續；未額外模擬角色軍團選擇及等級/裝備/職業條件，屬條件式上界。hand-over要OF_QUEST_ALLOW_HANDOVER=1；預設關閉時另有阻礙。','', '三城181/182/183服務、合法轉場與實機驗收由Claude處理，本任務不重做。這裡的1/1/0只表示假定起始區前提滿足後的靜態任務cap/prefix；不能宣稱用戶端實際已完成那一個。','', '## 八個起始職業：基準與原子05預估','', '|城市／起始職業|基準連續長度|卡住的下一任務|只做attune-align後長度|','|---|---:|---|---:|']
for city in citykeys:
 after={x['start_class']:x for x in d['next_atomic_05']['cities'][city]['branches']}
 for b in d['baseline']['cities'][city]['branches']:
  wall='；'.join(f"{q['id']} {q['name']}：{','.join(q['missing']) or '前置/清單'}" for q in b['next']['quests']) if b['next'] else '全線模型通過';md.append(f'|{d["baseline"]["cities"][city]["city"]} {b["start_class"]}|{b["length"]}|{wall}|{after[b["start_class"]]["length"]}|')
md+=['', '原子05預估：只同步兩邊attune常數與既有流程的必要檢查，cap候選170→177，三城prefix1/1/0→3/4/0；仍需獨立副本Quests/Python檢查、四組戰鬥SHA與Claude實機，這輪都沒跑。它和聚合data第一步的即時prefix增益相同，但不代表其餘56筆data已修。ACN65645是deliver-item target8未配置，並非attune；利姆薩還卡65643場景順序。','', '## 雙端閘門與單項／多項阻礙','', '|能力|實際性質／缺口|前端檔案與行號|規則端／產生器檔案與行號|','|---|---|---|---|']
for token in ['cutscene',*['scene-order','eobj','event-enemy','quest-battle','instance-duty','data','kill-binding','kill-k2','emote','event-npc']]:
 vals=gates[token];md.append('|'+token+'|'+'|'.join(vals)+'|')
md+=['', '只有實際runtime cap需要兩邊常數同批調整；scene-order/data/kill-binding/kill-k2是報告用分類，沒有同名開關。cap一致只是必要條件，還須規則、資料、playable產生與前端路由同時完整。各token的only_this/multiple與完整ID清單在JSON，單項與多項相加等於該token基準阻擋數；任務可跨多列重複。','', '## Greedy逐層卡點（全部是修復完成的反事實）','', '每步挑三城最短prefix之和增加最多者，再比最長prefix之和。全部相同時依固定tie-break，scene-order優先以處理利姆薩65643；零增益步驟不刪。此次十步都帶正增益，但這不影響保留零增益的算法。所有候選分數逐步保留JSON，不能把後段大增益當成可跳過前置直接獲得。','', '|順序／解決類別|三城長度|三城最短總增量|烏爾達哈末端→下一卡點|格里達尼亞末端→下一卡點|利姆薩末端→下一卡點|','|---|---|---:|---|---|---|']
def wallcell(v):
 b=v['branches'][0];last=', '.join(str(q['id'])+' '+q['name'] for q in b['last_completed']) or '起點前'
 if b['next'] is None:return last+' → 本範圍模型走完'
 w=b['next']['quests'][0];why=','.join(w['missing'])
 if not w['prerequisites_met']:why+='；前置'+','.join(map(str,w['unmet_requires']))
 return last+' → '+str(w['id'])+' '+w['name']+' ['+why+']'
for s in d['greedy']:md.append(f'|{s["order"]} {s["token"]}|{cells(s["cities"])}|{s["gain_sum_city_min"]}|'+ '|'.join(wallcell(s['cities'][c]) for c in citykeys)+'|')
md+=['', f'仍有{len(d["unknown_prerequisites"])}組未知前置，列於JSON；它們從未被默認完成。上界全線242/241/241只限city route當中的已知主線站，不能外推全部521任務或完整世界。實際起始職業與替代路徑的末端都在branches欄，表內以每城首個起始分支作精簡例子。','', '## 只改能力常數會怎樣','', '|類別|現有187清單中新增通過cap過濾|三城prefix|','|---|---:|---|']
for x in d['constants_only']:md.append(f'|{x["token"]}{"（無同名cap）" if x["runtime_cap"] is None else " → "+x["runtime_cap"]}|{x["newly_admitted_by_constant_only"]}|{cells(x["cities"])}|')
md+=['', '只開eobj/quest-battle/emote常數雖會讓少數既有R0列項通過這一道cap過濾，三城開頭仍不前進，而且可能把不完整內容放出；這不是建議套用。data沒有常數可開；新增任務還要重新產生清單與正確資料。','', '## 2.0主線依序要求的副本與討伐戰','', '依298個MSQ的instances欄位及ScenarioTree順序去重，共23個CFC；同一CFC在後段再次要求保留所有Quest ID。下表三城位置採折疊互斥變體後的首次站號，不等同角色現在可到達。','', '|CFC／副本|首次要求任務|三城站號：烏／格／利|現有資料|任務5技能涵蓋|','|---|---|---|---|']
for x in d['duties']:
 first=x['quests'][0];pos=' / '.join(str(x['first_city_stages'][c] or '不在此路') for c in citykeys)
 if x['data_index_present']:
  p=x['pack10'];covered=f"名稱{len(p['covered_name_ids'])}/{p['distinct_placement_names']}；Name+Base {len(p['covered_name_base_pairs'])}/{p['distinct_name_base_pairs']}；首領名稱{len(p['boss_covered'])}/{p['boss_names']}";available=f"cfc-{x['cfc']}.json：{x['data_counts']['monsterGroups']}群／{x['data_counts']['bosses']}王"
 else:covered='無已驗配置可join，OPEN';available='無此CFC的現成duties資料檔'
 md.append(f'|{x["cfc"]} {x["name"]}|{first["id"]} {first["name"]}|{pos}|{available}|{covered}|')
md+=['', '專案已有五份資料檔（4、2、3、56、66），不能說沙斯塔夏之外完全沒有資料；23個MSQ要求中已有資料的是這五份。只有4有director-4與既有實機報告，不能把其餘四份資料視為已進場/通關。塔姆・塔拉與銅鈴銅山缺專屬boss技能，伊弗利特的現成配置在pack10沒有技能命中；善王有資料但怪物組為0，需進一步做場景/配置。','', 'Name+Base涵蓋逐組沿MonsterSkillTable.Attacks的bases限制比對；這只證明資料表可提供至少一列技能，不能證明已套在runtime placement、排程/傷害或首領機制完整。缺表仍可能走一般auto fallback，不能把它當原版專屬AI。沙斯塔夏有4份timeline提案；其他副本沒有任務5專屬timeline。所有傷害比例/排程仍是INFERRED，資料版次/配置綁定與完整進出通關由後續層各別驗。','', '## 歷史data56逐類處理','', '|類別|數量|補法與邊界|','|---|---:|---|','|缺欄位|11|目標/配置、UI8計數、戰鬥入口等逐筆核對；不能用猜值補。|','|能力還沒對應|42|40筆解鎖旁支被產生器scope政策拒絕，另2筆use-action未映射；軍團/位置等可同時還缺。先決定政策與實作，再重產資料。|','|缺定義|3|66053、66280、66282沒有normalized definition；raw內容存在不等於QuestCatalog已有可用步驟。|']
md+=['', '上面按主因互斥分組共56，secondary缺口仍逐列保存，不把42筆全說成缺原始資料。額外七筆attune-gate在56之外，作為05候選單獨處理。','', '|任務|分類|原始data原因／未映射cap|','|---|---|---|']
for x in d['historical_data56']['quests']:
 why='；'.join(x['data_origin_reasons']) or ('缺normalized definition' if x['definition_missing'] else '未映射 '+','.join(x['unmapped_caps']));why=why.replace('|','／');md.append(f'|{x["id"]} {x["name"]}|{x["category"]}|{why}|')
md+=['', '## 交付邊界與重跑','', '本部分沒有修補檔、建置、套件測試或新遊戲場次。原生/程式欄值與行號是MEASURED-static；三城prefix、排序、補法是INFERRED；場景旗標、物件觸發、K2信用與實際副本流程保持OPEN。','', '重跑：既有venv `python -B work/codex/arr-base/calculate-roadmap.py`，再執行 `render-roadmap.py`；兩者只寫本任務目錄。固定讀5235e88的Git blob，不切分支或讀dirty main。要重現舊模型可加 `--base 925374a --with-takeover --output roadmap-before-925374a.json`；只在記憶體核對01–03的每個context，非磁碟套用驗證，不取代20A的CRLF/BOM實走。','', '下一個完整邊界：05 attune-align 的spec/雙端修補/獨立副本檢查/四組SHA/live-checklist，完成後再重算；本輪不開始。scene-order65643保持下一個高優先證據項，不能把order-dp直接當正確場景順序。20B–D與21待做；main已出現5235e88，20E改由主代理對該基準審核既有修補，本部分沒有做E。']
(O/'roadmap.md').write_text('\n'.join(md)+'\n',encoding='utf-8')
# Compact comparison validates numeric model identity while allowing E26 source and line changes.
numeric=lambda x:{'baseline_listed':x['baseline']['listed'],'cap_gate_allowed':x['baseline']['cap_gate_allowed'],'baseline_cities':{c:[v['min'],v['max']] for c,v in x['baseline']['cities'].items()},'counts':[(v['token'],v['baseline_blocked'],v['only_this'],v['multiple']) for v in x['counts']],'greedy':[(v['token'],v['gain_sum_city_min'],{c:[z['min'],z['max']] for c,z in v['cities'].items()}) for v in x['greedy']],'data56_counts':x['historical_data56']['counts']}
assert numeric(d)==numeric(before)
fixture=[{'requires':[]},{'requires':[1,99],'previous_join':'any'},{'requires':[1,99],'previous_join':'all'},{'requires':[99]}]
def met(q,got):return not q['requires'] or (any(x in got for x in q['requires']) if q.get('previous_join','all')=='any' else all(x in got for x in q['requires']))
assert met(fixture[0],set()) and met(fixture[1],{1}) and not met(fixture[2],{1}) and not met(fixture[3],set())
assert sum(d['historical_data56']['counts'].values())==56 and len(d['baseline']['extra_semantic_data_ids'])==7
assert all(x['only_this']+x['multiple']==x['baseline_blocked'] for x in d['counts'])
assert d['baseline']['listed']==187 and d['baseline']['cap_gate_allowed']==170
snapshot={'classification':'MEASURED-static source values + INFERRED route arithmetic; no runtime tests','base':d['base_full'],'before_base':'925374a + takeover01–03 RAM projection','before_model_sha256':hashlib.sha256((O/'roadmap-before-925374a.json').read_bytes()).hexdigest(),'numeric_projection_equal':True,'after':numeric(d),'next_atomic_05':{'token':'attune-align','scope_ids':d['next_atomic_05']['scope_ids'],'cap_gate_candidates_after':177,'cities':{c:[v['min'],v['max']] for c,v in d['next_atomic_05']['cities'].items()}},'source_fingerprints':d['source_fingerprints'],'checks':['521=298+183+40','187 listed;170 cap-only allowed','each only_this+multiple=blocked','data56=11+42+3 plus7 distinctattune','unknown false and any needs true prerequisite','old vsE26 numeric model equal'],'excluded':'no state, builds, suites, listeners, game, external network, installs or main writes'}
(O/'evidence.json').write_text(json.dumps(snapshot,ensure_ascii=False,indent=2),encoding='utf-8')
readme=['結論：只完成任務22第一部分路線圖，基準5235e88。所有長度是條件式靜態模型，尚無05實作或本輪實機驗證。','', '|層|能力／產出|修補檔與基準|驗證|三城連續長度|等實機／下一步|','|---|---|---|---|---|---|','|既有01–03／E26|won、cutscene、K1接線|Claude已提交5235e88；不再重套|本輪只讀Git/已交付證據，沒有重跑套件|模型1/1/0|181–183與轉場由Claude|','|22第一部分|完整roadmap/json與腳本|沒有新主程式修補；固定5235e88|靜態來源hash、any/unknown與計數一致性；不等於runtime|基準1/1/0；反事實詳roadmap|下一步05|','|05（未開始）|attune-align：既有流程與雙端cap對齊|待做；禁止用data大開關|待獨立副本Quests/Python/四組戰鬥SHA|預估3/4/0|實際aetheryte與交談/回報由Claude驗|','|後續（未開始）|scene-order65643及其餘atomic修補|待證明資料與封包欄位|待做|不得採上界為完成數|20B–D/21待做；20E由root另辦|','', '主表見roadmap.md；roadmap.json含521節點、三城折疊站、八起始分支、每步候選greedy分數、每個卡點、23CFC、data56、source行號/hash。evidence.json是小型可審核摘要。','', '重跑兩支腳本只讀固定Git與自有patch，寫本目錄，不切分支、不套主程式。大型參考、遊戲、state均未讀取；沒有需要連接埠、視窗或實機的操作。']
(O/'README.md').write_text('\n'.join(readme)+'\n',encoding='utf-8')
(O/'STATUS.md').write_text('結論：任務22第一部分路線圖完成，待主代理審核提交；停止在完整交付邊界。\n基準：Claude已提交5235e88；不再重套01–03。與925374a+01–03模型數字一致。\n產出：roadmap.md/json、evidence.json、README、calculate-roadmap.py、render-roadmap.py。\n已核：187列項/170cap候選、八職業三城prefix1/1/0、greedy上界、data56分類11/42/3+額外7attune、23CFC與五份現成資料/pack10精確Base過濾。\n下一步：05 attune-align原子層，預估3/4/0；未開始05、20B–D或21。20E已可用5235e88，由root另辦。\n限制：只寫本目錄；無state/遊戲/主線建置或測試、監聽、視窗、外連。實機與181–183轉場仍交Claude。\n',encoding='utf-8')
print(json.dumps({'base':d['base_full'],'roadmap_md_bytes':(O/'roadmap.md').stat().st_size,'data56':d['historical_data56']['counts'],'model_equal_before':True,'next':'05 attune-align not started'},ensure_ascii=True))
