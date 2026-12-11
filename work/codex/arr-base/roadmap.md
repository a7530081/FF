|能力|擋住幾個：舊／基準模型|只缺此項／同缺別項|聚合反事實順序|修完後三城連續長度：烏／格／利|
|---|---:|---:|---:|---|
|cutscene|62／0|0／0|已由02/E26處理|1 / 1 / 0|
|data|56／63|18／45|1|3 / 4 / 0|
|scene-order|208／208|22／186|2|4 / 4 / 4|
|quest-battle|91／99|5／94|3|7 / 4 / 4|
|eobj|137／144|6／138|4|7 / 14 / 6|
|event-enemy|127／127|35／92|5|7 / 24 / 6|
|kill-binding|37／37|0／37|6|25 / 24 / 6|
|instance-duty|62／62|10／52|7|32 / 31 / 6|
|kill-k2|28／28|0／28|8|47 / 46 / 6|
|emote|9／10|1／9|9|103 / 102 / 102|
|event-npc|2／2|0／2|10|242 / 241 / 241|

結論：固定基準改採Claude已提交的 `5235e88c02f0f0576cc5b366dd34287ec1b456c6`（E26，含takeover01–03與四項審查修正）。上表是「所有同類缺口真的補齊」的反事實上界（INFERRED），不是只加能力常數、不是新可玩清單，更不是實機成果。下一層建議05只做可切出的 `attune-align`，不啟動整包data修復。此輪停在第一部分完整交付，未開始05或20B–D/21。

## 基準、口徑與與舊模型差異

任務12的固定口徑521任務：主線298、職業183、其他40；含ARR後續任務，不把這個範圍冒充僅最初上市2.0。187是E26實際清單列項。當前雙端served set為guild-join、scene-zone-move、hand-over、cutscene；187列中只有170筆通過這一道cap過濾，17筆仍held。這個170也未檢查等級/前置/陣營，不稱為可接或可玩數。

舊模型925374a加01–03在記憶體重建的187列項、cap170、三城基準與greedy數字，與5235e88直接讀取結果一致；source line/hash已換新基準。四項E26規則修正不因此被宣稱行為完全相同。before差異摘要見evidence.json；未讀共用目錄未提交的程式作基準。

舊任務12只對未列項補missing，漏了部分R0保留任務的實際cap。補上runtime定義後：eobj137→144、quest-battle91→99、emote9→10、data56→63；新增data七筆是65621/65644/65659/65660/66104/66105/66106的attune gate。其餘表中「舊／基準模型」可逐ID在roadmap.json counts/input_graph查核。data56原集合獨立分類，不把新增七筆混進56。

attune不是coverage與runtime的同義映射錯誤：definitions與playable都寫attune；產生器155行從attune-aetheryte加attune；前端358/386與規則93/104確實缺這項。另一方面ClientQuests.Talk已有attune-first/attune-aetheryte，前端也有aetheryte-op attune流程，故不把它說成整套尚未實作。精確應共鳴哪個aetheryte仍有既有INFERRED政策，未在此輪改寫。

連續長度：依ScenarioTree的city route逐站走，六組alternativeGroups只算一站；八起始職業分別選定。只在前一站可完成後才往下一站，任何未知前置為false；any要至少一個實際已完成的候選，循環無免費起點。非主線的支援前置可沿同規則求閉包，但不加進主線長度；不把任意全域reachable加總代替連續prefix。軍團變體每次只走一支，依實際Previous約束保持連續；未額外模擬角色軍團選擇及等級/裝備/職業條件，屬條件式上界。hand-over要OF_QUEST_ALLOW_HANDOVER=1；預設關閉時另有阻礙。

三城181/182/183服務、合法轉場與實機驗收由Claude處理，本任務不重做。這裡的1/1/0只表示假定起始區前提滿足後的靜態任務cap/prefix；不能宣稱用戶端實際已完成那一個。

## 八個起始職業：基準與原子05預估

|城市／起始職業|基準連續長度|卡住的下一任務|只做attune-align後長度|
|---|---:|---|---:|
|烏爾達哈 GLA|1|66104 冒險者入門：data|3|
|烏爾達哈 PGL|1|66105 冒險者入門：data|3|
|烏爾達哈 THM|1|66106 冒險者入門：data|3|
|格里達尼亞 LNC|1|65621 冒險者入門：data|4|
|格里達尼亞 ARC|1|65659 冒險者入門：data|4|
|格里達尼亞 CNJ|1|65660 冒險者入門：data|4|
|利姆薩・羅敏薩 MRD|0|65643 歡迎來到海洋之都：scene-order|0|
|利姆薩・羅敏薩 ACN|0|65643 歡迎來到海洋之都：scene-order|0|

