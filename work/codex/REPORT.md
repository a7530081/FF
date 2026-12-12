## 等擁有者決定

- 郵件：只收系統信或允許同機角色互寄；市場：只陳列撤回或另設 NPC 買方。兩項均等擁有者決定，維持停用。詳見 systems/solo-round3/{mail,market}/README.md。

- ARR 八人討伐戰 66、72、77、79、59、60、61、84 的本機資料允許解除人數限制，未列 Duty Support NPC 隊伍。建議先驗原規則下單人入場；若確遇分攤或同步機關卡死，再逐場決定保留原限制或另訂單人改編。改編前保持原規則。逐場證據見 work/codex/arr-base/15-duty-coverage/coverage.json。

## 任務 24 基準差異

磁碟有 work/e26/apply-stack-log.json，c7c326c 的 Git 樹未收錄該檔。15 層套用狀態應以提交的差異及獨立重播核對。八份規格的檔案與開關見 arr-base/overlap.md。

<!-- task16-start -->
## 任務16：快取清理唯讀清單
可刪候選18項、39.31 GiB；主線逐檔保留1.13 GiB，另104.31 GiB待決。
來源、影響、重建缺口與三份清單見cache-cleanup/report.md。
刪除腳本只產出及靜態解析，連預覽都未執行，state/data未改。
此段依共用規則留在本機總報告；本次依擁有者要求只提交cache-cleanup。
<!-- task16-end -->

<!-- task15-start -->
## 任務15：config與主線資料上傳
3009797（config）、eb2fa9d（data非story）、9a7c772（story）已推送。
8465資料檔、689404571 B精確吻合，C原型編號判讀通過，重掃0新增命中。
state及禁止資料未提交；主線快取唯讀量測與報告見data-upload/report.md。
任務15完成後才處理任務16；先前未提交內容保持原狀。
<!-- task15-end -->

<!-- task14-start -->
# 任務14：data/config/state上傳前盤點
建議上傳 8285 檔、583161036 位元組；要擁有者決定 288 組（221037 檔）。
完整三份互斥清單、來源及限制見 data-inventory/report.md；gitignore.patch尚未套用，data/config/state未暫存或上傳。
保護目錄僅統計；未讀其內容，未執行遊戲、服務、測試或資料產生器。
大小、敏感種類、執行與測試路徑均附機器可核對明細；來源／耗時未證明處保留OPEN。
本次只交付任務14，先前任務仍暫停；以下保留先前里程碑，並非本次的新驗收。
<!-- task14-end -->

# 離線工作報告
結論：工具取回、工具自測與首次上傳預檢已完成，待擁有者確認。
工具測試 29 通過、2 略過，結束碼 0。首次清單及排除大小見 precommit.md，修正說明見 preflight/review.md。
目前停止於附件第 1 段第 4 步，尚未提交、推送或啟動遊戲。
## 任務 1：盤點中斷的那條線
已完成修改時間清單及 R0–R11 靜態盤點，附相對路徑和行號。
R6 已接通關推進，R8 數值已接而外觀仍缺，其餘前端缺口逐項標示。
AGENTS.md 已量測大小與行數，舊 Godot 與抽選段落由後續修訂取消。
產出 inventory/report.md、modified.csv、gitignore.txt；實機狀態仍 OPEN。

## 任務 2：建置與測試基線
三套件建置成功，Quests 42/42；其餘因輸出範圍或真實存檔限制未執行。
不把已知計時、401 及商城失敗視為已修，詳 baseline/baseline.md。
原測試保持原樣；原始日誌只留本機，不提交含實際使用者路徑的訊息。
## 第 3 段：狀態檔草稿
STATE、HANDOFF、TASKS 草稿均在 state-drafts/，未改根目錄狀態檔。

## 任務 12：解鎖排序
補齊 coverage 中缺少於 definitions 的三項主線，總共 521 筆；空缺口 164 筆與現行清單吻合。
原工具排序照指定產生；另保留 any/all、未知前置與前端閘門計算，未修改工具。
模型前段為 cutscene（+2）、data 綜合缺口（再 +10）、scene-order（再 +9）；增加數是條件式靜態推估。
三城在第一個主線受閘門阻擋，完整實機尚未驗收。詳 unlock/report.md。

## 任務 13 進行中：R10 補查里程碑
依擁有者指定 R10 唯讀核對，三張同版表的 EXH 雜湊、來源欄位索引、型別及位移全部相符。
解決 EObj 舊 schema 21/20 差異；57 個技能獎勵 UnlockLink 全等於任務列號；已匯出 46 個 EventAction 候選。
輸出見 lookups/report.md、01–08 JSON 及 r10-schema-verification.json。
血量159、指定兌換商店與原始K2 listener配對仍OPEN，未改來源程式、資料或state。

## code-check 9193c6f 複核里程碑
已用 git fetch 與 git show 讀取，未 checkout 或套用遠端修改。
磁碟再次核對 E25-A 有收尾、事件敵人在.NET、battle-result欄位不一致；修正 inventory/code-check-notes.md。
前端純靜態補測 travel_flow 17/17、event_packets 71/71；其餘基線限制仍在。
路徑修補提案僅在paths/，git apply --check通過；全目錄路徑／清理掃描仍在既有句柄46476執行中，後續等待同一程序。

## 任務18：事件敵人接線

離線 Quests.Checks 42/42 → 46/46；OriginalFront 建置通過。
未改能力清單與固定任務數，主資料夾不變。
產物：event-enemy/report.md、event-enemy-wiring.patch、evidence.json。
待決：event-enemies 開放與 native 放棄路由、所有畫面驗收交由Claude／擁有者。

## 任務19：Claude離線接手準備

01–04修補堆疊及18檔乾淨套用驗證完成；主線未套用，未啟動遊戲。
Quests42→43→47→47、前端62/62，736＋12／26／27循環樣本各層與基準hash相同。
產物：takeover/README.md、patches/、matrix.md、baseline.md、live-checklist.md及靜態證據JSON。
待決：04因65584／65917／65629計數型怪生成未接，列草案；開場區服務、轉場與所有實機等Claude／擁有者。

## 任務5：怪物技能與沙斯塔夏資料

311怪／514列回對本機表，153個技能平鋪、四場時間軸通過5檔0問題。
實際C#reader載入312 kits／823 attacks；135未綁定與26物件／21步驟均列證據。
產物：pack10/report.md、mob-skills.json、timelines/及原始靜態JSON。
待決：INFERRED排程／傷害與時間軸consumer；未實機、主程式未改。

## 任務6：戰鬥時序與量表離線提案

7檔FIFO/量表修補、未接線EffectResult草稿、114列歷史稽核與9職業矩陣完成。
C#17、Python18、四組736/12/26/27樣本雜湊一致，24場歷史時序summary重算一致。
產物：pack11/report.md、fifo-gauge.patch、effect-result-design.md、audit-items.md及結構化證據。
待決：MNK/NIN/SMN等模型缺口、歌種REF語意、EffectResult格式與延遲仍須Claude實機；主程式未改。

任務6交叉審查補正：BRD歌曲倒數改用CombatSnapshot.Tick，新增不同host/world時基檢查並通過；hold/resume校時epoch缺口明列OPEN。

## 任務7：擊殺目標綁定

任務7：擊殺目標綁定（work/codex/kill-binding/）

59個候選tuple逐一核本機名稱/Level/任務文字；沒有足夠用途證據，新增綁定0、全部OPEN。65855 seq3/4/5 的 Level3631814.Object=12，與候選Base9不符，不能直接生成。
28個K2共存序列已核；9個只剩產生器K2閘門、19個另有缺口，kill-before-talk predicate仍全部OPEN。兩問題計數器只提保守guard，不猜閾值。
固定a55dd3f重算：可玩164→164、資料齊全未列91→91，增加0；254個data-gate-pass另有R0保留65637，所以不與255混稱。9項純離線檢查PASS。
產出report.md、candidates.json、k2-readiness.json、counter-findings.json、counter-proposal.json、counter-policy.patch、recalculation.json與validation.json。需擁有者/Claude決定是否接受guard；原版實機、K2/連鎖生成語意仍未驗。

## 任務13：八項靜態查表

57個技能獎勵UnlockLink逐項對Quest列號，36筆Quest與28個K2原始監聽補核完成；HP兩公式204組候選實算，159仍無有證據的重現。
EventAction46候選中45列存在、1071缺列；23區直接LGB口徑與快取markers分開；特定兌換商店NPC仍未定位。
產物：lookups/report.md（最上8列摘要）、01–08 JSON、08-listener-summary.md與來源/隱私檢查。所有欄值、推定與OPEN分開，未實機或修改主線。

## 任務4：路徑盤點與修補提案