原子05預估：只同步兩邊attune常數與既有流程的必要檢查，cap候選170→177，三城prefix1/1/0→3/4/0；仍需獨立副本Quests/Python檢查、四組戰鬥SHA與Claude實機，這輪都沒跑。它和聚合data第一步的即時prefix增益相同，但不代表其餘56筆data已修。ACN65645是deliver-item target8未配置，並非attune；利姆薩還卡65643場景順序。

## 雙端閘門與單項／多項阻礙

|能力|實際性質／缺口|前端檔案與行號|規則端／產生器檔案與行號|
|---|---|---|---|
|cutscene|已在02/E26開啟，仍需場景旗標/畫面驗收|work/original-client-run/event_flow.py:386（cap清單:358）|src/Reimagined.Runs/ClientQuests.cs:104（cap清單:93）|
|scene-order|合成缺口名，沒有同名runtime cap；須證明順序，不能加常數放行|work/original-client-run/event_flow.py:365消費已產生play plan；信心閘門在work/e25d/tools/build_playable_e25d.py:180附近|src/Reimagined.Runs/ClientQuests.cs:100只看已載清單/能力/前置；順序可信度由產生器擋|
|eobj|runtime eobj-interact；規則Interact已有，前端任務物件路由/讀條/到達仍缺|work/original-client-run/event_flow.py:386（cap清單:358）|src/Reimagined.Runs/ClientQuests.cs:104（cap清單:93）；Interact在src/Reimagined.Runs/ClientQuests.cs:308|
|event-enemy|runtime event-enemies；03只接K1，04仍缺15組普通計數專用群組+1組野外群組|work/original-client-run/event_flow.py:386（cap清單:358）|src/Reimagined.Runs/ClientQuests.cs:104（cap清單:93）；IsK1Step:414、EventEnemyKilled:433|
|quest-battle|runtime quest-battle；won結果已修，battle-enter路由/入口場景/部分內容未接|work/original-client-run/event_flow.py:386（cap清單:358）|src/Reimagined.Runs/ClientQuests.cs:104（cap清單:93）；QuestHost.cs:98結果與:104 unknown-op路徑|
|instance-duty|runtime instance-duty；聊天指令進副本不代表任務搜尋器/故事鏈cap已完成|work/original-client-run/event_flow.py:386（cap清單:358）|src/Reimagined.Runs/ClientQuests.cs:104（cap清單:93）；OriginalFront/Program.cs:2066 DutyWorldEnter|
|data|合成聚合名；歷史56拆3類，另7筆attune雙端cap未對齊|work/original-client-run/event_flow.py:358/386；attune的aetheryte-op流程已存在|src/Reimagined.Runs/ClientQuests.cs:454已有attune-first；缺口不能等同整套未實作|
|kill-binding|合成資料缺口；BNpcBase不能猜BNpcName，37任務仍有多重缺口|work/original-client-run/event_flow.py:365只載合格清單；沒有kill-binding cap|work/e25d/tools/build_playable_e25d.py:241前後拒絕無名稱/計數器；規則按名稱/配置讀值|
|kill-k2|合成語意缺口；同seq不證明先殺後談；28項仍OPEN|work/original-client-run/event_flow.py:365沒有kill-k2 cap|src/Reimagined.Runs/ClientQuests.cs:412、work/e25d/tools/build_playable_e25d.py:244–247只允許已證明的K1|
|emote|runtime emote；需確認前端送ENpcBase而非規則角色ID，維持後段|work/original-client-run/event_flow.py:386（cap清單:358）|src/Reimagined.Runs/ClientQuests.cs:104（cap清單:93）；QuestHost已有emote handler但ID語義要對齊|
|event-npc|runtime event-npc；兩筆位置有資料不代表前端已生成/可交談|work/original-client-run/event_flow.py:386（cap清單:358）|src/Reimagined.Runs/ClientQuests.cs:104（cap清單:93）；事件NPC配置與可見窗口另驗|

只有實際runtime cap需要兩邊常數同批調整；scene-order/data/kill-binding/kill-k2是報告用分類，沒有同名開關。cap一致只是必要條件，還須規則、資料、playable產生與前端路由同時完整。各token的only_this/multiple與完整ID清單在JSON，單項與多項相加等於該token基準阻擋數；任務可跨多列重複。

## Greedy逐層卡點（全部是修復完成的反事實）

每步挑三城最短prefix之和增加最多者，再比最長prefix之和。全部相同時依固定tie-break，scene-order優先以處理利姆薩65643；零增益步驟不刪。此次十步都帶正增益，但這不影響保留零增益的算法。所有候選分數逐步保留JSON，不能把後段大增益當成可跳過前置直接獲得。

|順序／解決類別|三城長度|三城最短總增量|烏爾達哈末端→下一卡點|格里達尼亞末端→下一卡點|利姆薩末端→下一卡點|
|---|---|---:|---|---|---|
|1 data|3 / 4 / 0|5|66131 前往烏爾達哈調車庫 → 66207 美味的慰勞品 [scene-order]|65737 傭兵之道 → 65981 追蹤可疑者 [eobj,quest-battle,scene-order]|起點前 → 65643 歡迎來到海洋之都 [scene-order]|
|2 scene-order|4 / 4 / 4|5|66207 美味的慰勞品 → 66086 大霸王樹下 [quest-battle]|65737 傭兵之道 → 65981 追蹤可疑者 [eobj,quest-battle]|65999 猛者的風度 → 66079 海詞石窟的潛伏者 [eobj,quest-battle]|
|3 quest-battle|7 / 4 / 4|3|69388 備戰 → 65843 礦石狂 [event-enemy,kill-binding]|65737 傭兵之道 → 65981 追蹤可疑者 [eobj]|65999 猛者的風度 → 66079 海詞石窟的潛伏者 [eobj]|
|4 eobj|7 / 14 / 6|12|69388 備戰 → 65843 礦石狂 [event-enemy,kill-binding]|65916 傳閱傳令信 → 65917 調查飛行的魔物 [event-enemy]|66001 海盜登陸 → 66002 倒賣的疑惑 [emote,event-enemy,kill-k2]|
|5 event-enemy|7 / 24 / 6|10|69388 備戰 → 65843 礦石狂 [kill-binding]|66210 海都的工作 → 65781 挑戰沙斯塔夏之人 [instance-duty]|66001 海盜登陸 → 66002 倒賣的疑惑 [emote,kill-k2]|
|6 kill-binding|25 / 24 / 6|18|66209 海都的工作 → 65781 挑戰沙斯塔夏之人 [instance-duty]|66210 海都的工作 → 65781 挑戰沙斯塔夏之人 [instance-duty]|66001 海盜登陸 → 66002 倒賣的疑惑 [emote,kill-k2]|
|7 instance-duty|32 / 31 / 6|14|66046 前往枯骨營地 → 66154 背後的同謀 [kill-k2]|66046 前往枯骨營地 → 66154 背後的同謀 [kill-k2]|66001 海盜登陸 → 66002 倒賣的疑惑 [emote,kill-k2]|
|8 kill-k2|47 / 46 / 6|30|66246 誘人的特產 → 66251 初次接觸 [emote]|66246 誘人的特產 → 66251 初次接觸 [emote]|66001 海盜登陸 → 66002 倒賣的疑惑 [emote]|
|9 emote|103 / 102 / 102|208|66386 人的命運，酒的命運 → 66391 永遠的海雄旅團 [event-npc]|66386 人的命運，酒的命運 → 66391 永遠的海雄旅團 [event-npc]|66386 人的命運，酒的命運 → 66391 永遠的海雄旅團 [event-npc]|
|10 event-npc|242 / 241 / 241|417|65964 希望的燈火 → 本範圍模型走完|65964 希望的燈火 → 本範圍模型走完|65964 希望的燈火 → 本範圍模型走完|

仍有19組未知前置，列於JSON；它們從未被默認完成。上界全線242/241/241只限city route當中的已知主線站，不能外推全部521任務或完整世界。實際起始職業與替代路徑的末端都在branches欄，表內以每城首個起始分支作精簡例子。

## 只改能力常數會怎樣