任務4：寫死路徑盤點與修補提案。沿用1080筆／699檔聚焦結果，完成17檔Git基準補丁與1檔本機SHA基準補丁；主入口與選定生成器改相對路徑／集中設定。13 Python AST、2 PowerShell Parser、2 sh -n與副本apply-check通過；未套用、未啟動遊戲／服務。產出：work/codex/paths/report.md、relocatable-paths.patch、local-quest-data.patch、source-paths.csv、validation.json。未覆蓋歷史工具仍保留硬路徑；實際搬家與venv/game連結由Claude或使用者驗證。需要決定：審閱並選擇套用範圍，尤其本機未追蹤common.py補丁。

## 任務20 A1：修補BOM套用問題

固定a55dd3f乾淨Git副本重現舊patch失敗；補回run_e1第一行BOM後，canonical LF patch嚴格套用成功。
兩支PS BOM保留、2 Parser／12 Python AST通過；產生器同步保留PS BOM。證據：apply-notes/bom-report.md、bom-results.json。
只驗離線套用／語法，未套用主目錄；A2繼續核CRLF，E等Claude Code提交。

## 任務20 A2：CRLF修補重現

12份canonical LF修補中3份碰index CRLF；四個乾淨local sparse clone、10次套用及EOL還原驗證通過。false autocrlf重現需ignore/mixed，true則plain通過並保持CRLF。
補counter、takeover02、04草稿的可重現clone-only腳本；依01→02→03→04前置，不改主目錄或索引。logical內容/BOM與git ls-files--eol核對。
未建置／遊戲／服務／視窗；04仍草稿；等Claude提交01–03後再做新基準E。根.gitattributes只提建議，未修改。

## 任務22第一部分：2.0基礎路線圖

基準5235e88；521任務，187列項中170僅通過cap閘門；三城條件式prefix烏／格／利為1／1／0，非實機完成數。
roadmap.md/json列greedy反事實上界、雙端閘門、23CFC與data56分類11/42/3；額外7筆attune分列。
本輪停在完整路線圖；下一步05 attune-align，預估3／4／0須離線層驗證與實機。20B–D、21未開始；E另記。

## 任務20 E：Claude提交後的新基準核對

Claude已提交5235e88；四份canonical patch在兩種autocrlf、全新副本共8次實際套用成功，無需重做補丁。
counter還原CRLF、PS BOM保留；local common另須原SHA相符，非純Git基準。證據：apply-notes/rebase-report.md、rebase-verification.json。
未建置／套件／實機；本輪停止於22路線圖完成邊界，下一步05 attune-align，其後20B–D與21；20E已完成。

## 任務 22 第二部分 · 05 attune-align
七筆共鳴任務的本城水晶、NPC 與交付物已核對。三項進度與交付回覆未接通，雙端維持關閉。清單 187，能力篩選 170，三城長度 1／1／0。
基準 d86be35 的獨立副本通過 Quests 48/48、Python 63/63；四組戰鬥樣本兩輪實跑，與既有雜湊相同。證據與修補見 arr-base/05-attune-align/。
下一層 06 scene-order，優先利姆薩 65643；實機與開場區交由 Claude Code。

## 任務 22 第二部分 · 06 scene-order
65643 的場景 5、13 腳本相同，階段對應維持 OPEN；場景 11 的觸發者在 R10 與本機生成表間有分歧。證據與實機清單在 arr-base/06-scene-order/。
隔離驗證 Quests 49/49、Python 64/64，四組戰鬥雜湊與 05 相同；187 筆清單、170 筆能力篩選、三城連續長度 1／1／0。下一層 07 quest-battle。

## 任務 22 第二部分 · 07 quest-battle
補全 66079 的 QB35 結果綁定；空波、未綁定的敵群與錯誤戰鬥結果不再推進。QB37 進場、返區與導演維持 OPEN。99 筆盤點見 arr-base/07-quest-battle/inventory.json。
隔離 Quests 51/51、Python 64/64、61/61、12/12，四組戰鬥雜湊等同 06。清單 187、能力篩選 170、三城 1／1／0；下一層 08 eobj。

## 任務 22 第二部分 · 08 eobj
67636 的 NPC 對話分類已修正，多實例物件按可核對的身分計數；一般物件讀條仍待實機。隔離 Quests 53/53、Python 65/65、61/61、12/12，四組戰鬥雜湊同 07。
清單 187、能力篩選 171（+1）、三城連續長度 1／1／0；66632 前置仍缺。產物見 arr-base/08-eobj/。下一能力層 09 event-enemy。

## 任務 22 · QB35 生成同步（07b，套在 08 後）
07 修正了執行清單與 E25c 定義；本次補上當期 E25d 定義與 R0 重建流程，避免重建時又失去 QB35。六份輸出逐欄比對、Quests 53/53、178 筆規則模擬到回報。見 arr-base/07-quest-battle/catalog-sync/。