|類別|現有187清單中新增通過cap過濾|三城prefix|
|---|---:|---|
|scene-order（無同名cap）|0|1 / 1 / 0|
|eobj → eobj-interact|1|1 / 1 / 0|
|event-enemy → event-enemies|0|1 / 1 / 0|
|quest-battle → quest-battle|2|1 / 1 / 0|
|instance-duty → instance-duty|0|1 / 1 / 0|
|data（無同名cap）|0|1 / 1 / 0|
|kill-binding（無同名cap）|0|1 / 1 / 0|
|kill-k2（無同名cap）|0|1 / 1 / 0|
|emote → emote|1|1 / 1 / 0|
|event-npc → event-npc|0|1 / 1 / 0|

只開eobj/quest-battle/emote常數雖會讓少數既有R0列項通過這一道cap過濾，三城開頭仍不前進，而且可能把不完整內容放出；這不是建議套用。data沒有常數可開；新增任務還要重新產生清單與正確資料。

## 2.0主線依序要求的副本與討伐戰

依298個MSQ的instances欄位及ScenarioTree順序去重，共23個CFC；同一CFC在後段再次要求保留所有Quest ID。下表三城位置採折疊互斥變體後的首次站號，不等同角色現在可到達。

|CFC／副本|首次要求任務|三城站號：烏／格／利|現有資料|任務5技能涵蓋|
|---|---|---|---|
|4 天然要害沙斯塔夏溶洞|65781 挑戰沙斯塔夏之人|26 / 25 / 25|cfc-4.json：36群／3王|名稱8/15；Name+Base 9/36；首領名稱3/3|
|2 地下靈殿塔姆・塔拉墓園|66213 在塔姆塔拉的深處|28 / 27 / 27|cfc-2.json：17群／4王|名稱1/15；Name+Base 1/17；首領名稱0/4|
|3 封鎖坑道銅鈴銅山|66196 消失在銅鈴中的夢|30 / 29 / 29|cfc-3.json：22群／3王|名稱1/19；Name+Base 1/22；首領名稱0/3|
|56 伊弗利特討伐戰|65879 凶猛火神伊弗利特|40 / 39 / 39|cfc-56.json：3群／1王|名稱0/2；Name+Base 0/3；首領名稱0/1|
|1 監獄廢墟托托・拉克千獄|66050 千獄深處的響聲|60 / 59 / 59|無此CFC的現成duties資料檔|無已驗配置可join，OPEN|
|6 名門府邸靜語莊園|66337 達爾坦庫爾家的悲劇|85 / 84 / 84|無此CFC的現成duties資料檔|無已驗配置可join，OPEN|
|8 休養勝地布雷福洛克斯野營地|66368 布雷福洛克斯的乳酪|96 / 95 / 95|無此CFC的現成duties資料檔|無已驗配置可join，OPEN|
|57 泰坦討伐戰|66393 憤怒土神泰坦|106 / 105 / 105|無此CFC的現成duties資料檔|無已驗配置可join，OPEN|
|11 對龍城塞石衛塔|66488 石衛塔霸主|130 / 129 / 129|無此CFC的現成duties資料檔|無已驗配置可join，OPEN|
|58 迦樓羅討伐戰|66055 暴虐風神迦樓羅|142 / 141 / 141|無此CFC的現成duties資料檔|無已驗配置可join，OPEN|
|15 神兵要塞帝國南方堡|69409 南方堡死戰|161 / 160 / 160|無此CFC的現成duties資料檔|無已驗配置可join，OPEN|
|16 最終決戰天幕魔導城|70058 超越幻想，究極武器|162 / 161 / 161|無此CFC的現成duties資料檔|無已驗配置可join，OPEN|
|830 究極武器破壞作戰|70058 超越幻想，究極武器|162 / 161 / 161|無此CFC的現成duties資料檔|無已驗配置可join，OPEN|
|66 善王莫古爾・莫古XII世殲滅戰|66726 大逆不道|169 / 168 / 168|cfc-66.json：0群／1王|名稱0/0；Name+Base 0/0；首領名稱0/0|
|72 真 利維坦殲滅戰|66897 決戰利姆薩・羅敏薩|184 / 183 / 183|無此CFC的現成duties資料檔|無已驗配置可join，OPEN|
|77 真 拉姆殲滅戰|69421 制裁之雷|194 / 193 / 193|無此CFC的現成duties資料檔|無已驗配置可join，OPEN|
|27 凜冽洞天披雪大冰壁|65611 別有洞天|208 / 207 / 207|無此CFC的現成duties資料檔|無已驗配置可join，OPEN|
|79 真 濕婆殲滅戰|65620 冷若霜雪的冰神濕婆|214 / 213 / 213|無此CFC的現成duties資料檔|無已驗配置可join，OPEN|
|59 真 伊弗利特殲滅戰|65899 艾奧傑亞的支柱|219 / 218 / 218|無此CFC的現成duties資料檔|無已驗配置可join，OPEN|
|60 真 泰坦殲滅戰|65899 艾奧傑亞的支柱|219 / 218 / 218|無此CFC的現成duties資料檔|無已驗配置可join，OPEN|
|61 真 迦樓羅殲滅戰|65899 艾奧傑亞的支柱|219 / 218 / 218|無此CFC的現成duties資料檔|無已驗配置可join，OPEN|
|32 幻龍殘骸密約之塔|65902 前往密約之塔|222 / 221 / 221|無此CFC的現成duties資料檔|無已驗配置可join，OPEN|
|84 那布里亞勒斯討伐戰|65905 迎戰尊嚴王|225 / 224 / 224|無此CFC的現成duties資料檔|無已驗配置可join，OPEN|

專案已有五份資料檔（4、2、3、56、66），不能說沙斯塔夏之外完全沒有資料；23個MSQ要求中已有資料的是這五份。只有4有director-4與既有實機報告，不能把其餘四份資料視為已進場/通關。塔姆・塔拉與銅鈴銅山缺專屬boss技能，伊弗利特的現成配置在pack10沒有技能命中；善王有資料但怪物組為0，需進一步做場景/配置。

Name+Base涵蓋逐組沿MonsterSkillTable.Attacks的bases限制比對；這只證明資料表可提供至少一列技能，不能證明已套在runtime placement、排程/傷害或首領機制完整。缺表仍可能走一般auto fallback，不能把它當原版專屬AI。沙斯塔夏有4份timeline提案；其他副本沒有任務5專屬timeline。所有傷害比例/排程仍是INFERRED，資料版次/配置綁定與完整進出通關由後續層各別驗。

## 歷史data56逐類處理

|類別|數量|補法與邊界|
|---|---:|---|
|缺欄位|11|目標/配置、UI8計數、戰鬥入口等逐筆核對；不能用猜值補。|
|能力還沒對應|42|40筆解鎖旁支被產生器scope政策拒絕，另2筆use-action未映射；軍團/位置等可同時還缺。先決定政策與實作，再重產資料。|
|缺定義|3|66053、66280、66282沒有normalized definition；raw內容存在不等於QuestCatalog已有可用步驟。|

上面按主因互斥分組共56，secondary缺口仍逐列保存，不把42筆全說成缺原始資料。額外七筆attune-gate在56之外，作為05候選單獨處理。