## 任務 22 第二部分 · 09 event-enemy
65917 一次擊殺只記一次；65646 六個野外觀察位置不作原生配置。35 個候選的 43 步都涉及物件，生怪時機未驗。盤點與修補在 arr-base/09-event-enemy/。
Quests 55/55、Python 66/66、61/61、12/12，四組戰鬥雜湊相同。清單 187、能力篩選 171、三城 1／1／0；下一層 10 kill-binding。

## 任務 22 第二部分 · 10 kill-binding
59 個名稱候選維持 OPEN，防護涵蓋兩筆未決計數器及 R0 衝突。原生 Quest/Level 證實普通怪七組擺放需更正，65917 有兩個位置。詳 arr-base/10-kill-binding/。
Quests 55/55、Python 67/67、61/61、12/12，四組戰鬥樣本同 09。清單 187、能力篩選 171、三城 1／1／0；下一能力層 11 instance-duty。

## 任務 22 · 10b 七組普通任務敵人擺放同步
七組原生擺放校正已套入隔離副本的 E25d 產生器及資料，三次完整重建確認可重播。Quests 55/55，Python 67/67、61/61、12/12；清單 187、能力篩選 171、三城 1／1／0。
產物在 arr-base/10-kill-binding/placement-sync/；原版觸發仍待實機。停在 10 層完整邊界，下一層 11 instance-duty。

11 驗證三個副本的本機規則。65781/4、66213/2 通關後到 255 待回報，66196/3 到 4，後續 QB44 獨立。從指定階段起測；原版客戶端、自然擊殺及完整房間機關仍 OPEN。
三城連續路線 1／1／0，清單 187、能力篩選 171。證據、補丁與重跑方式見 arr-base/11-instance-duty/。

10c 重新核對 59 筆候選，其中 35 筆找到相符實例，14 筆通過階段及名稱核對，列為推定。生成的 172 群、322 個位置及可玩清單維持一致。詳見 arr-base/10-kill-binding/legacy-name-sync/。

07c 核對七組任務戰鬥入口，修正第二場提示用的 define，繼續拒絕未證實的入口。QB53 有 18 個歷史擺放，其中包含兩個 P_POP；原版敵群與波次仍 OPEN。詳見 arr-base/07-quest-battle/entry-supplement/。

12 完成 28 個 K2 任務的離線校核。六個原生 Lua 分支顯示事件接受需低於計數門檻且對應 bit 為 false；仍缺擊殺改值的證據。詳見 arr-base/12-kill-k2/。

13 校核十個表情任務。69393 的三目標計數及 65996/5 的無 NPC 目標分別列出驗收；目標識別仍 OPEN。詳見 arr-base/13-emote/。

14 完成兩個任務 NPC 的 Level、區域前端表與原生 Quest 欄位核對。前端缺兩個實例，監聽列不足以證明可見窗口，維持 OPEN。任務 23 下一階段依序核對 521 個任務各能力。

07d 把四個未證實的入口修正同步到安裝用 E25d 定義；最新主線 e3ce9ac 的獨立副本重播全鏈成功。

23 B1 已將 59 筆擊殺名稱核對連到 521 筆 quest-status.json，按 242／241／241 個站建立 live-batch.md。初版狀態是 170 筆等實機、351 筆 OPEN。實際可達長度仍為 1／1／0。

23 B2 完成 103 個配對（99 個任務、100 個 QB）。12 組結果監聽可對回原始資料，11 筆新增綁定限於未列可玩的定義。正式清單目前僅 QB35 在此驗證中由勝利推進。

23 B3 重建全 23 個 CFC，原 5 份完全相符；新收 CFC1，其餘 17 份留作候選。66050 通關只推進第 2 階段。CFC1 的 80 個擺放有 72 個可落地，含最後首領。

23 B4 核對 661 筆目標及 220 筆原生 Level，排除 16 筆誤作讀條的場景號。新增物件基底與已知其他目標實例衝突時的拒絕規則。

23 B5 逐組核對 127 任務的生成點與原生監聽。228 個成員有對應記錄，其中 59 個未命名；兩階共用同 Level 的窗口仍有歧義。

23 B6 完成 208 任務逐互動核對。551 個必要候選含 440 個優先觀察與 111 個可合併收集；65643 保持 OPEN。

23 B7 重查 56 個歷史資料缺口及 7 個共鳴任務。三筆未生成定義已定位到原生階段、區域、Level 與目標，完成條件仍待實機。

23 B8 逐一查核 223 個非主線任務，259 個前置引用與本機定義一致。包括九個行會、十個轉職，及 40 個其他任務的副本或坐騎角色。

20B 完成商城靜態判讀與兩種來源的修補。購買案例涵蓋剛好足款、入包與餘額不足。未執行商城主機或覆蓋視窗，實際 GUI 驗證指令見 store/report.md。

20C 提供動態埠與獨占、時間敏感測項、資料驅動數量三份測試修補。隔離 Quests 47/47、event_flow 62/62；Server 與 Runs 留待指定環境驗證。

20D 靜態核對既有備份工具。輪替僅按名稱識別，可能刪到非工具建立的目錄，整合預設停用。apply-check 通過，未執行備份或預演。

21 系統地圖包含 47 個單人系統或遊戲項目、76 張不同原生表與 100 次逐表引用。逐項記錄原始列數、表頭、欄位、程式入口、實機缺口與估計規模。

21 單人房屋：室內家具與庭具分區、所有權、收回及背包守恆已重播；實機驗收見 systems/housing/live-checklist.md。

21 金蝶遊樂場：基本幻卡含 NPC 選牌與九手結算、兩種彩券的本機規則已重播；獎金待驗；實機驗收見 systems/gold-saucer/live-checklist.md。

21 一般商店與兌換：買回拒絕未知店號並保留金額及物品，Quests 47/47；兌換欄位仍 OPEN；實機驗收見 systems/shops/live-checklist.md。

21 傳送與以太之光：拒絕跨區冒用網路起點，Travel 30/30；到達點待驗；實機驗收見 systems/teleport/live-checklist.md。

21 坐騎與寵物：解除進水後殘留的騎乘狀態；Travel 31/31、寵物檢查 4/4；實機驗收見 systems/mounts/live-checklist.md。

21 製作：以三份原生配方驗證扣料、產量、取消與失敗回滾，9/9；實機驗收見 systems/crafting/live-checklist.md。

21 修理與魔晶石：NPC 修理、自行修理與一般孔位守門已重播；費率與禁忌鑲嵌待驗；實機驗收見 systems/repair/live-checklist.md。

21 採集：普通採集點、產物、拒絕與領取去重規則 14/14；機率與刷新 OPEN；實機驗收見 systems/gathering/live-checklist.md。

23 E 蒼天：820 個具名任務、138 主線（首發 94）、14 場必要副本與討伐、六區風脈。可連續遊玩 0 站，第一站缺定義與場景分派。詳見 hw-base/roadmap.md。