|任務|分類|原始data原因／未映射cap|
|---|---|---|
|65592 命運的長槍|缺欄位|quest battle 55: no entry interaction aligned|
|65612 毫無迷惘的眼瞳|缺欄位|quest battle 3: no entry interaction aligned|
|65630 禍起沙斯塔夏|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:dungeon-unlock'])|
|65632 聖堂中的陷阱|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:dungeon-unlock'])|
|65645 冒險者入門|缺欄位|deliver-item target 8 not placed|
|65662 中飽私腹|能力還沒對應|quest battle 90: no entry interaction aligned|
|65682 消逝之星|能力還沒對應|未映射 use-action|
|65768 攻與守|缺欄位|receiver ENpc 2004932 (指定地點) is not in the placement files (territory 134)|
|65824 折斷長槍的劍光|缺欄位|kill counter var None not a UI8 nibble|
|65843 礦石狂|缺欄位|kill counter var None not a UI8 nibble|
|65886 狂猛之危|缺欄位|quest battle 40: no entry interaction aligned|
|65893 滴水之恩|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:dungeon-unlock'])|
|65894 挑戰未知的工匠|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:dungeon-unlock'])|
|65895 激情與夢想|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:dungeon-unlock'])|
|65896 慈母手中物|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:dungeon-unlock'])|
|65900 黑市交易|缺欄位|receiver has no placement|
|65966 古堡凶影|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:dungeon-unlock'])|
|65967 血染古神殿|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:dungeon-unlock'])|
|65975 勇氣的證明|缺欄位|quest battle 10: no entry interaction aligned|
|66053 陰雲籠罩|缺定義|缺normalized definition|
|66060 超越幻想，究極武器|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:dungeon-unlock'])；issuer has no placement；receiver has no placement|
|66103 拳聖|缺欄位|quest battle 34: no entry interaction aligned|
|66211 挑戰沙斯塔夏之人|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:dungeon-unlock'])；issuer has no placement；receiver has no placement|
|66233 日影地修練所的邀請|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:dungeon-unlock'])|
|66236 我的專屬陸行鳥（雙蛇黨）|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:mounts'])；grand company requirement|
|66237 我的專屬陸行鳥（黑渦團）|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:mounts'])；grand company requirement|
|66238 我的專屬陸行鳥（不滅隊）|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:mounts'])；grand company requirement|
|66280 蠻神拉姆|缺定義|缺normalized definition|
|66282 從森林歸來|缺定義|缺normalized definition|
|66300 埋在聖堂中的疑惑|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:dungeon-unlock'])|
|66406 古神殿的陰影|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:dungeon-unlock'])|
|66457 獻給親愛的戰友|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:dungeon-unlock'])|
|66515 調查澤梅爾要塞|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:dungeon-unlock'])|
|66550 黃金之谷|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:dungeon-unlock'])|
|66572 賢者行軍行動|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:mounts'])；issuer has no placement；receiver has no placement|
|66664 來自北方的協助請求（黑渦團）|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:dungeon-unlock'])；grand company requirement|
|66665 來自北方的協助請求（雙蛇黨）|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:dungeon-unlock'])；grand company requirement|
|66666 來自北方的協助請求（不滅隊）|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:dungeon-unlock'])；grand company requirement|
|66667 黃金谷掃蕩作戰（黑渦團）|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:dungeon-unlock'])；grand company requirement|
|66668 黃金谷掃蕩作戰（雙蛇黨）|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:dungeon-unlock'])；grand company requirement|
|66669 黃金谷掃蕩作戰（不滅隊）|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:dungeon-unlock'])；grand company requirement|
|66671 古堡惡靈|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:dungeon-unlock'])|
|66672 南方堡死戰|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:dungeon-unlock'])；issuer has no placement；receiver has no placement|
|66677 神秘地圖|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:dungeon-unlock'])|
|66718 埋沒聖堂的尋石之旅|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:dungeon-unlock'])；issuer has no placement；receiver has no placement|
|66744 魅惑航路的歌聲|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:dungeon-unlock'])|
|66751 食人莊園|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:dungeon-unlock'])；receiver ENpc 2003023 (莊園大門) is not in the placement files (territory 148)|
|66752 逝於銅鈴銅山|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:dungeon-unlock'])|
|66925 腐朽魔都|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:dungeon-unlock'])|
|66946 挑戰日影地修練所|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:dungeon-unlock'])|
|66947 再次陷入困境的盟友|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:dungeon-unlock'])|
|67060 靈殿昏暗的深處|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:dungeon-unlock'])|
|67061 夙願得償|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:dungeon-unlock'])|
|67062 霧過天晴破艦島|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:dungeon-unlock'])|
|67096 培育陸行鳥的秘訣|能力還沒對應|not an MSQ or class/job quest (groups ['unlock:mounts'])|
|70127 皇都伊修加爾德保衛戰|缺欄位|quest battle 5063: no entry interaction aligned|

## 交付邊界與重跑

本部分沒有修補檔、建置、套件測試或新遊戲場次。原生/程式欄值與行號是MEASURED-static；三城prefix、排序、補法是INFERRED；場景旗標、物件觸發、K2信用與實際副本流程保持OPEN。

重跑：既有venv `python -B work/codex/arr-base/calculate-roadmap.py`，再執行 `render-roadmap.py`；兩者只寫本任務目錄。固定讀5235e88的Git blob，不切分支或讀dirty main。要重現舊模型可加 `--base 925374a --with-takeover --output roadmap-before-925374a.json`；只在記憶體核對01–03的每個context，非磁碟套用驗證，不取代20A的CRLF/BOM實走。

下一個完整邊界：05 attune-align 的spec/雙端修補/獨立副本檢查/四組SHA/live-checklist，完成後再重算；本輪不開始。scene-order65643保持下一個高優先證據項，不能把order-dp直接當正確場景順序。20B–D與21待做；main已出現5235e88，20E改由主代理對該基準審核既有修補，本部分沒有做E。