24 A：c7c326c 的 15 層從開場區提交後重播，目標檔全數相符；Duty 11/11、Quests 56/56。詳見 arr-base/round2-alignment/verified.json。
24 B：17 場均有獨立資料修補與結算契約；17/17 通過階段、錯區與重送重播。尾王死亡到權威勝利事件尚待驗證，17 場未註冊。見 arr-base/round2-duties/result-rule/README.md。
24 C：351 個 OPEN 中有 19 個轉等實機，現為 332 OPEN、189 等實機。440 個優先互動有三條角色路線，正式前置可達時才成立；首場建議 20 項見 arr-base/live-batch.md。
24 D：12 至 14 的三份規則以單列 enabled 控制，預設關閉。規則已在獨立副本重播，正式事件接線與試開前提見 arr-base/round2-trials/README.md。
24 E：蒼天首發 94 份關閉的定義提案經正式載入器驗證 94/94，ARR 56/56；首發與後續共 14 場候選資料重建兩次一致。詳見 hw-base/01-definitions/ 與 hw-base/duty-candidates/。
24 B 補驗：CFC 6 已重播現代 Base 與 66337/2→3；CFC 11、57 已驗同場尾王實例與重送拒絕。宿主僅傳名稱會認錯同名實例，正式登錄仍待 Claude Code 整合。另已逐筆核對 68 個前端門檻，35 個正式規則走到回報。
24 B：CFC8 已在 80 個落地實例中辨認尾王 3977791；6、8、11、57 共用死亡檢查均只推進一次。58、61、830 仍分別有 3、3、49 個候選入口。見 round2-duties/final-binding 與 entrance-audit。
25 1.2：重跑入口稽核，58、61、830 各有 3、3、49 個候選。首次入場逐場要記錄的實例與區域見 arr-base/round2-duties/entrance-audit/README.md。
25 1.3：144 個職業與 40 個其他 OPEN 逐項核對。19 條職業鏈各五站；66060 發放者兩資料來源相異。詳見 arr-base/round3-jobs/。
25 1.1：25 份提案在同一獨立副本依序套用，重播 17 場、四組尾王、三種能力與 94 站。Duty 11/11、Quests 56/56；詳見 arr-base/round2-handoff/。
25 2.1：八包同副本重播。Quests 56/56、Travel 32/32、製作 9/9、採集 14/14、寵物 4/4 與三個 Python 系統測試通過，未部署。
25 1.4：三城首場清單核對合法起始職與各步開關，涵蓋開場、三個第二站目標及第三站；實機待驗。
25 2.2 房屋：核對 300 個土地槽位與 115 個住宅僱用子列。購買、進出、庭具倉儲、庭院雇員登記與撤回通過獨立重播；售價資格、實機和持久化 OPEN。
25 2.2 金碟：五組完整對局、同數及加算直接翻牌、兩種彩券購買與兌領重送已重播；未證連鎖、真實獎金及實機 OPEN。
25 蒼天：138 個主線含後續 44 個已用正式載入器驗證；能力關閉
25 蒼天：138 站逐層核對；十份規則提案重播，沒有可信輸入的能力保留 OPEN
25 蒼天：14 場逐場結算，14 個正例與 86 個不符階段；未註冊
25 蒼天：三個新職、42 筆職業鏈與六區 50 個飛行條件通過離線重播；另九類內容列出原生索引及缺的規則。
25 蒼天交接：27 份修補在同一索引套過；全 820 任務含 11 等實機、809 OPEN。
25 單人系統 成就與稱號：以本機表格實例重播規則與拒絕條件。實機待驗，詳見 systems/solo-round1/achievement/。
25 單人系統 天氣與時間：以本機表格實例重播規則與拒絕條件。實機待驗，詳見 systems/solo-round1/weather/。
25 單人系統 陸行鳥夥伴與運輸：以本機表格實例重播規則與拒絕條件。實機待驗，詳見 systems/solo-round1/buddy/。
25 單人系統 大國防聯軍與軍票：以本機表格實例重播規則與拒絕條件。實機待驗，詳見 systems/solo-round1/company/。
25 單人系統 危命任務：以本機表格實例重播規則與拒絕條件。實機待驗，詳見 systems/solo-round1/fates/。
25 單人系統 釣魚：以本機表格實例重播規則與拒絕條件。實機待驗，詳見 systems/solo-round1/fishing/。
25 單人系統 幻化、染色與投影：以本機表格實例重播規則與拒絕條件。實機待驗，詳見 systems/solo-round1/glamour/。
25 單人系統 理符：以本機表格實例重播規則與拒絕條件。實機待驗，詳見 systems/solo-round1/leves/。
25 金碟 arcade：已對本機資料重播並交付，正式接線與實機待驗。詳見 systems/gold-saucer/activities/arcade/。
25 金碟 gates：已對本機資料重播並交付，正式接線與實機待驗。詳見 systems/gold-saucer/activities/gates/。
25 金碟 racing：已對本機資料重播並交付，正式接線與實機待驗。詳見 systems/gold-saucer/activities/racing/。
25 金碟 minions：已對本機資料重播並交付，正式接線與實機待驗。詳見 systems/gold-saucer/activities/minions/。
25 金碟 fashion：已對本機資料重播並交付，正式接線與實機待驗。詳見 systems/gold-saucer/activities/fashion/。
25 金碟 mahjong：已對本機資料重播並交付，正式接線與實機待驗。詳見 systems/gold-saucer/activities/mahjong/。
25 金碟：多瑪三個原生單人入口、九名對手與解鎖任務已連回原始腳本。六包重播通過，完整對局結算及正式客戶端仍 OPEN。
25 紅蓮：162 站、15 場內容引用及新增職業鏈
25 紅蓮：162 站、798 階段；正式載入通過
25 紅蓮：162 站逐能力核對；22 個敵人候選與 4 個表情符號保留 OPEN
25 紅蓮副本：13 個不同場次、15 筆宣告；12 個通關階段與 73 個其他階段重播驗證。未註冊。
25 紅蓮：三條新職鏈及魂石、任務 68020 與游泳教學 238 已核對。水域、旗標與實機仍 OPEN。
25 紅蓮交接：742 個具名任務逐項列狀態，25 份候選修補於獨立索引驗證；前端仍待實機。
25 天氣補驗：重用既有預報函式，三個城市跨兩個 1,400 秒換期邊界與原始實作相符。
25 系統 loot：逐項重播及實機缺口見 systems/solo-round2/loot/。未部署。
25 系統 retainers：逐項重播及實機缺口見 systems/solo-round2/retainers/。未部署。
25 系統 emotes：逐項重播及實機缺口見 systems/solo-round2/emotes/。未部署。
25 系統 collection：逐項重播及實機缺口見 systems/solo-round2/collection/。未部署。
25 系統 treasure：逐項重播及實機缺口見 systems/solo-round2/treasure/。未部署。
25 系統 tribe：逐項重播及實機缺口見 systems/solo-round2/tribe/。未部署。
25 房屋補驗：購地識別加入住宅區，核對跨區同門牌可分別購買，同一空地重送只扣款一次。
25 系統 bluemage：逐項重播及實機缺口見 systems/solo-round2/bluemage/。未部署。
25 系統 hunts：逐項重播及實機缺口見 systems/solo-round2/hunts/。未部署。
25 漆黑 靜態路線：157 站，15 個主線副本引用。
25 漆黑 正式定義載入：157 站、862 個階段；正式載入器及 ARR 56/56。
25 漆黑 十項能力：十個能力層預設關閉，逐站來源與單層重播。
25 漆黑 必要副本：15 場候選結算與反例，未註冊。
25 漆黑 新職業與系統：新職業起始鏈、資格及新增系統的原生證據；完整運作仍待驗。
25 漆黑 三份交接表：727 份具名任務；22 筆空名需與具名統計分列；完整套用僅於獨立副本。
25 系統 npc：逐項重播及實機缺口見 systems/solo-round3/npc/。未部署。
25 系統 mail：逐項重播及實機缺口見 systems/solo-round3/mail/。未部署。
25 系統 market：逐項重播及實機缺口見 systems/solo-round3/market/。未部署。
25 系統總核對：原始 47 列全數對到規則提案與驗收；共用模組覆蓋多個金碟子活動。第二批八包 8/8；其餘三項已建立提案，待決及待實機項保持關閉。
25 曉月 靜態路線：155 站，18 個主線副本引用。
25 曉月 正式定義載入：155 站、986 個階段；正式載入器及 ARR 56/56。
25 曉月 十項能力：十個能力層預設關閉，逐站來源與單層重播。
25 曉月 必要副本：18 場候選結算與反例，未註冊。
25 曉月 新職業與系統：新職業起始鏈、資格及新增系統的原生證據；完整運作仍待驗。
25 曉月 三份交接表：672 份具名任務；1 筆空名另核對；完整套用僅於獨立副本。
25 黃金至7.3 靜態路線：125 站，14 個主線副本引用。
25 黃金至7.3 正式定義載入：125 站、784 個階段；正式載入器及 ARR 56/56。
25 黃金至7.3 十項能力：十個能力層預設關閉，逐站來源與單層重播。
25 黃金至7.3 必要副本：14 場候選結算與反例，未註冊。
25 黃金至7.3 新職業與系統：新職業起始鏈、資格及新增系統的原生證據；完整運作仍待驗。
25 黃金至7.3 三份交接表：496 份具名任務；非主線小版本歸屬待驗；完整套用僅於獨立副本。
25 sb 系統補充：新提案與原生資料、拒絕條件及重播紀錄見 sb-base/system-round2/。未部署。
25 shb 系統補充：新提案與原生資料、拒絕條件及重播紀錄見 shb-base/system-round2/。未部署。
25 ew 系統補充：新提案與原生資料、拒絕條件及重播紀錄見 ew-base/system-round2/。未部署。
25 dt 系統補充：新提案與原生資料、拒絕條件及重播紀錄見 dt-base/system-round2/。未部署。
25 市場與郵件補驗：原生教學 40、800、830、2493 明列庭院信箱、必須有僱員、一般賣方 5% 與服裝模特免稅。上架重播已拒絕他人僱員；未開放任何自動成交。
25 多瑪：三張原生單人桌完成可重現的四席單局，兩局自摸、一局荒牌。鳴牌、榮和、符番點棒與半莊 OPEN。
25 2.1 補正：商店、傳送與坐騎採 default-off 替代補丁，保留舊入口行為；整套八包重新驗證，只有可信宿主明確選用才進新路徑。
五版合併重播已交 140 份修補，737 個任務、74 個 CFC，73 次推進與 465 次拒絕。25 場須省略空入口欄位，實機與正式接線 OPEN。
陸行鳥教學 CFC 481 的開場、八項操作與結束訊息已離線重播；普通八鳥賽事仍 OPEN。47 項索引改用三包預設關閉替代版本。
萌寵之王 16 個設施與原生名稱逐一核對。教學破壞中央 B、頭目戰擊倒頭目。敵方隊伍與傷害 OPEN。
時尚品鑑兩張原生表各 495／260 列，均僅文字欄；裝備、染色與分數的對應仍 OPEN。
逐段比對紅蓮至黃金 62 個結算條件，僅曉月 785 與黃金 829 有已確認通關階段無法從通用觀察取出。
正式 QuestRules 對 737 個主線任務完成 2,225 次前置測試，跨版入口共五個。均使用記憶體完成旗標，實際接取與鏈上任務回報 OPEN。
第七星曆 80 站全已列入 ARR 521 份提案；正式可玩清單僅 37 站，65964 的直接前置 65963 缺席。逐站資料已重算兩次。
幻卡發牌補充核對 7 條原生規則與 139 組 NPC 的 937 組候選，22 場完成九格；隨機權重與借牌池大小 OPEN。
住宅倉庫已依房型核對容量、禁止入庫的兩種庭具與拆屋前置；10 種房型區域組合及 24 組權限重播通過。共用者取放與正式搬遷 OPEN。
幻卡不勝不休 54 手、同數與加算各九手完成離線重播。再戰持牌按控制權核對；更深連擊、複合規則 OPEN。
第七星曆缺的 43 筆逐一載入，37 成功、6 筆缺敵名數值遭拒。隔離補入後可讀 74/80，正式 Reachable 仍 0/80，入口前置 70058 亦未通過。
第七星曆六個拒載任務的十組階段與生成點，全部命中 10c 的 no-exact-instance。70058 不在原版可玩清單，第 6 段無場景映射；保持 OPEN。
幻卡同類強弱核對 449 張卡與 16 場完整離線重播。落卡當下是否先計入本張影響兩個局面，保留 OPEN。
仙彩重播五等獎、20 組時間與名次、過期及重送。原生列確認一週內可領，前期小時數與獎金仍由當期資料決定。
住宅抽選核對 13 列原生資料，28 次拒絕與同角色併發重播通過。依宿主公布勝者處理領地、退款及到期，未自行改編抽籤。
70058 第 6 段的原生監聽與結果判斷已重播。5061 屬 InstanceContent、CFC 867、區域 1052。角色到場景 24 與勝利後 6→7 均 OPEN。
449 張卡牌的星等已與編輯器規則核對。三副合法牌各以雙方先手走完對局，六類不合規牌組測過保存與對局拒絕。
住宅五層合併驗證領地、進出、放置、入倉取回及落選退款。雙請求僅領地一次；26 個拒絕案例通過，跨程序保存 OPEN。
仙彩六個並發購票請求只接受三張；同一張中獎票六次並發領取只增加一次金碟幣並產生一張收據。跨程序仍待宿主保存。
CFC867 未註冊資料已由正式 DutyCatalog 載入。一人、等級50、60分鐘均有原生對照；DutyParty.Plan(1) 回傳 null，尾王與座標 OPEN。
1258 筆任務中 151 個有 155 個 QUESTBATTLE 常數；33 個直接匹配 InstanceContent 結果，另 115 個有 QuestBattle 任務回指、1 個僅家族、6 個未決。33 正例與 165 反例通過。
除 867 外，另 32 個劇情實例在正式 DutyCatalog 各別與合併載入皆通過。原生人數均為一人一隊，舊 DutyParty.Plan(1) 全部拒絕。
CFC867 opt-in 單人編隊通過三職責測試，一名玩家、零隊友；未知、篡改資料與錯誤人數均拒絕，原四與八人規則回歸通過。
33 場共用單人編隊已重播 198 組有效申請、1056 組異配，篡改、關閉、四與八人回歸均通過。正式宿主待接入。
空軍裝甲駕駛員三條路線各五波，共 255 個排程候選，九場重播通過。239 個版面靶尚無明示排程，實際命中與獎金 OPEN。
70058 的三場正式資料及九個階段合併重播 27 次，只在 CFC16 的 2→3、CFC830 的 4→5 推進；CFC867 第6段即使收到合成通關也不改進度。
33 場核對 108 個目標與進度列、84 個原生場景圖層；24 場有同名異 Base，未查得可直接證明勝利後啟用的退出點。
R10 route_steps 的 33 個單人任務入口目標全數由同階段原生監聽與唯一鄰近 Level 複核。29 個 NPC、4 個物件，33 正例與 198 拒絕；出生、勝利及返場仍 OPEN。
R10 enemies 四份清單有 70 個常數對回原生；38 個舊版配置仍無台服生成證據。六個重號維持待查，不將 5061 誤配為 QuestBattle。
