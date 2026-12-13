## 等擁有者決定

- 郵件與市場方向已由 Claude 在 b7304c6e 交接附記第 4 項記為 NPC 模擬，製作採集釣魚維持手動。先前待決清單保留作歷史，Codex 未啟用。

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
R10 導向的本機 Addon 7046 可確定搬遷按搬離土地現價 15% 退還且不超過實繳費；89,700 組配對通過，未封頂的小數 Gil 留 OPEN。
新生 865、867、885 的原生詢問分別為場景 7、24、2。三場選否均呼叫取消，選是從場景函式返回。實際派送仍 OPEN。
五版 30 場原生詢問的內容與分支均對回原生腳本。24 場選否呼叫取消，6 場回傳 false，60 次答覆及 180 次反例通過。
以台服 CFC、ClassJobCategory、ClassJob 核實 33 場×42 職業。29 場類別142排除青魔，4 場類別108容許，1988 次編隊成功、3721 次拒絕。
33 場互動、詢問、宿主到達與結果辨識已合併同場重播。錯人、異場、重送、取消、逾期及離場後一律拒絕。
33 個目標分支均只讀第一個內容參數，330 次分支重播未見勝負欄位。Director 階段標示 397 正反例通過；自然勝利、再戰與返場 OPEN。
萌寵之王第一關兩個玩家側別各走完 17 個原生教學檢查點，已核對四種寵物、16 個設施及中央核石；真實導演、金碟幣與離場仍 OPEN。
33 場再於宿主到達時重新檢查角色職業與等級。編隊結果串到來源、已觀察場景與導演回呼，132 次測試中 37 次成功辨識、95 次拒絕。
五版 12 條職業鏈及 3 個前導共 153 個獨立任務定義已由正式載入器載入。167 次逐一移除前置測試；325 個缺依據的階段保留 unresolved。
153 個新職任務×42 職業共 6426 組，原入口誤放的 5790 組已由 opt-in 規則拒絕，636 組允許。167 個前置拒絕原因維持一致。
無人島 1055 採集及製作合併重播：空袋採材、做石斧、用工具採材製成三份飼料。505 版面實例與 484 採集列的唯一逐點對照仍 OPEN。
1258 個任務抽得 1214 個原生 IsTodoChecked 函式內的 4909 個可判定分支，48389 次測試。SEQ_0 缺宿主注入數值，沒有提供時保持未判定。
住宅 129 個僱員、1010 路徑連至 57 店。以正式 ShopBuy 加合成權威資格重播，楓木原木重送只扣款一次；1345 商品目前均未靜態放行。
R10 三組情境的 158,052 筆勾選回傳、讀值與本機原生腳本一致。本機勾選條件擴至 1,249 個任務、5,449 個目標。12,207 筆同輸入中，將未定義的 SEQ_0 假設為零會改變 8,812 筆結果；真實值 OPEN。見 expansion-handoff/r10-roundcheck/objective-counters/。
GetTodoArgs 的 5,480 個分支已核對兩個回傳參數；31 個畫面計數欄與勾選欄不同。69,829 個顯示測例與 7,282 個跨門檻比較通過。見 expansion-handoff/objective-args/。
正式任務紀錄的六 bytes 已逐欄核對。70058 的目標 5 讀 AH、6 讀 AL、7 固定未勾選，已遍歷 A 的 256 個值。未知 SEQ_0 僅在兩種分支都同值時可顯示結果。見 expansion-handoff/objective-work/。
153 個新職任務原有 325 個待解階段，已核實其中 20 個階段、28 個指定動作目標。40 次重播通過，305 個階段仍待其他證據。見 expansion-handoff/job-objectives/。
最後 31 個勾選分支使用 26 個旗標與 5 個組合計數。已核實的 1,249 個任務合計 5,480 個目標分支；另有 31 個目標顯示物品數。62 個目標已用同一角色快照配對重播。見 expansion-handoff/objective-items/。
95 場必要副本已核對身分、時限與兩個 Gil 欄；R10 驗收列只涵蓋 13 場，實機通關數均為零。原生靜態數值與可給獎資格分開記錄。見 expansion-handoff/r10-roundcheck/duty-terms/。
R10 的 206 個職業分類已逐格核對。五版 737 個主線與 75 個可載入新生任務，共 9,744 組舊規則誤准由啟用的提案拒絕。另六個新生任務在空敵人名稱欄載入失敗。見 expansion-handoff/story-eligibility/。
R10 的 303 個風脈條件與台服表逐筆相符；五版 30 區使用 302 個，其中 150 個任務、152 處野外擺位。已在獨立副本用正式角色資料驗逐一缺項，附逐區清單。見 expansion-handoff/flight-currents/。
已將 R10 可直接用於任務 25 的資料路徑、實際核對結果與待實機項目集中在 reference/task25.md，包含任務、單人場次、副本、職業、風脈、住宅及金碟。
其餘 9 個目標回呼缺口已核對為行會入門對話，24 個原生 ToDo 槽皆空，各有一個場景與 YesNo。1,258 個任務的目標欄位皆已歸類，對話與進度實機另驗。見 expansion-handoff/objective-guilds/。
六個原先載入失敗的新生任務已可用正式載入器讀入。七個擊殺階段缺 15 個擺位的敵人姓名，予以保留；140 組錯殺等反例無推進。見 expansion-handoff/arr-kill-load/。
1,179 個任務的 3,537 組固定經驗算例與台服表相符，舊公式的等級偏移及 60 級上限造成其中 590 個任務有差。70058 基礎值為 2,340 EXP；正式發獎與額外加成 OPEN。見 expansion-handoff/quest-experience/。
70058 關聯到新生共用組 19 的 17 區。已與 66060 的坐騎條件分開，用正式 FlightSync 驗只完成其中一個任務、兩者皆完成與既有單區進度。見 expansion-handoff/arr-flight/。
33 個單人劇情入口中，現有定義有 30 個會在詢問、到達與戰果前推進。獨立副本的防誤推進提案將此數降為 0，33 個來源仍可辨識。70058 對 1039201 交談不再直接進入階段 7。見 expansion-handoff/solo-entry-progress/。
整本 518 筆可用正式 QuestCatalog.Load 載入。25 個任務的 32 段保留 unresolved；291 組錯殺不推進，另有 14 組既有精確名稱／擺位正例。以小型差異資料組合，不複製整本原件。見 expansion-handoff/arr-catalog/report.md。
完整新生投影與五版資料一起驗 818 筆新增職業門檻，34,356 組角色／職業組合中應准 24,540、應拒 9,816。原先拒載的六筆已納入，另驗 153 筆既有職業任務。見 expansion-handoff/story-eligibility-combined/。
1,258 個原生任務中 1,254 個可列出固定及可選獎勵，4 個因欄位矛盾保留 OPEN。已確認 441 個高品質與 338 個染色選擇槽，正式模型只存物品編號、數量。見 expansion-handoff/quest-reward-items/。
已補 66053、66280、66282 三筆，正式 QuestCatalog.Load 一次載入 521 筆。原有 518 筆順序與所有欄位均相同，三個未證特殊步驟已驗不誤推進。見 expansion-handoff/arr-catalog-521/report.md。
七個整檔、1,258 個任務的獎勵物品編號、數量、順序均已由正式模型比對。4 個原生欄位矛盾與品質／染色正式承載仍 OPEN。見 expansion-handoff/reward-catalog/。
1,258 個任務已在同一個正式目錄載入。保留現行 187 筆與全部 16 個別名鍵，33 場來源的提早推進由 30 變成 0。附可在 work/codex 產出未註冊候選 JSON 的重跑指令。見 expansion-handoff/combined-quest-catalog/。
70058 第 7 段原生回呼確認玩家在砂之家 212、任務旗標 1 為 false 時才接受區域事件；目標位置 10107838 與第 255 段回報者敏菲利亞的 4259227 為兩列。288 組離線對照通過，6→7 與 7→255 仍待實機。見 expansion-handoff/ultima-return/STATUS.md。
70058 由合成第 255 段經正式 QuestComplete 交給 1006692，一次發放 15,000 Gil、6008 及 6221 各一、專案職涯經驗 28，再向 1006693 接取 66711。飛行提案啟用時同步 17 區；第 6、7 段均拒絕提前回報。見 expansion-handoff/ultima-turn-in/STATUS.md。
47 個新職戰鬥階段有可核對的入口及結果家族，其中 19 個來自未解階段。正式 Talk 重播發現另外 28 處可提前進階，套提案後為 0；實機勝敗仍 OPEN。見 expansion-handoff/job-battle-steps/STATUS.md。

新職道具層重播 153 個任務。30 段中 28 段可在宿主確認效果後完成，2 段只有使用條件。見 [交付](expansion-handoff/job-item-steps/STATUS.md)。

新職指定地點重播 17 段、21 個擺位與 294 個反例，確認 68454/9 默哀 140；都是互動條件。見 [證據與 OPEN](expansion-handoff/job-emote-locations/STATUS.md)。

十二條新職鏈 153 任務 948 站：325 個原未解階段中，47 可由確認事件推進、37 只有允入條件、1 有兩種證據待釐清、240 無規則。[415 筆事件與連續四站重播](expansion-handoff/job-stage-catalog/STATUS.md)。

蒼天 820 個具名任務的 621 個缺項已補為停用定義；跨包 2,032 ID 唯一。1,657 個未知中間階段的 3,314 次交談均未推進。[蒼天其餘具名任務](hw-base/optional-quests/STATUS.md)。

金碟陸行鳥治療劑與三階能力均對回 R10 和原生列。治療量離線保留精確比例，取整及溢補 OPEN。[四種加成與重送重播](systems/gold-saucer/r10-racing/STATUS.md)。

紅蓮原生 742 個具名任務中 207 個已有，535 個缺項正式讀取，跨冊 2,567 唯一。1,504 個中間階段與 3 個非 NPC 回報點維持待查。[報告](sb-base/optional-quests/STATUS.md)。

65 任務的 78 個角色地圖事件與 R10 同列對上，補出 R10 路線漏列的 62 段。70058 第 3、5 段為地圖 1053 不同標點，第 7 段為 212，皆另讀旗標 1。進階 OPEN。[逐筆重播](expansion-handoff/territory-callbacks/STATUS.md)。

漆黑原生 727 個具名任務已全數對上，新增 545 個停用定義；22 筆空名另列。1,218 個階段在兩冊共 4,872 次交談及互動均被拒。[證據](shb-base/optional-quests/STATUS.md)。

曉月 672 具名任務中新增 505 個未註冊定義，正式載入通過。空名 70320 排除，1,211 個中間階段在兩冊 2,422 次交談均未推進。[證據](ew-base/optional-quests/STATUS.md)。

黃金 496 個具名任務新增 359 個停用定義，單冊與 2,926 筆合冊已驗。125 筆主線可核到 7.3；359 筆新增支線可確定資料片，逐筆首次可接的小版本仍 OPEN。[截止證據](dt-base/optional-quests/STATUS.md)。

新生 Expansion=0 的 1,782 個具名任務，原 521 涵蓋 511，另有 8 個既有青魔道士任務；實補 1,263 個。2,645 個中間階段兩冊 5,290 次交談全拒。[新生補冊](arr-post/optional-quests/STATUS.md)。

六版 5,239 個具名任務全部通過同一個正式載入器，保留 187 份舊定義與 16 組別名。新補冊的 9,017 個未知中間階段共 18,034 次互動全拒；單用底層條件可放行 825 個接取，宿主須另守門。[合冊重播與輸出](expansion-handoff/full-named-catalog/STATUS.md)。

94 個任務的職業獎勵從台服 33 列、467 子列解出，4,324 個 R10 情境逐筆覆核。42 具名職業中共 1,062 組對到子列、410 組列需求物品，僅預覽。[按職業查看獎勵](expansion-handoff/class-reward-preview/STATUS.md)。

30 個莫古利修復團任務的精雕咕波果幣按當前部族等級顯示 1、2 或 3 枚。30×8 個 R10 情境對回原生 Quest、BeastTribe、BeastRankBonus、Item，實際發獎 OPEN。[部族獎勵](expansion-handoff/beast-rank-rewards/STATUS.md)。

20 個性別分支與 6 個候選索引任務對回本機 42 個物品；64 個 R10 情境逐筆吻合。空槽與未核實選擇分列，候選的取得機率仍 OPEN。[條件顯示](expansion-handoff/conditional-item-preview/STATUS.md)。

室內 189 個特殊傢俱已按撤除／從倉庫取回分辨 378 個警示，台服提示涵蓋魚缸內容、畫框、餐點、外貌與契約等。378 正例及 2,268 反例通過；實際背包與物品狀態仍 OPEN。[住宅撤除核對](systems/housing/removal-warnings/STATUS.md)。

全六版 4,382 個任務有三組獨立 EXP 樣本，13,146 筆與正式表及分支重播相符。857 個零因子任務沒有樣本，動態狀態僅開放已驗組合，經驗未入帳。[全冊經驗](expansion-handoff/full-named-experience/STATUS.md)。

5,239 個任務透過同一停用入口預覽固定與可選物品。9,341 組固定顯示、4,018 個可選槽、15,717 個無效選擇均通過；14 處資料矛盾分列 OPEN。[全冊預覽](expansion-handoff/full-named-rewards/STATUS.md)。

只新增接取規則類別的提案。兩名合成角色的 10,104 次未核准接取均被拒絕，轉給原宿主的交件與重送只付款一次。接線另交 Claude。[測具、187 筆白名單與四行規格](expansion-handoff/full-catalog-admission/STATUS.md)。

[R10 任務 25 查證入口](reference/task25.md) 已整理全冊獎勵、EXP、地圖返回、住宅取回與陸行鳥治療劑的相對路徑及可驗範圍。八份新引用的實體輸入及 21 個本機文件連結已複查。

[補冊回呼定位索引](expansion-handoff/optional-callback-index/STATUS.md) 將其餘五版 3,207 個腳本全數對回 R10。其中 3,150 個各有一對目標顯示與勾選回呼，57 個沒有直接註冊，保留逐筆證據。

蒼天 621 個補冊中 611 個有原生 GetTodoArgs，2,309 個索引能輸出兩個值，涵蓋 75 個同角色物品查詢。69264/1 另回四欄，10 個無直接回呼。[目標顯示重播](hw-base/optional-objectives/STATUS.md)。

蒼天 69264/1 的缺口已獨立核對：一般分支回四欄（同角色奶油黃染劑查詢量、2、5768、false），SEQ_0 分支回兩個零。原生 ToDoQty=1，不能代替回傳常數。[四欄驗證](hw-base/optional-objective-arity/STATUS.md)。

五版補冊中 3,038 任務的 10,472 個索引已能重播目標顯示。260 個已定位缺口含 213 個物品查詢與 40 個自訂目標；12 個未知入口與 57 個無直接回呼另列。[逐版數字與函式位置](expansion-handoff/optional-objective-args/STATUS.md)。

3,828 個補冊中有 3,761 個直接註冊 IsTodoChecked，13,066 個原生 ToDo 的勾選條件全數離線重播。另 67 個無直接回呼且無已列目標，繼承行為 OPEN。[逐版勾選依據](expansion-handoff/optional-objective-checks/STATUS.md)。

五版 213 個未解物品目標均已核對，其中 207 個回傳四欄，6 個回傳兩欄並要求 11 個額外查詢參數。852 次輸出比對、1,344 個錯誤反例通過。[物品目標](expansion-handoff/optional-item-objectives/STATUS.md)。

40 個自訂目標的函式與原生表列已驗，1,280 個 R10 內含輸入覆核。顯示只轉交同角色自訂方法的可信回值；實際工作槽來源仍 OPEN。[原生特殊目標](expansion-handoff/optional-custom-objectives/STATUS.md)。

[R10 路線與實機欄位清冊](reference/task25-route-coverage/STATUS.md)：4,260 個具名任務有 28,638 個路線步驟，979 個沒有；5,239 筆伺服器進度驗證均為 false。13 個副本驗收列的實機通關數均為 0。

補冊剩餘 19 個任務、31 個索引完成 883 個正反例；含 24 個直接回雙零的原生目標。67105 的每日補給及 70917 的雙計數仍須宿主提供。[特殊回傳與來源](expansion-handoff/optional-other-objectives/STATUS.md)。

六版補冊的原生、顯示、勾選集合均為相同的 13,066 組。4,013 個非零顯示案例仍未勾選，65,330 次錯角色等反例均回雙未知。[整套單一入口](expansion-handoff/optional-objective-catalog/STATUS.md)。

67279 看似只有接取和回報，原生場景實際要求向拉妮艾特交情書 2001806 一封。獨立候選防止靠交談跳過核銷，正式規則 18 組反例已驗。領取與扣除 OPEN。[原始證據與候選](hw-base/maple-letter/STATUS.md)。

蒼天 38 個兩站候選已逐筆核對。67747 正式接取後自然達 255，普通互動仍缺場景映射；分開重播場景 2 確認回覆可付 1,071 Gil 且只付一次，續接 67748。原版同場選擇 OPEN。[證據與清冊](hw-base/optional-talk-route/STATUS.md)。

蒼天兩站任務有 9 個要交指定事件物品。隔離重播 451 項通過，合成收據只給交件許可，沒有扣物品或發獎。實際取得時機、交易與持久化 OPEN。[交易清單與提案](hw-base/two-step-trades/STATUS.md)。

MEASURED-static。兩份 LVB 與 12 個 LGB 的圖層參照重核後，58、61 共用的 3 點只列別區，830 有 32 點只列別區、17 個空列。預設關閉的比對器通過 238 項合成重播。空列語意與首次出生點 OPEN。[首次入場補查](arr-base/entry-proof-round4/STATUS.md)。

67747 的前端點選、接取、回報與正式規則已在隔離副本接通，一次給 1,071 Gil。未解析的目標原可誤開接取場景，已在提案擋下。順序 INFERRED，換區與原版實機 OPEN。[驗證與整合條件](hw-base/relic-scene-route/STATUS.md)。

67748 正式接取後，在合成的可信事件下推進 1→2→255，驗完 20 個錯誤返回、25 組物品查詢、42 種職業。實際選場、水晶取得和扣除 OPEN，仍未領獎。[創造新武器交接](hw-base/relic-first-step/handoff.md)。

蒼天 26 筆核對後，11 筆有同一組場景角色，4 筆用正式規則結算，其中兩筆各增加 3 枚探險幣。另 7 筆停在預覽，未發獎。原版選場及額外效果 OPEN。[場景與背包差額](hw-base/two-step-scenes/STATUS.md)。

70058 的原生標點經 1053 的 9164247 指向 Map 80，兩個手動退出則都指往 147。1052 的戰場地標與 1053 的 NPC 幾乎重疊。177 項合成比對通過，實際返場與推進 OPEN。[進出場補查](arr-post/ultima-evidence/STATUS.md)。

六版補冊有 494 個兩站任務。蒼天另驗 26 個，其餘 468 個逐筆核對台服和 R10，112 個有同一組場景角色，69428 符合完整篩選但需職業 8–18。單看角色不足以認定流程。[靜態盤點](expansion-handoff/two-step-scope/STATUS.md)。

67820、67933 雖各標一個目標，實際交易分別需 5 與 15 個材料。67870 是選單。補核 84 筆缺件，隔離重播 753 項通過。職業對照、重接和真實扣除 OPEN。[交易與選單](hw-base/ordinary-trades/STATUS.md)。

5,239 筆具名任務中 42 筆直接列副本解鎖，39 筆可反查，3 筆空列 OPEN。另驗蒼天 5 個副本和天書奇談，6 筆正式結算後重開服務均能重算，30 項交叉查詢拒絕。入場及介面 OPEN。[原生交叉核對](hw-base/quest-unlocks/STATUS.md)。

補冊的掃描將 67748 單項試跑視為既有定義，原蒼天 621 筆會少 1 筆。另交[相容重播入口](expansion-handoff/stable-books/STATUS.md)，隔離修正後整本 5,239 筆雜湊不變，舊交談與 451 項交易驗證均吻合。原檔未改。

42 個具名職業中，19 個能走正式 JobData。67087 與 69428 的 84 組資格測試拒絕 62 組，22 組符合原生分類但缺正式職業。舊接取 ID 0 未改寫。[18,578 項核對與職業交接](expansion-handoff/class-job-identity/STATUS.md)。

新生 8 個兩站任務保持目標量 0，隔離正式服務已驗一次給獎。66543 回報須先有場景 3 的肯定選擇及合成到達證明。實際跨區及 66583 的門 OPEN。[零數量目標與轉場](arr-post/two-step-zero/STATUS.md)。

六版有 809 個任務具標點，2,085 條首尾跨區的查詢涵蓋其中 767 個任務。已驗 2,554 組查詢及 10,216 個反例。66543 可辨識神勇隊隊員，實際跳轉仍 OPEN。[路線及查詢](expansion-handoff/quest-link-markers/STATUS.md)。

R10 50 個任務的 71 個門互動已對回 4 個原生落點。70058 進入拂曉之間，66583 離開，兩方向同屬 212。隔離重播 71 筆合成抵達及 1,278 個反例，未推進任務。[方向與資料來源](arr-post/waking-sands-doors/STATUS.md)。

66711 現有規則首人即推進，五人獨立計數提案驗過全部 120 種順序。自合成 70058 第 255 段接兩個後續任務，重開後仍能區分進度，四種選項只付一次。實際觸發 OPEN。[五人對話與驗收](arr-post/five-sages/STATUS.md)。

新生五個三人對話都重現首人即推進。四筆按原生計數與現有場景驗完 24 種順序，含兩筆正式接取；66614 缺選場，拒絕推進。共 1,206 項離線檢查。[三人對話與未決項](arr-post/three-talks/STATUS.md)。

R10 追加核對 86 個不同任務與本機繁中名稱。14 份修補已在同一獨立副本共存，五人與三人對話共 11,682 項檢查與分開重播一致。仍未註冊或實機。[來源、修補順序與交接](reference/r10-task25-replay/STATUS.md)。

R10 的六個對話階段共 98 筆場景檔案列，沒有一筆同時對上目標階段、NPC 與區域。66614 的場景 16–18 在本機暫分到階段 2，階段 3 維持 OPEN。[樣本與衝突行號](arr-post/scene-dispatch-audit/STATUS.md)。

[六版對話重播](expansion-handoff/multi-talk-audit/STATUS.md) 以 282 個獨立進度驗 88 個多人階段，18 組有逐人目標但首人即前進，R10 列齊這 18 組的角色。新增 12 組待核對。共用目標的 70 組另列，未假定全部必談。

[十二組對話的原生計數](expansion-handoff/multi-talk-evidence/STATUS.md) 已核對 36 人，32 人有對應實例、2 人有現成選場。67248 缺實例、69987 有額外效果條件。尚未實機。

[65855 第 2 階段](arr-post/two-talks/STATUS.md) 新增預設關閉的兩人計數修補，兩種順序與獨立的第 7 階段合計 84 項規則檢查通過。第 3 到 6 階段仍未串接，實機 OPEN。

[65855 的中段物件](arr-post/65855-objects/STATUS.md) 核對 4 個調查點和另一個相距 0.3953 的物件，55 項離線身分檢查通過。第 3 至 5 階段的 Listener 衝突與第 6 階段的實際戰鬥入口仍 OPEN。

[67159 莫古靈的答覆](hw-base/mog-dialogues/STATUS.md) 原生五個欄位與 R10 第六位元組遮罩不同。120 種順序、重開與單次 485 Gil 合計 11,693 項離線檢查通過。場景與過場收據為合成。

[蒼天與其他版本的多人對話擺位](hw-base/multi-talk-placements/STATUS.md) 12 任務 36 人均在原生 Level、LGB 與 ENpcBase 核對。67248 四個搜尋標點另有四個實例，2,308 項合成檢查通過。

[多人交談的物品條件](expansion-handoff/multi-talk-items/STATUS.md) 核對 67189 和 68816 合計五個事件物品。255 會重用計數欄，265 項反例均拒絕，實際取得和扣除時機 OPEN。

[69987 最後的小憩](ew-base/effect-talk/STATUS.md) 回看原生指令，補上摘要漏掉的兩處 GetQuestBitFlag8 判斷。128 組合、9 個位置通過，選場與真實旗標寫入 OPEN。

[56 個目標的原生旗標](expansion-handoff/multi-talk-flags/STATUS.md) 更正先前只驗計數的限制。提示分支全讀旗標，16 人仍可重談。R10 有值的 52 筆遮罩均符合索引，3,001 項離線檢查通過。

[七組對話規則](expansion-handoff/multi-talk-rules/STATUS.md) 合併 22 人擺位、職業與旗標。74 種順序、7,110 項規則檢查通過。五組可由正式服務接取至目標段，另兩組限指定階段。

[多人對話交接](expansion-handoff/multi-talk-handoff/STATUS.md) 已將原生旗標檢查接回舊對話提案，合併十份修補、14 階段 340 種排列、5 筆正式服務重開。66614、67189、68816、69987 保留拒絕。

[68089 第 1 至 5 階段](sb-base/68089-route/STATUS.md) 補齊 727、621 的地圖事件判斷與兩場副本身分，294 項離線檢查通過。旗標條件本身無法證明勝利。

[68089 串接重播](sb-base/68089-replay/STATUS.md) 15 份修補同時套入獨立副本。以合成副本結果及場景回覆，正式服務從接取走到 68498，重送僅加一次 7,500 Gil，區域 621 風脈為 1／9。

任務 25 [地圖回呼增補](expansion-handoff/territory-branches/STATUS.md)逐筆核對 159 個位置。154 個有條件查詢，5 個缺少直接階段或唯一監聽列，8,791 項合成檢查通過。
更正 68089 的返區前提。第 2、4 階段的 SEQ_0 不能代入 SEQ_OFFER，且第 4 階段是否派送仍 OPEN。

任務 25 [返區服務補強](expansion-handoff/territory-dispatch/STATUS.md)以 3,021 組輸入比對 Python 與 C#，合計 6,379 次斷言。68089 缺證據不推進，合成重播仍可交件並接 68498。
修補只針對 68089 接進提案服務，其他任務只有條件查詢。真正的派送與常數仍 OPEN。

任務 25 [五版副本結果與返區](expansion-handoff/duty-return/STATUS.md)核對 73 個階段、71 個相鄰地圖條件與 3 個只有宣告的對應，通過 6,541 次合成檢查。
紅蓮 13 種候選只有 12 種能對上主線勝利條件。67881、69179 的最後一場後續仍 OPEN。

任務 25 [67881 與 69179 的最後一場](expansion-handoff/duty-finish/STATUS.md)從末場重播至接取 67882、69180。178 項檢查通過，69179 讓 814 風脈成為 1／9。
前表兩處無相鄰返區階段，下一個既有階段為 255。實際派送、移動與勝利仍 OPEN。

任務 25 [70430 最強威爪](dt-base/70430-current/STATUS.md)核對野外風脈 2818407、70431 任務風脈 2818399 與第 4 階段 CFC 832。73 個合成檢查通過。
原生回呼未見風脈前置，R10 的設定不決定實際准入。

任務 25 [70907 與 70481](dt-base/70907-return/STATUS.md)核實兩次返區的地圖與標點相同，依各自勝利憑據、階段及監聽槽區分。1,678 項合成檢查通過。
外區重入以 UI8AL 判斷，實際選場和移動仍 OPEN。

任務 25 [蒼天伊修加爾德 67205](hw-base/67205-route/STATUS.md)核對六個不同敵人擺位，共 720 種順序。接取人與第 2 階段的同名 NPC 不同。
兩個條件回呼均略過第 2 段，開放副本的提示不足以判定派送。交件與下一任務 67692 由同人接手。

任務 25 [R10 逐場啟用註記](reference/r10-duty-settings/STATUS.md)的 37 筆真、36 筆假均不能替代本機判斷。73 場中 48 場找到單一入口候選，69 場提案有退出點觀察。
73 份候選的 bosses 和 monsterGroups 均為空。實際戰鬥與勝利仍 OPEN，不改八人規則。

任務 25 [73 場首領身分](expansion-handoff/duty-identity/STATUS.md)查明既有 29 個區域遭遇檔與目標區域無交集。R10 與本機同區觀察對上 191 組全球 7.3 時期候選及 26 組只有後版的候選，5,065 次合成檢查通過。
CFC 38 的至尊無影為 15783 候選，90 的 4211 只見後版線索。生成點和勝利事件仍 OPEN。

任務 25 [73 場圖層](expansion-handoff/duty-layout-filters/STATUS.md)核實 75 個同區鍵。41 區共用場景，兩場各有雙鍵，809 項合成檢查通過。
CFC 60 的圖層 89848 與鍵 92165 吻合，實例數為零。32 筆舊資料沒有對應的台服擺位證據，保留 OPEN。

任務 25 [副本共用群組](expansion-handoff/duty-shared-groups/STATUS.md)從 8 個目標引用擴查 984 處，共 257 份 SGB、1,083 個實例。沒有直接標為 BattleNPC 的物件。
五場涉及 10 個未命名類型 70，缺少實際生成功能證據，維持 OPEN。

任務 25 [類型 70](expansion-handoff/duty-type70/STATUS.md)核實 5 份 LGB 的 23 個引用與 10 個子實例。LayerEntryType 的 70 為 ClickableRange，早期工具的 PrefetchRange 標記有誤。
沒有直接敵人擺位。實際互動與召喚仍 OPEN。

任務 25 [五版副本目標](expansion-handoff/duty-objective-roles/STATUS.md)比對 175 個目標及 295 個對話子列。末項有 6 個直接嵌入的名稱編號、20 個字面對應，2,102 個合成檢查通過。
CFC 656、676 依本機文字定位候選。47 場缺唯一對應，實機勝利均 OPEN。

任務 25 [副本共用服務](expansion-handoff/duty-service/STATUS.md)在 5,239 筆目錄下完成 7,098 次合成斷言。73 場停在 49 個交件、13 個對話、11 個後續戰鬥，未跳過後續。
服務重開和回覆過期各驗 71 場。缺可信紀錄拒絕，長期保管與實機派送 OPEN。

任務 25 [副本階段與附帶互動](expansion-handoff/duty-stage-links/STATUS.md)核對 73 場正式合併提案的任務整列雜湊。70 個額外互動與 4 個雙標點都未發現額外的完成數要求。
結果與返區皆維持 unresolved。重入提示不可代替勝利或派送。

[個人購地及房間資格](systems/housing/round25-prices/STATUS.md)　300 個門牌逐一核對，五區資格、抽選與直接購買共 8,647 項合成檢查通過。413 Gil 僅供重播，現價與轉籍軍銜仍 OPEN。

[八個機台擺位與場次結算](systems/gold-saucer/round25-event/STATUS.md)　核對原生位置、兌換與單次入場，合成結算 28 筆、重試 64 筆。實際入場費、判分及正式帳務 OPEN。

[末項與死亡紀錄](expansion-handoff/duty-evidence/STATUS.md)　同一個體出現、死亡、目標完整及獨立勝利均匹配才推進。2,165 項離線檢查，26 場合成返區、47 場拒絕。生成與實機勝利 OPEN。

[49 筆交件對照](expansion-handoff/duty-receivers/STATUS.md)　42 筆有直接標點、雙回呼與領獎場景候選。6 筆無結束回呼、1 筆僅範圍標點，待實機確認。

[交件與風脈對照](expansion-handoff/duty-aether/STATUS.md)　49 件中 11 件有風脈，9 件可進合成重播，5 件收件區與風脈區不同。另 2 件仍無可採用的交件證據。

[十組連續兩場](expansion-handoff/duty-double/STATUS.md)　505 項合成檢查，4 組到交件、5 組待交談、1 組另接單人戰鬥。兩場一致沿用首場實例識別時共用規則無法辨別，需另驗宿主紀錄。

[副本交件與風脈重播](expansion-handoff/duty-turn-in/STATUS.md)　3,712 項離線檢查，74 條路徑逐筆對回 Gil、固定與選擇物品，另確認 9 件風脈進度。7 件停在 255。真實派送與選項編碼 OPEN。

[副本後 13 個交談目標](expansion-handoff/duty-post-talk/STATUS.md)　6,003 次離線檢查，8 件一般、2 件附帶條件，2 件無直接回呼、1 件只有過場。收件 NPC 皆與交談角色不同。

[雙場入場與收據](expansion-handoff/duty-admission/STATUS.md)　452 項檢查含 315 次拒絕。10 組舊接取及 10 組完全相同的前場實例均擋下。實例不得重用是本機保守假設，真實生命週期待驗。

[70000 的單人戰鬥入口](ew-base/70000-follow/STATUS.md)　區域 960 的鳥是移動提示候選，1026 的芝諾斯為詢問戰鬥者，實際單人場為 1013。159 項檢查，戰鬥結果與第 6 段 OPEN。

[副本後交談服務](expansion-handoff/duty-talk-service/STATUS.md)　499 項檢查，10 個合成交談推進一段，3 個維持拒絕。場景選擇待驗。70284 接 1181，68610 接 759。

[70284 的兩場間隔](ew-base/70284-bridge/STATUS.md)　核實第 4 段的玩家地圖派送和場景 25 的開放訊息。1184 與 1164、1181 與 1168 均同名異區。R10 開關不足以決定進度。

[房產證書與室內目的地](systems/housing/round25-transition/STATUS.md)　45 張證書與 300 個門牌交叉核對，17,235 項檢查含 90 條購地至建造、進屋、倉庫流程。15 個室內目的地為推定，實機仍 OPEN。

[70284 兩場連續重播](ew-base/70284-service/STATUS.md)　231 項合成檢查，從 70283 的前置紀錄接取 70284，兩場、移動觀察、交談及 4 個選項逐一重播，再接 70285。戰鬥與場景派送仍 OPEN。

[68610 三個身分和門衛](sb-base/68610-follow/STATUS.md)　分別核對 759 的地圖事件與飛燕，再到 744 的收件者。歸燕館門衛提示同見場景 5、33，選場 OPEN。

[68610 接取與船夫](sb-base/68610-start/STATUS.md)　船夫場景 6 的五位繫結角色與兩個帝國河畔堡已分開核對。R10 略過第 2 段，本機第 2 段 786、第 3 段副本 778。

[68610 完整離線路線](sb-base/68610-service/STATUS.md)　從 68609 前置接取，經船夫、同名異區、副本、返區、飛燕與交件，重開接取 68611。152 項檢查，3,000 Gil 僅入帳一次。

[五版主線副本合併驗證](expansion-handoff/duty-batch/STATUS.md)　同一個隔離副本套 12 份修補，八套重播合計 14,814 項，逐項與個別結果相符。62 個任務逐站列出 R10 行號、已驗端點及交接限制。

[雙場入場及死亡的共同驗證](expansion-handoff/duty-paired-evidence/STATUS.md)　同一交易驗證兩項條件，224 項檢查。7 個首場有末項候選，3 個首場及全部 10 個第二場不放行。實機勝利仍 OPEN。

[品質修補與對照](expansion-handoff/duty-reward-quality/STATUS.md)　修正前版漏驗的品質。68005、68068、68080、70284 共 13 個高品質選項在舊入口落成普通品質，新提案 1,513 項檢查含重開、滿倉與拒絕，未動現有角色。

[交談後的五個收件者](expansion-handoff/contact-receivers/STATUS.md)　4 件可接合成驗證，2 件須跨區，3 件由同一位置接下一站。69985 無第 255 段接受與提示，維持 OPEN。

[三場首次進入前的實體](expansion-handoff/contact-duty-intro/STATUS.md)　8 個原生物件與 9 個任務階段交叉核對。68025 的場景 4 所示 20004 是另一場，排除。

[70907 的雙場入口](dt-base/70907-start/STATUS.md)　兩個原生入口、12 個繫結角色、14 個可選支援互動已核對。開放訊息與勝利分開驗收。

[對話後交件與下一站](expansion-handoff/contact-settlement/STATUS.md)　384 項合成檢查，8 條成功領獎路徑重開後接下一站。68025 全選項對數量與品質。69985 缺結束回呼，維持拒絕。

[737 件物品獎勵](expansion-handoff/quest-reward-quality-audit/STATUS.md)　349 件有可核對物品，364 件無物品，24 件品質或數量不明。969 個可核選項中有 432 個高品質。這是欄位核對，未驗證交件。

[開放訊息的原始呼叫](expansion-handoff/duty-open-messages/STATUS.md)　核對 2,019 個場景，補回經暫存器的五次呼叫。71 場相符，68025 衝突、67881 未見對應訊息。

[入口、支援對象與副本](expansion-handoff/duty-dawn-bindings/STATUS.md)　76 條引導關係，75 條可定位，74 個實體，涵蓋 73 場。另對 176 位支援角色，其中 138 位有唯一同區擺位。

[入場與選單核對](expansion-handoff/duty-physical-entry/STATUS.md)　8,018 項合成檢查，75 條可定位、1 條未定位拒絕。跨場替換與同入口不同選項都拒絕，提示不授予勝利。

[庭院雇員與證書](systems/housing/round25-staff/STATUS.md)　45 款成屋、六種姿勢、替換與使用後撤離不退證共 2,370 項隔離檢查。小中大上限各 1、2、3 人，公會宅、派遣限制及重登仍 OPEN。

[兩台機台追加挑戰](systems/gold-saucer/round25-challenge/STATUS.md)　礦脈探索與孤樹無援的四個擺位及三段難度共 12 組。156 次重載重試未重複收付。正式費用、分數倍率、計時與扣次規則 OPEN。

[背包容量預演](expansion-handoff/quest-item-plan/STATUS.md)　349 件任務的 1,093 條預演通過 37,866 項檢查。主目錄可處理 1,072 條，另 21 條需獨立容量補充。只試算，24 件證據不足仍保留。

[四條路線從接取到下一站](expansion-handoff/contact-complete/STATUS.md)　八條合成路徑、九次勝利與返區共 408 項檢查。68025 五選一保留品質，70907 區分兩次返抵 1312。場景派送、門與戰果仍待實機。

[五版副本合併重播](expansion-handoff/contact-batch/STATUS.md)　17 份修補在 6acba15 同一副本套用，13 組共 25,365 項。70284 另驗四選項重開後品質。舊發獎只留作負例，進出及戰果待實機。

[69985 圖層入口](ew-base/69985-gap/STATUS.md)　LGB 263336 的 9062515 對應物件 2012742、區域 956，距已知入口 6.4369。Level 表缺列，交件提示及受理仍 OPEN。

[奇蹟之子](dt-base/70481-receiver/STATUS.md)　第 7 段調查不能由第 6 段同一實體或無回應提示替代。第 255 段另到 1207 交件，下一站繫結順序相反。場景與抵達仍待實機。

[異界強者](shb-base/69313-receiver/STATUS.md)　813 兩次交談後須另到 819 向另一位水晶公交件。排除七個僅有圖層實體的配角與過場替身。69314 兩種選項匯入接取，派送待驗。

[僅核對已發生的 69985 進場](ew-base/69985-layout/STATUS.md)　290 項隔離測試。LGB 完整合成紀錄僅一組吻合，錯填 Level 七組均拒絕。未授權進場或推進，真實圖層啟用仍 OPEN。

[第二事件與收件](expansion-handoff/contact-sequel/STATUS.md)　從末場開始驗兩次事件和跨區交件，七條路徑、523 項檢查。69314 兩個選項與 70481 五選一重開正確，實際派送及調查仍 OPEN。

[為了圖拉爾的人民](dt-base/70415-contact/STATUS.md)　場景 22 與退場及下一站相符。第 5 段若呼叫原生受理與提示都會回假，派送與第 5 至 6 段推進仍 OPEN，不放寬拒絕。

[為了盟友](hw-base/67176-contact/STATUS.md)　21 與 24 各 16 條指令，只有文字鍵不同且內容完全相同。過場背景 433 與門衛、收件者所在的 419 須分開。維持拒絕。

[從接取到跨區交件及下一站](expansion-handoff/contact-journey/STATUS.md)　七條路徑、12 次勝利與返區、1,016 項隔離檢查。重現八筆後舊收據遺失，七次需核實歷史再領獎。正式持久保存與派送 OPEN。

[漆黑反叛者](shb-base/69190-contact/STATUS.md)　過場 2069 七位說話者和 844 的角色相符，30 句中有 19 句來自過場水晶公。場景 37 為候選，不能自動移到 351。

[62 件主線任務的合併結果](expansion-handoff/journey-batch/STATUS.md)　16 組共 27,194 項。73 場去重為 62 件，8 件接取至下一站、41 件驗到交件、13 件仍有缺口。68089 另案未計，實機皆 OPEN。

[封印之匙的同名實體](shb-base/68848-receiver/STATUS.md)　圖層 242995 支持 1031669／8051701。下一站發放者相距 0.92868，反而離標點更近。風脈屬野外，原定義 Level 仍留空。

[七件結束回呼](expansion-handoff/final-dispatch/STATUS.md)　644 件有雙分支，88 件缺結束分支，5 件未註冊。七件仍拒絕。69985 與 69987 同一收件實體，適合作最小實機對照。

[紅蓮解放者雙場串接](sb-base/68089-combined/STATUS.md)　19 份提案 345 項檢查，第二場由 727 進、返 621。四人互動重試後只領 7,500 Gil 一次，風脈 1／9。屬獨立副本，未列入前批統計。

[封印之匙的兩扇門](shb-base/68848-intro/STATUS.md)　互動與副本入口相距 2.29665，分屬 2009828 和 2009829。下一站換發起人和場景配角，R10 裡的支線提示未當成必要條件。

[封印之匙全程](shb-base/68848-service/STATUS.md)　82 項檢查含 70 次拒絕。兩門、同名發放人與交件人分開，領獎 4,493 Gil 一次。保留範圍原值和一般交件拒絕，未贈野外風脈。

[五版副本最新整合](expansion-handoff/ten-journeys/STATUS.md)　5a2e1b3 同一副本中 37 份修補、18 組、27,621 項。68089 與 68848 已同時重播。62 件分為全段 10、末段 41、缺口 11。原版實機全待驗。

[41 件前段與下一站](expansion-handoff/remaining-intros/STATUS.md)　101 段中角色 60、物件 15、範圍 4、未解 22。68836 和 69913 各須兩個前置。70065 與 70427 可優先補接取到下一站。

[海底遺跡群](ew-base/70065-intro/STATUS.md)　台服 12 處擺放與兩段三答選單核對通過。返區 1056 和渡船分開，選項限制 OPEN。

[祭司長固伏魯](dt-base/70427-intro/STATUS.md)　核對副本開放、交件與後續接取。四個選項與親信提示分開，地面風脈不視作任務獎勵。

[翻越靈峰](hw-base/67153-intro/STATUS.md)　原生文字與圖層可分出範圍內的等待物件和副本入口。實際等待判定與派送次序 OPEN。

[兩件直接進場](expansion-handoff/direct-start/STATUS.md)　5 條合成路徑 530 項檢查，兩件皆到下一件接取，四項選擇分開驗證。宿主紀錄與實機 OPEN。

[魔大陸的鑰匙](hw-base/67183-intro/STATUS.md)　確認選單預設拒絕，四段過場及任務風脈可獨立核對，排除兩條旁支及地面風脈。

[沉睡在禁書庫的論文](hw-base/67196-intro/STATUS.md)　場景 25 要求事件道具交易回報 1，26 領獎失敗須取消。論文發放和扣除仍 OPEN。

[廢王的黃金](sb-base/68500-intro/STATUS.md)　兩個範圍都涵蓋三個實體，已依台服任務內嵌參照對出兩個目標。無受理分支，動作與派送 OPEN。

[翻越靈峰重播](hw-base/67153-service/STATUS.md)　同一合成角色完成兩次通關和返區，另接 67154。211 項檢查含 169 次拒絕，風脈歸 398。

[鑰匙重播](hw-base/67183-service/STATUS.md)　168 項檢查含 143 次拒絕。三次對話、確認、CFC 88、5000 Gil 與 401 的一點任務風脈已離線重播。

[蒼天伊修加爾德](hw-base/67205-intro/STATUS.md)　同名導航系統幾乎重疊。兩次開放訊息可對上，第二段受理依據仍缺，保留 OPEN。

[星海的呼喚](hw-base/67768-intro/STATUS.md)　確認場景候選與三區角色。第二段及下一件發起缺直接受理回呼，保留 OPEN。

[禁書庫論文重播](hw-base/67196-service/STATUS.md)　183 項檢查含 12 組交易拒絕，先到區域 399，再回 463 交件，5000 Gil 和任務風脈各一次。

[廢王的黃金重播](sb-base/68500-service/STATUS.md)　171 項檢查含 149 次拒絕。核對兩處不同的調查動作、獨立的副本入口和交件後另行接取。

[聖龍的試煉](hw-base/67780-intro/STATUS.md)　核對物件 2006956、不同的兩個三答選單與下一段到達 569 的玩家事件。未自動跳段。

[十六件合併重播](expansion-handoff/sixteen-journeys/STATUS.md)　同一副本依序套 43 份修補、重跑 23 組，28,884 項檢查通過。16 件含前後段、35 件只驗末段、11 件 OPEN。

[險峻溪谷](hw-base/67878-intro/STATUS.md)　跨圖層角色、兩次建立與場景 12 的返區候選通過。R10 的停用標註僅提示機關待驗。

[呼喚土神之聲](hw-base/67881-intro/STATUS.md)　未解第五段有交易線索，需召喚用水晶兩份。物件排除與到達路徑另列，來源與消耗 OPEN。

[蒼天雙副本](hw-base/67205-service/STATUS.md)　兩個入口分別重播，共 258 項檢查含 228 次拒絕。無第 2 段受理證據就停在該段。實際生成與派送 OPEN。

[終結來臨](hw-base/67890-intro/STATUS.md)　石之家目的位置缺 Level 仍可由圖層核對。16 處擺放與 26 次建立，尚待玩家到達事件。

[乘風破浪](sb-base/68005-intro/STATUS.md)　登船選項和抵達 680 要分開驗，對照兩個區域事件及後續 13 次綁定，派送仍 OPEN。

[70278 探索地點](ew-base/70278-intro/STATUS.md)　四個範圍中最後一個已對到 2013357／9906229。日誌與返回 959 的先後仍待驗。

[星海的呼喚重播](hw-base/67768-service/STATUS.md)　207 項檢查含 171 次拒絕。三個對話選項分開驗，各得相同固定物品。第二段及下站受理仍為條件輸入。

[十八件合併重播](expansion-handoff/eighteen-journeys/STATUS.md)　合併 45 份修補與 25 組重播，29,349 項檢查。18 件條件式整段、33 件僅末段、11 件缺證。與實機分計。

[五版剩餘量](expansion-handoff/remaining-coverage/STATUS.md)　快照 9424bb3 有 62 件副本任務。其餘 675 站僅 67159 找到接取至領獎的整段重播，另 674 件待分類。

[詩的終章返區](hw-base/67781-report/STATUS.md)　返區判定查 418，兩段過場背景用 569。修正檢查中階段與角色的指令位置混用，兩回呼重跑通過。

[聖龍至詩的終章](hw-base/67780-service/STATUS.md)　18 組對話與獎勵組合，1,962 項檢查含 1,494 次拒絕。兩件各 18 次通關返區及領獎，另接 67782。

[五版副本逐件清單](expansion-handoff/twenty-journeys/STATUS.md)　46 份修補、26 組重播共 31,311 項檢查。20 件整段、31 件僅末段、11 件缺證，仍有 42 件待補。

[險峻溪谷重播](hw-base/67878-service/STATUS.md)　92 項檢查含 79 次拒絕，CFC 182 返 155，交件後獲 5000 Gil 與普通品質 16818 一件，另接 67879。

[水晶交易重播](hw-base/67881-service/STATUS.md)　240 項檢查含 217 次拒絕。兩份水晶要有宿主交易與扣除確認，CFC 60 勝利後直接交件。

[終結來臨重播](hw-base/67890-service/STATUS.md)　364 項檢查涵蓋兩個過場回答，分別核對 67890 和 67891 直接進入交件階段後的領獎。

[乘風破浪重播](sb-base/68005-service/STATUS.md)　452 項檢查，四條路徑分開確認登船、抵達和另接。三件高品質選項與一種普通品質各驗一次。

[多瑪王城回呼](sb-base/68060-intro/STATUS.md)　核對 19 個實體，確認 68061 以暫存器呼叫接取，等待物件和副本入口各自有獨立位置。

[多瑪王城重播](sb-base/68060-service/STATUS.md)　169 項檢查含 147 次拒絕。等待後分別認船夫和入口，CFC 241 勝利、玩家返區 614、交件獲 4,583 Gil，另接 68061。

[地下祭壇與共鳴](sb-base/68068-intro/STATUS.md)　兩個目標使用不同計數，玩家抵達 683 和 612 分開確認。核對 13 個綁定，風脈泉不能取代 2008200。

[終末焦土](sb-base/68680-intro/STATUS.md)　區分三個同名目標，確認 CFC 585 的入口與實例分區、玩家返回 759、下一件門衛與抵達事件分列。

[六個擊殺位置](sb-base/68080-intro/STATUS.md)　三組各兩個原生擺放都能由 BNpcBase 追到本任務。敵名、實際出現與擊殺歸屬仍 OPEN，下一件受理後可直接到交件段。

[終末焦土重播](sb-base/68680-service/STATUS.md)　82 項檢查含 71 次拒絕。CFC 585 返區後交件得 4,265 Gil，另接 68681，門衛移動同意不抵接取。

[地下祭壇重播](sb-base/68068-service/STATUS.md)　1,272 項檢查含 1,092 次拒絕。三答與四種獎勵組合均通過交件、另接 68069，首次共鳴與移動方式仍 OPEN。

[兩個任務物件](shb-base/ritual-objects/STATUS.md)　核對 23 個位置與四個接取回呼。兩件都有獨立副本入口與玩家返區檢查，操作成功仍須宿主提供。

[三組擊殺與兩次交件](sb-base/68080-service/STATUS.md)　3,883 項檢查含 3,300 次拒絕。三組各兩個不同擺放，20 組獎勵搭配及八種順序均通過，實際生成與歸屬 OPEN。

[靈光衛雙前置](shb-base/68836-intro/STATUS.md)　兩件前置都要成立。68836 受理與公告從第 3 段開始，前兩段要求獨立證據。場景 12 的三段過場依序出現，跳過條件 OPEN。

[2.0 實機支援](live-support/STATUS.md)　已讀主線 6f32a13 的 24 項需求與 E26-live1，先處理缺口與三城清單。後續資料片暫停，既有進度保留。

[編號與物件位置](live-support/targets/STATUS.md)　73 項重播通過，補 QB 35 和 13 個實例共 19 筆引用。區域 134 的七個實例有地圖擺放，無同號 Level，半徑保留空值。

[回報與交付](live-support/turn-in/STATUS.md)　193 項檢查。65948 的發獎只見於場景 100。66004 跨段計數歸零，台服門檻 3、主線 2。八件逐一核對，取得與扣物仍待驗。

[任務擺放與擊殺](live-support/field/STATUS.md)　196 項檢查含 74 次拒絕。兩個場次三個擺位按任務段落與成功觀察處理，區分 K1 與一般怪，去除重複物件並驗證交付。

[任務戰鬥與提示](live-support/battles/STATUS.md)　12 組條件觀察，296 個反例遭拒。兩把劍、四人交付與淡出分支有依據。六場的 30 個敵人位置都欠獨立名稱證據。

[物件與計數](live-support/objectives/STATUS.md)　504 項檢查，61 種排列。補測量器材、卵袋與救援目標。66039 的欄位寫 2、回呼要求 3，未自動結算。

[試驗載入與能力](live-support/catalog/STATUS.md)　21 項通過。可選隔離 65843、66039，保留 187 件正式清單。放棄與四個能力均未放寬。

[三城入門後各十站](live-support/cities/STATUS.md)　16 件列入、3 件試驗、11 件未列。第一場 66104 結束為 3 級，66131 要 4 級。逐站標出開關、缺口與觀察點。

[第一場直接證據](live-support/evidence.md)　參考實作分開選取與交談，有獨立事件清理。未找到拒絕換區後的直接恢復證據，三項台服成因 OPEN。

[2.0 實機支援交接](live-support/STATUS.md)　24 項完成核對。八份提案一併套入隔離副本，987 項規則檢查、130 項交易條件與 12 組戰鬥觀察通過。未更動實機程式，三項成因 OPEN。

[五版副本 28 件合併](expansion-handoff/twenty-eight-journeys/STATUS.md)　54 份修補、34 組重播通過 37,865 項檢查。62 件中 28 件整段、23 件只驗末段、11 件缺證。

[奇坦那神影洞重播](shb-base/68876-service/STATUS.md)　146 項檢查含 125 次拒絕。互動後以六筆同場目標、勝利與玩家返回 817 為條件，交件獲 4,384 Gil、任務風脈一次，另接 68877。

[美餐一頓](shb-base/68856-intro/STATUS.md)　門與入口分開，657、658 共用文字不能辨別勝利。68856 受理要獨立證據，下一件依槽 3、0、1、2 綁定，任務與野外風脈分列。

[靈光衛重播](shb-base/68836-service/STATUS.md)　145 項檢查含 126 次拒絕。雙前置與前兩段宿主確認各自驗證，六個目標、三段過場、4,663 Gil 與另接通過。

[我在這裡沉睡重播](shb-base/69157-service/STATUS.md)　150 項檢查含 129 次拒絕。張望、六筆同場目標、返回 815、交件得 4,580 Gil 及一次任務風脈，再另接 69158。

[起始與終結之光](shb-base/69314-intro/STATUS.md)　兩答匯入同一接取，兩個玩家抵達分別查 931、819。衛兵在 819，兩次詢問相同，不能證明玩家已進區。

[美餐一頓重播](shb-base/68856-service/STATUS.md)　137 項檢查含 124 次拒絕。開門與入場分列，合成勝利、玩家返區、交件得 3,290 Gil，另接 68857。

[潛入更深處](shb-base/69305-intro/STATUS.md)　23 個實例、六個目標、七次場景建立，確認離開 918 到 814 的傳送。反向重返 918 缺直接綁定。

[熄滅最後的光](shb-base/69179-intro/STATUS.md)　核到兩場依序 659 和 666，第 4 段另驗返區，風脈獎勵歸區域 814。第二場末項缺證，保留拒絕。

[起始與終結之光重播](shb-base/69314-service/STATUS.md)　兩答分開通過 282 項檢查，含 246 次拒絕。兩場各經 931 和 819 抵達，交件得 3,575 Gil，另接 69315。

[潛入更深處重播](shb-base/69305-service/STATUS.md)　171 項檢查含 156 次拒絕，六項目標、返 918、結算、回到 814 另接。返程反向綁定與同名個體仍缺證。

[第二場末項缺證](shb-base/69179-boundary/STATUS.md)　第二場 CFC 666 缺 ContentTodo，四個同名個體無法唯一配對。保留既有拒絕，不退回只看勝利訊號。

[34 件共用副本](expansion-handoff/thirty-four-journeys/STATUS.md)　同一份 102f934 副本套用 61 份提案。40 組共 38,896 項檢查通過，前 34 組與上次摘要一致。

[住在宮殿的隱者](shb-base/69210-contact/STATUS.md)　台服確認同人同地接續。場景 16 發獎成功後有獨立提示，仍缺 255 受理，維持 OPEN。

[三城實機清單修正](live-support/cities-review/live-batch.md)　取代前版。補 65938 物件、65645 未列、試驗存檔副本限制、66086 詢問順序及三城出口。30 站待驗。

[師徒情深](shb-base/69547-intro/STATUS.md)　三區 21 個圖層實例。R10 遺漏的第 5 段由台服回呼驗出，接任與交件雖同人仍分槽。

[戰火燎原](shb-base/69598-intro/STATUS.md)　確認八個綁定與三選一共用的完成分支。Dawn 選單與交件分開，候選擺放 OPEN。

[戰火燎原重播](shb-base/69598-service/STATUS.md)　三選分別重播，共 528 項含 480 次拒絕。三人分別只取得一件魔晶石再接下一站。

[師徒情深重播](shb-base/69547-service/STATUS.md)　202 項檢查含 180 次拒絕。三段交談、六個目標、回到 399、交件得 4,000 Gil 並同人另接。

[36 件共用副本](expansion-handoff/thirty-six-journeys/STATUS.md)　同一份 cd4cb18 副本、64 份修補、42 組共 39,626 項檢查。先前 40 組摘要相同。

[追尋阿珠達雅的蹤跡](ew-base/70128-intro/STATUS.md)　17 個實例，解出腳本 0.2 六次角色建立。五個同文詢問只有場景 7 明示取消。

[燃燒的天空](ew-base/69945-intro/STATUS.md)　核實 Warp 131403 目的點只有圖層、兩次到達與另接。三區及四種獎勵分開驗。

[追尋阿珠達雅的蹤跡重播](ew-base/70128-service/STATUS.md)　225 項檢查，203 次拒絕。場景 2 和 3、到 1056、12 和 13 分開驗，返區交件得 5,572 Gil。

[神之門](ew-base/69931-intro/STATUS.md)　兩個靠近的救援隊員屬不同層。等待與第 3→4 段缺同場回執，不支援自動推進。

[拂曉出征](ew-base/69913-intro/STATUS.md)　21 個實例，雙前置、九次建立、六項目標。首領名不同且無原生實體對應，保留 OPEN。

[風的領域](ew-base/70133-intro/STATUS.md)　發現路線少兩次抵達、兩物件不同。台服間接受理在下一件 PC 1226–1228。

[燃燒的天空重播](ew-base/69945-service/STATUS.md)　912 項含 828 次拒絕。開門與兩次抵達分開驗，四條獎勵路線各自返區交件另接。

[風的領域重播](ew-base/70133-service/STATUS.md)　兩種回答分開跑過 336 項，含 296 次拒絕。確認乘坐與到達分開，返區得 3,718 Gil，接取 70134。

[拂曉出征重播](ew-base/69913-service/STATUS.md)　三答各驗雙前置與六項目標，533 項含 484 次拒絕。第 0 段資格和同場勝利另證。

[2.0 實機支援入口](live-support/README.md)　請用修正後的三城清單。6f32a13 到 f441f23 的 Runs、data、config Git 樹一致，前端診斷另計。

[40 件共用副本](expansion-handoff/forty-journeys/STATUS.md)　70 份提案、46 組、41,632 項檢查。與前次 42 組結果一致，新增四件曉月。

[氣息的真相](ew-base/70210-intro/STATUS.md)　同一角色在場景 6 建立兩次。兩個問句指令相同，三選一與後續換人另接分開。

[打開昏暗之門前的準備](ew-base/70272-intro/STATUS.md)　核對 16 個 QuestDefineClient 子列及兩處 unresolved。第五段不能用演出綁定者代替交談對象，留待實機。

[氣息的真相重播](ew-base/70210-service/STATUS.md)　522 項含 456 次拒絕。三個獨立角色各領 5,184 Gil 和一件選獎，再換人另接。

[墮入黑暗跨區](ew-base/70278-continuation/STATUS.md)　同名同座標的傳送物件與任務物件分屬不同圖層。核對兩次返程、四條鏡頭與受理。

[墮入黑暗重播](ew-base/70278-service/STATUS.md)　三種選獎各自跨區與另接，654 項含 612 次拒絕。實際順序與圖層啟用仍待驗。

[42 件共用副本](expansion-handoff/forty-two-journeys/STATUS.md)　同一份 95aacca 副本套用 72 份修補，48 組共 42,808 項。另列剩下 20 件的證據缺口與黃金順序。

[最強威爪](dt-base/70430-intro/STATUS.md)　五名同名艾倫維爾在不同位置與監聽槽。另核封之試煉綁定順序及風脈歸屬。

[最強威爪重播](dt-base/70430-service/STATUS.md)　220 項含 198 次拒絕，五個同名實例不得互換，4,055 Gil 交件，另接下一件。

[黃金晨輝](dt-base/70462-intro/STATUS.md)　三區 12 個實例。原路線缺兩次到達，台服另查兩段。場景 8 與 30 詢問不同。

[兩場連續的證據缺口](dt-base/dual-duty-boundary/STATUS.md)　兩場任務均到第二場欠終局目標。八人設定照舊，只留末段獨立驗證，不以入場取代死亡。

[古魯加的冒險](dt-base/70782-intro/STATUS.md)　三人共用一個範圍標記，實體、話題物品和旗標各異。三槽交易與實際核銷分開。

[黃金晨輝重播](dt-base/70462-service/STATUS.md)　175 項檢查含 155 項拒絕。等待、1219 抵達、CFC 831 的六個目標與勝利、1191 返區分別驗過，領 3,000 Gil 後另接 70463。

[通往黃金鄉的道路](dt-base/70445-intro/STATUS.md)　核對 30 個擺放、兩條演出路線重合的最後三點與六項目標。主線風脈 2818429 和兩件支線分開，演出不授予飛行權。

[16 件短主線](expansion-handoff/short-main/STATUS.md)　核對 32 個端點及 48 處方法讀取。67204 為地點物件且領獎和完成分場，另有 69298、70062 同樣缺交談回呼。

[通往黃金鄉的道路重播](dt-base/70445-service/STATUS.md)　231 項檢查含 206 項拒絕。六目標、勝利、返區各自驗，領 1,343 Gil 並讀取風脈 2818429。70446 只接到 255，未領獎。

[古魯加的冒險重播](dt-base/70782-service/STATUS.md)　1,380 項檢查含 1,272 項拒絕，六種順序取得 18 筆並各自完成交易、勝利、交件和另接。回條過期缺證時拒絕。

[新的黎明交件](dt-base/70446-service/STATUS.md)　合併 274 項檢查含 245 項拒絕。比前站重播多 43 項，兩件合計 2,463 Gil。未把場景 4 當成受理或交件。

[五版 46 件合併重播](expansion-handoff/forty-six-journeys/STATUS.md)　同一份 cad0c9d 副本套用 78 份修補。52 組共 44,814 項，含黃金四件的 2,006 項。另列 16 件缺口。

[五版 737 站證據](expansion-handoff/route-coverage-737/STATUS.md)　副本 46 件條件式整段、5 件只驗末段、11 件缺證。其餘可追到 4 件領獎、40 件只驗接取、631 件本批未分類。

[龍詩之始、皇都騷動](hw-base/67171-service/STATUS.md)　四條雙任務路線 336 項檢查，含 256 次拒絕。各領 761、681 Gil，三種高品質裝備與五枚普通銀幣分別驗過。

[真正的變革、追尋新蠻神](hw-base/67177-service/STATUS.md)　五種選單輸入、十次交件共 370 項檢查，含 310 次拒絕。選單取消歸第三分支，整場中止不入帳。

[集信念於胸中、振翅高飛](hw-base/67185-service/STATUS.md)　兩個獨立角色通過 120 項檢查，含 108 次拒絕。兩處希德分開核對，地點物件須分別確認場景 2 領獎與場景 3 完成。

[紅蓮四件短主線](sb-base/short-main-service/STATUS.md)　1,730 項檢查含 1,262 次拒絕。67997 缺任一前置均拒絕。67990 到 67997 的 20 種選獎組合及 68044 的四種選獎均驗過。

[回家的路、嶄新的冒險與拯救烏克・拉瑪特](expansion-handoff/short-final-service/STATUS.md)　21 條路線通過 945 項檢查，含 630 次拒絕。四種選獎、十六條演出回答與四人綁定分開驗。

[五版 737 站更新](expansion-handoff/short-coverage-737/STATUS.md)　比前版新增 13 件領獎證據，3 件驗至另接。另有 40 件僅接取和 618 件本批未分類。

[雲間身影、來自北方之人、製造乙太撞角](hw-base/three-returns/STATUS.md)　791 項檢查含 664 次拒絕。三個張望實體各自計數，六種順序共 18 次有效互動。另驗迷你希德及跨區對話。67154 交件派送仍 OPEN。

[蒼天後續五件](hw-base/five-returns/STATUS.md)　5,155 項檢查含 4,375 次拒絕。34 條合成路線各領獎一次。兩個範圍標記另核對實體，67879 第 2 段派送仍 OPEN。

[紅蓮四件證據](sb-base/four-evidence/STATUS.md)　核對 15 筆目標、3 個擺位及 12 個選項，68026 AL 與 68069 固定品質 OPEN。

[黃金港與多瑪](sb-base/harbor-doma/STATUS.md)　1,041 項檢查，759 次拒絕。六條合成路線領獎，含五次抵達及十次選單。

[漁村三人救援](sb-base/village-rescue/STATUS.md)　2,328 項檢查，1,896 次拒絕。六種順序各測四個獎勵，24 條條件式路線領獎。

[溫暖的款待](sb-base/hospitality/STATUS.md)　2,934 項檢查、2,196 次拒絕。缺品質 18 次全拒絕，另驗 18 條合成結算。固定品質 OPEN。

[紅蓮後續五件](sb-base/post-five/STATUS.md)　816 項檢查，700 次拒絕。七條路線、九次確認、四次選單與兩次抵達。

[暗影七件後續](shb-base/seven-returns/STATUS.md)　1,512 項檢查，1,300 次拒絕。11 條合成路線領獎，含五次抵達、七次選單與七次確認。

[提督的決意](shb-base/captains/STATUS.md)　1,930 項檢查，1,390 次拒絕。兩個順序乘五個獎勵，十次中途重開後完成。

[山路與妖精驅散](shb-base/mountain-pass/STATUS.md)　588 項檢查，480 次拒絕。三種回答均驗至領獎，狀態取得與山路實機 OPEN。

[曉月四件交談](ew-base/four-returns/STATUS.md)　824 項檢查、672 次拒絕。七條路線核對交件，含兩次選單、十一次確認。

[兩件同行](ew-base/companions/STATUS.md)　6,514 項檢查，5,810 次拒絕，25 條條件式路線交件。

[曉月兩件物件](ew-base/two-objects/STATUS.md)　5,908 項檢查、4,580 次拒絕。70129 測 24 種順序，70211 四次結算需額外合成演員證據，仍 OPEN。

[黃金六件後續](dt-base/six-returns/STATUS.md)　5,967 項檢查、5,022 次拒絕，25 條合成路線。70428、70431 核到領獎，另四件待補證。

[737 站與 618 件待辦](expansion-handoff/returns-737/STATUS.md)　40 件僅接取改列 34 件條件式領獎、6 件待補證，618 件按階段分類。

[蒼天十一件交談](hw-base/eleven-talks/STATUS.md)　3,400 項檢查、2,703 次拒絕，31 條合成路線與 14 次部分進度重開。

[紅蓮十四件交談](sb-base/fourteen-talks/STATUS.md)　9,687 項檢查、7,659 次拒絕，79 條合成路線，含 72 次部分進度重開。

[三版十五件交談](expansion-handoff/fifteen-talks/STATUS.md)　3,465 項檢查、2,682 次拒絕。37 條合成路線，69174 的兩次 QB192 結果另列待補證。

[三段與多段交談索引](expansion-handoff/talk-coverage/STATUS.md)　40 件三段主線 39 件核至條件式領獎，1 件缺戰鬥實證。另列 85 件的任務戰鬥、交易與物件。

[蒼天多段交談](hw-base/multi-talk/STATUS.md)　7,975 項檢查，含 6,119 次拒絕。56 次合成領獎，17 件核到條件式結算，另 2 件仍缺戰鬥實證。

[紅蓮多段交談前段](sb-base/multi-talk/STATUS.md)　11,464 項檢查，含 9,050 次拒絕。69 次合成領獎，含 68035 四人交談的 24 種順序。

[紅蓮多段交談後段](sb-base/multi-talk-late/STATUS.md)　19,181 項檢查，含 14,441 次拒絕。97 次條件式結算，含 54 次多人交談排列與獎品組合。

[漆黑多段交談](shb-base/multi-talk/STATUS.md)　63,750 項檢查，含 34,690 次拒絕，205 次合成領獎。14 件核至條件式結算。69151 的位置啟用及 69172 問答仍待補證。

[曉月多段交談](ew-base/multi-talk/STATUS.md)　12,001 項檢查，含 6,602 次拒絕，55 次合成領獎。8 件核到條件式結算，另 3 件缺啟用、效果或物件派送證據。

[黃金多段交談](dt-base/multi-talk/STATUS.md)　8,954 項檢查，含 4,984 次拒絕，43 次合成領獎。12 件核至條件式結算，70468 品質與 70909 角色仍待補證。

[多段交談總表](expansion-handoff/multi-coverage/STATUS.md)　85 件分為 76 件條件式領獎、9 件待補證。64 件物件任務共 147 處引用，79 處補到唯一候選，14 處有雙監聽列。

[2.0 第二輪補缺口](arr-base/round2-fixes/STATUS.md)　新版 25 份與測試、職業、兩站在副本合驗。起始職業 Lv3 交件前至少 110/300 才到 Lv4。5–15 級 28 件條件通過、5 件 OPEN。

[蒼天物件任務](hw-base/object-routes/STATUS.md)　26,561 項檢查，含 14,966 次拒絕、103 次合成領獎。9 件核到條件式結算，67175 戰鬥及 67201 位置與移動仍待補證。

[紅蓮物件任務](sb-base/object-routes/STATUS.md)　43,186 項檢查，含 19,749 次拒絕、83 次合成領獎。8 件核至條件式結算，68172、68483 的取得量及 68014 啟用位置仍待補證。

[漆黑前段物件](shb-base/object-routes/STATUS.md)　15,126 項檢查，9,484 次拒絕，57 組合成路徑各結算一次。

[漆黑後段物件](shb-base/object-reports/STATUS.md)　44,299 項檢查，25,245 次拒絕，121 組合成路徑各結算一次。

[漆黑特殊物件](shb-base/object-conditions/STATUS.md)　68872、69185 核對 174 組條件，兩件 OPEN。

[曉月物件與選單](ew-base/object-routes/STATUS.md)　27,052 項檢查、16,473 次拒絕，109 組合成路徑各結算一次。

[曉月分支物件](ew-base/object-branches/STATUS.md)　72,507 項檢查、45,108 次拒絕，254 組合成路徑各結算一次。

[黃金物件](dt-base/object-routes/STATUS.md)　8,895 項檢查、5,396 次拒絕，31 組合成路徑各結算一次。

[五版物件總表](expansion-handoff/object-coverage/STATUS.md)　53 件條件式結算、11 件待補證。新增 68829、68852、69971、69996 四件待補證。

[蒼天抵達與交易](hw-base/arrival-routes/STATUS.md)　1,557 項檢查、904 次拒絕，四件移動與一件交付共九次合成領獎。

[移動段核對](expansion-handoff/arrival-coverage/STATUS.md)　18 段有單一同區標記且無其他已知歧義，29 段尚有其他條件。

[蒼天後段抵達](hw-base/arrival-late/STATUS.md)　474 項檢查、287 次拒絕，兩條合成路徑各結算一次。

[紅蓮抵達](sb-base/arrival-routes/STATUS.md)　21,265 項檢查、11,851 次拒絕，76 組合成路徑各結算一次。

[漆黑抵達](shb-base/arrival-routes/STATUS.md)　6,434 項檢查、3,878 次拒絕，20 組合成路徑各結算一次。

[曉月抵達](ew-base/arrival-routes/STATUS.md)　2,806 項檢查、1,695 次拒絕，14 組合成路徑各結算一次。

[黃金抵達](dt-base/arrival-routes/STATUS.md)　6,036 項檢查、3,431 次拒絕，21 組合成路徑各結算一次。

[五版抵達與交易](expansion-handoff/transfer-coverage/STATUS.md)　核對 18 個移動段與一件交付，另列 74 段交易線索。

[蒼天交件](hw-base/trade-routes/STATUS.md)　264 項檢查、162 次拒絕，兩件各完成一次合成領獎。

[紅蓮交件](sb-base/trade-routes/STATUS.md)　61,221 項檢查、34,253 次拒絕，128 組合成路徑各結算一次。

[漆黑交件](shb-base/trade-routes/STATUS.md)　20,009 項檢查、12,165 次拒絕，56 組合成路徑各結算一次。

[曉月交件](ew-base/trade-routes/STATUS.md)　216 項檢查、131 次拒絕，一條合成路徑結算一次。

[黃金商人交件](dt-base/trade-routes/STATUS.md)　528 項檢查、312 次拒絕，兩種答案各結算一次。

E26-live2　核對 b6b1cf8 僅 65939 第 2 段兩個 completesStep 與移除 2001260 位置 3929792。投影保留舊版及本次兩個確切雜湊，另測未知輸入拒絕。

5,239 件目錄　0ec1949 與 656efaf 逐件比對只有 65939 不同。共用驗證接受兩個已核對的整份雜湊，保留原有 73 個副本結算端點核對。

[黃金五件收集](dt-base/70476-delivery/STATUS.md)　3,068 項檢查、1,100 次服務拒絕。四組合成路徑各領獎一次，另驗全部 120 種物件順序。

[第二場後移動與交件合驗](expansion-handoff/live2-transfers/STATUS.md)　12 組提案、32 件任務，123,878 項檢查、70,169 次拒絕，335 組合成結算。

[事件圖層核對](expansion-handoff/event-layouts/STATUS.md)　110 筆物件引用中 49 筆已對上，59 筆新增候選，兩筆為跨區。

[黃金物件跨區](dt-base/70835-transfer/STATUS.md)　1,250 項檢查、700 次拒絕，五個獎品各驗一次合成結算。

[月面跨區與幻影](ew-base/69932-transfer/STATUS.md)　1,956 項檢查、1,242 次拒絕，三個擊倒實例六種順序各結算一次。

[蒼天三組遭遇](hw-base/encounter-routes/STATUS.md)　15,234 項檢查，9,282 次拒絕，48 次合成結算。三件各跑六種排列，涵蓋所有選獎。

[紅蓮四件遭遇](sb-base/encounter-routes/STATUS.md)　11,999 項檢查，7,099 次拒絕，55 次合成結算。含 18 種選獎，未啟用。

[漆黑兩處採集與遭遇](shb-base/encounter-routes/STATUS.md)　2,252 項檢查，1,468 次拒絕，8 次合成結算。

[68834 三處張望](shb-base/68834-watch/STATUS.md)　833 項檢查，527 次拒絕，兩種看護人交談順序各結算一次。

[68845 任務道具](shb-base/68845-event-item/STATUS.md)　2,026 項檢查，1,306 次拒絕，兩處順序乘四組候選槽共八次合成結算。

[69153 物資](shb-base/69153-supply/STATUS.md)　20,427 項檢查，13,371 次拒絕，六組路線乘四種選獎共 24 次合成結算。

[曉月三件搜尋與遭遇](ew-base/encounter-routes/STATUS.md)　3,879 項檢查，2,423 次拒絕，涵蓋七個選單選項的 12 次合成結算。

[70208 四處調查](ew-base/70208-four-sites/STATUS.md)　7,763 項檢查，4,683 次拒絕，四種輪換順序乘五個選獎共 20 次合成結算。

[69929 瀕死道具](ew-base/69929-field-item/STATUS.md)　2,367 項檢查，1,503 次拒絕，四種輪換順序各結算一次。

[黃金栽培者與遭遇](dt-base/encounter-routes/STATUS.md)　15,940 項檢查，9,904 次拒絕，38 次合成結算。70467 的八個綁定位置須獨立確認。

[蒼天兩件巡查](hw-base/patrol-search/STATUS.md)　13,948 項檢查，8,620 次拒絕，42 次合成結算。Windows 測試檔案替換重試一次，不計中斷例。

[67989 任務戰鬥](sb-base/67989-battle/STATUS.md)　2,756 項檢查，1,656 次拒絕，兩個擊倒順序各驗五個選獎。合成測試檔替換重試一次。

[68030 救援](sb-base/68030-rescue/STATUS.md)　7,907 項檢查，4,827 次拒絕，兩種擊倒順序、兩個回答和五種選獎共 20 次合成結算。合成測試檔替換重試兩次。

[68017 海盜救援](sb-base/68017-pirate/STATUS.md)　15,093 項檢查，9,461 次拒絕，32 次合成結算。合成測試檔替換重試兩次。

[紅蓮雙遭遇](sb-base/double-patrol/STATUS.md)　14,580 項檢查，8,640 次拒絕，40 次合成結算，未重試。

[68040 五處狩獵](sb-base/68040-hunt/STATUS.md)　25,926 項檢查，16,685 次拒絕，五處取三處的 60 種排列輪用五個選獎。測試檔重試一次。

[68819 交件與敲門](shb-base/68819-sites/STATUS.md)　5,796 項檢查，3,960 次拒絕，12 次合成結算，未重試。

[69149 雙範圍](shb-base/69149-ranges/STATUS.md)　26,953 項檢查，18,205 次拒絕，兩題各三個選項乘六種物件順序共 54 路。測試檔替換重試四次。

[69171 兩次遭遇](shb-base/69171-encounters/STATUS.md)　617 項檢查，401 次拒絕，兩個擊倒排列均結算，未重試。

[68865 物資](shb-base/68865-supplies/STATUS.md)　7,014 項檢查，4,974 次拒絕，12 次合成結算，未重試。

[68830 職業分支](shb-base/68830-branch/STATUS.md)　5,759 項檢查，3,847 次拒絕，16 次合成結算，測試檔替換重試兩次。

[70467 補表](dt-base/70467-bindings/STATUS.md)　QuestDefineClient 補表八筆與 Level、場景、監聽槽相符。原提案仍關閉。

[68017 數量修正](sb-base/68017-amount/STATUS.md)　15,541 項檢查，9,909 次拒絕，32 次合成結算，未重試。替代 68017-pirate，不新增任務數。

[67989 勝利回執](sb-base/67989-receipt/STATUS.md)　2,906 項檢查，1,806 次拒絕，含 150 次回執拒絕，10 次合成結算，未重試。替代 67989-battle。

[68040 交件快照](sb-base/68040-trade/STATUS.md)　27,006 項檢查，17,765 次拒絕，60 次合成結算，未重試。替代 68040-hunt。

[68030 交付回執](sb-base/68030-receipt/STATUS.md)　8,147 項檢查，5,067 次拒絕，20 次合成結算，未重試。替代 68030-rescue。

[五版補充參數](expansion-handoff/extra-symbols/STATUS.md)　43 件、480 個符號，444 個直接讀取，三件角色缺口有 19 個對應。未調整結算數。

[70211 補證](ew-base/70211-bindings/STATUS.md)　1,184 項檢查，908 次拒絕，含 32 次跨區及 16 次角色拒絕。四個選獎均通過。

[70783 補證](dt-base/70783-bindings/STATUS.md)　406 項檢查，358 次拒絕，兩種後段 BH 值均通過合成結算。

[70909 補證](dt-base/70909-bindings/STATUS.md)　726 項檢查，453 次拒絕，三個選項各通過一次。

[五版巡查合驗](expansion-handoff/patrol-coverage/STATUS.md)　32 份路線與九份依賴合驗，50 條編譯後路線一致，1,582 次異路線查詢均拒絕。737 件不重複。

[五站位置](expansion-handoff/active-locations/STATUS.md)　四位交件 NPC 有 Level，70908 只有圖層。實際啟用待測。

[70468 品質](dt-base/70468-quality/STATUS.md)　712 項檢查、404 次拒絕。兩種回答各驗 NQ、HQ，實際品質仍 OPEN。

[北境回執](hw-base/northern-receipts/STATUS.md)　379 項檢查、280 次拒絕，其中 62 次核對回執。兩件各驗一次勝利、返程與結算。

[67175 戰後交件](hw-base/67175-receipt/STATUS.md)　306 項檢查、204 次拒絕，其中 15 次核對回執。重開服務後僅結算一次。

[69544 三次擊殺](shb-base/69544-route/STATUS.md)　6 種擊殺順序 × 3 種回答 × 4 種獎勵，共 72 次領獎、22104 項檢查及 13032 次拒絕。

[69308 六選三](shb-base/69308-route/STATUS.md)　120 條有序路線、56767 項檢查、36606 次拒絕。四項獎勵輪替各 30 次。

[69212 調查與交付](shb-base/69212-route/STATUS.md)　6 個順序、18 處調查、6 次交付，1425 項檢查、1233 次拒絕。

[68822 監聽](shb-base/68822-listeners/STATUS.md)　核對兩段共用物件、交換、三個候選及道具使用範圍。實際落點與消耗 OPEN。

[黃金再次對話](dt-base/repeat-talk/STATUS.md)　1518 項檢查、838 次拒絕，含 18 次跨段檢查，四條路線結算。

[69308 數量](shb-base/69308-count/STATUS.md)　核對場景 59 的勝、平、敗邊界。未確認交易扣量。

[70207 再次對話](ew-base/70207-repeat/STATUS.md)　四組影片旗標、764 項檢查、652 次拒絕，含 96 次回執拒絕。

[69172 問答](shb-base/69172-score/STATUS.md)　243 組答案對應 183 條不同首終點，97 條達標、86 條取消。另驗 91 個重問位置。任務進度 OPEN。

[68829 筆記](shb-base/68829-choice/STATUS.md)　第 2 答不取消，另兩答取消。2002717 的使用目標為 5010000。商品取得與道具扣除 OPEN。

[五版明細合驗](expansion-handoff/receipt-coverage/STATUS.md)　50 份修補合驗，40 套、61 條定義符合，2419 次跨路線拒絕。累計 298 件條件式領獎。

[三件明細重播](shb-base/field-visits/STATUS.md)　69212、69308、69544 各一次完整結算。11 個核對點共 266 項檢查、106 次拒絕，其中 24 次單筆事件不符。

[69172 作答回執](shb-base/69172-receipt/STATUS.md)　1648 項檢查、114 次拒絕。97 條達標、86 條取消，另驗一條完整領獎。

[69174 戰鬥回執](shb-base/69174-receipt/STATUS.md)　兩個回答各驗一次勝利、返程與結算。310 項檢查，218 次拒絕含 70 次回執拒絕。

[69971 搜尋同步](ew-base/69971-sync/STATUS.md)　四段各三個候選，81 條路線、6804 項檢查、4860 次拒絕。正確物件仍 OPEN。

[70070 交件物件](ew-base/70070-flags/STATUS.md)　四組旗標 × 五種獎勵，4160 項檢查、2340 次拒絕，其中 20 次領獎失敗與 40 次旗標衝突。

[69996 影片分支](ew-base/69996-flags/STATUS.md)　16 組歷史旗標 × 3 個回答，48 次結算、96 次旁支驗證，交件人實際啟用仍 OPEN。

[蒼天會合](hw-base/meetings/STATUS.md)　三件通過 825 項檢查、456 次拒絕。9 次段落切換均驗過期回執。

[69987 效果](ew-base/69987-effects/STATUS.md)　兩種順序、四次效果確認、792 項檢查、452 次拒絕。實際效果與計數關係仍 OPEN。

[總騎士長室](hw-base/command-room/STATUS.md)　兩件共 430 項檢查、277 次拒絕。兩條路線各核對過期回執和領獎失敗。

[67532 打聽消息](hw-base/67532-inquiry/STATUS.md)　344 項檢查、292 次拒絕，含四次錯答取消，四條路線結算。

[67201 傳送](hw-base/67201-travel/STATUS.md)　三種回答 × 三種獎勵，2340 項檢查、1440 次拒絕、9 次抵達及領獎，實際目的地仍 OPEN。

[68172 贈與與採集](sb-base/68172-grant/STATUS.md)　24 種採集順序，24 次贈與、96 筆採集、24 次結算。5473 項檢查、4656 次拒絕，含 144 次過期紀錄。

[69185 張望](shb-base/69185-look/STATUS.md)　兩個順序 × 兩槽 × 三答，12 次結算、24 次查看、12 次瞄準取消。2856 項檢查、2280 次拒絕。

[會合與分支合驗](expansion-handoff/meeting-coverage/STATUS.md)　63 份修補在同一份副本合驗，76 條定義符合，38300 次無關查詢均拒絕。

[曉月尋人](ew-base/find-actors/STATUS.md)　三條路線、906 項檢查、499 次拒絕。三個原生 NPC 實例均另測錯把提示點當目標。

[漆黑抵達及搜尋](shb-base/arrival-talks/STATUS.md)　九次到達及領獎、八次拒答，1325 項檢查、1149 次拒絕。

[三人詢問](expansion-handoff/three-inquiries/STATUS.md)　每件六種順序，30 次結算、90 筆採計、8634 項檢查、5550 次拒絕。

[黃金到區](dt-base/arrival-signals/STATUS.md)　459 項檢查、397 次拒絕，三次結算，另驗 12 次順序錯誤和 3 次替代 NPC。

[45 個戰鬥轉段](expansion-handoff/battle-transitions/STATUS.md)　1359 項檢查、1178 次拒絕。45 件各通過一次合成勝利轉段，不增加完整領獎件數。

[到區與戰鬥合驗](expansion-handoff/arrival-coverage/STATUS.md)　68 份補充修補合驗，87 條定義符合、41241 次無關查詢拒絕，另核 45 條戰鬥定義。

[停用保護](sb-base/68089-off-guard/STATUS.md)　合成重播 291 項檢查，含 20 次停用呼叫，保留操作編號供啟用後重用。

[曉月物件相容](ew-base/lunar-compat/STATUS.md)　兩組 32960 項檢查及 137 次合成領獎符合原基準。Windows 1175 共重試五次，未解決根因。

[天空路線相容](ew-base/sky-compat/STATUS.md)　相同 11 層各自重播合計 1032 項檢查，兩組結果完整符合原基準。

[五版服務合驗](expansion-handoff/e27-service-order/STATUS.md)　整疊合編與 5239 件目錄查找通過。276 個 enabled 參數含 272 個預設關閉及 4 個必填。

[副本攜帶版](expansion-handoff/portable-duties/STATUS.md)　兩輪隔離試套核對 150 份 JSON，去除 72 處絕對路徑。656 推定名稱兩欄置空，身分 OPEN。

[sys-housing](takeover2/sys-housing/STATUS.md)　排除巢狀 patch.diff，四檔重產及 git apply --check 通過。

[sys-teleport](takeover2/sys-teleport/STATUS.md)　補城內傳送的有向配對，302 組跨區、9 個節點缺抵達點。實機前維持關閉。

[sys-shops](takeover2/sys-shops/STATUS.md)　僅交雙路徑測試入口，依未提交 runner，比對兩份雜湊。排除 QuestHost 鉤子。

[open-hunting-log](takeover2/open-hunting-log/STATUS.md)　過濾 208 空名，666 次引用無斷鏈，六個負例通過。

[doh-WVR](takeover2/doh-WVR/STATUS.md)　13 件資料與登記不變，移除固定來源路徑。

[doh-ALC](takeover2/doh-ALC/STATUS.md)　13 件資料靜態核對，原檢查器待整合。

[doh-BTN](takeover2/doh-BTN/STATUS.md)　移除固定路徑，13 件登記狀態不變。

[doh-FSH](takeover2/doh-FSH/STATUS.md)　13 件靜態核對，保留原工作樹狀態，場景仍待重驗。

[open-aetheryte](takeover2/open-aetheryte/STATUS.md)　純資料替代，缺原複查。

[open-chocobo](takeover2/open-chocobo/STATUS.md)　純資料替代，九筆驛站僅七筆有實例，未呼叫建置器。

[open-glamour](takeover2/open-glamour/STATUS.md)　兩份資料替代，去除固定路徑。

[cities](takeover2/cities/STATUS.md)　三城各十站，16 件主表、5 件試驗檔、9 件未列。

[cities](takeover2/cities/STATUS.md)　補 65856 prompt 拒絕、兩端交付與 S1、S2 探測條件。

[xrev-markers](takeover2/xrev-markers/STATUS.md)　僅省略 25 個無值 marker，74 份合驗通過。未推定座標。

[wave2](takeover2/wave2/STATUS.md)　核對 55 個判定與 11 份提案，十份新增檔共 80 個目的路徑，擱置商店另列。

[quest-66241](takeover2/quest-66241/STATUS.md)　比對 1525 欄與十條後續，資料提案未登記，物品時序與取消重試 OPEN。

第二波 BTN、FSH 三份工具補上入口檢查，匯入時不啟動子程序或寫檔，重新驗證 11 份修補。

[任務 26 範圍 A 交接](HANDOVER.md)　第二波先修十條、擱置一條與三城清單已交。回到任務 25。

[67124 證據](hw-base/67124-field/STATUS.md)　核對 9 個回呼、QB111、槽 6 與回報。

[67131 張望](hw-base/67131-look/STATUS.md)　204 項檢查、200 次拒絕。逐點動作仍須獨立宿主證明。

[67137 返程證據](hw-base/67137-return/STATUS.md)　串核 7 段、37 場景、5 個 HQ 選項。

[三戰四次到區](hw-base/battle-returns/STATUS.md)　117 項合成檢查含 104 次拒絕、四次段落推進。

[gap-unlock-2](takeover2/gap-unlock-2/STATUS.md)　20 件來源核對，四份定義明列停用，六份資料試套通過。

[gap-data-3](takeover2/gap-data-3/STATUS.md)　六筆名稱補正，43 筆原生空名保留。QB42 第 4、5 段衝突隔離。

[missing-34](takeover2/missing-34/STATUS.md)　核 521 筆最新分類、34 份場景、27 處提示，確認 70127 為 InstanceContent 5063。

[70127-return](takeover2/70127-return/STATUS.md)　核實 70127 返程區域 155 與第 1 位旗標，保留場景派送缺口。

[gap-data-6](takeover2/gap-data-6/STATUS.md)　8 份停用定義，排除 3 退役，65684 敵名仍缺證。

[gap-cap-4](takeover2/gap-cap-4/STATUS.md)　25 份來源排除 17 重疊或已登記，餘 8 份待複查。

[gap-order-4](takeover2/gap-order-4/STATUS.md)　10 件 66 列，65665、65888 兩處分歧維持 OPEN。

[gap-order-6](takeover2/gap-order-6/STATUS.md)　8 件 41 列與 72 筆證據核對，未提升場景信心。

[gap-definitions](takeover2/gap-definitions/STATUS.md)　補齊 66053、66280、66282 分段資料，場景派送未驗，維持關閉。

[第三波合驗](takeover2/wave3/STATUS.md)　9 份 41 檔，狀態與 6b6b0b52 的 521 件逐筆一致。

[67137 對話](hw-base/67137-dialogue/STATUS.md)　189 項檢查含 178 次拒絕，自勝利串至段 255。

[67131 戰前與返程](hw-base/67131-bridge/STATUS.md)　408 項檢查，384 次拒絕。四組合成動作均須獨立證據，四次到達 255。

[67124 一次結算](hw-base/67124-receipts/STATUS.md)　232 項檢查，197 次拒絕，發獎一次後接 67125。前一筆完整回執過期時拒付。

[67137 HQ 結算](hw-base/67137-payment/STATUS.md)　五個 HQ 選項，290 項檢查，160 次拒絕，逐選項測試滿包和操作衝突。

[67193 點位](hw-base/67193-field/STATUS.md)　原生 Level 與 LGB 對上 5860084。相近物件 5860158 不能替代 NPC。

[67131 單次結算](hw-base/67131-payment/STATUS.md)　298 項檢查，兩種動作順序分開核對，兩次過期拒絕。

[67180 雙張望](hw-base/67180-watch/STATUS.md)　330 項檢查，判別兩個實際事件範圍，595 Gil 後接取 67181。

[67193 混合品質](hw-base/67193-payment/STATUS.md)　五條獨立路線涵蓋四個 HQ 和一個普通選項，共 325 項檢查，195 次拒絕。

[67203 配置](hw-base/67203-field/STATUS.md)　7 個實例、6 種基底，5867948 和 5867949 不可合併。

[67203 交談與計分](hw-base/67203-count/STATUS.md)　40320 種合成排列、403505 項檢查，推至第 3 段，尚未計入領獎。

[67203→67204](hw-base/67203-payment/STATUS.md)　只給 67202 前置，兩次發獎共 1699 Gil。67204 已計入舊表，僅增加一件。

[wire-teleport](takeover2/wire-teleport/STATUS.md)　可選匯入及空值保護，重驗兩種換行。

[x-hw-2](takeover2/x-hw-2/STATUS.md)　替代修補使用 E27_EXD，未新增登記。

[x-hw-4](takeover2/x-hw-4/STATUS.md)　組別待確認，不代處理追蹤檔。

[x-shb-1](takeover2/x-shb-1/STATUS.md)　更新重疊證據，四組引用均非定義。

[x-shb-4](takeover2/x-shb-4/STATUS.md)　依原表重算兩個分類，未放行前置。

[六路合驗](expansion-handoff/snow-coverage/STATUS.md)　共用組件重播 1900 項檢查、1452 次拒絕，更新全部 737 筆狀態表。

[side-north](takeover2/side-north/STATUS.md)　21 筆候選，14 筆缺前置，純資料版不自動登記。

[fate-1](takeover2/fate-1/STATUS.md)　207 筆事件有 139 個核到可歸屬點位，未提供可玩判定。

[leve](takeover2/leve/STATUS.md)　576 欄位檢查，避免依賴未追蹤的理符產物。

[duty2x-a](takeover2/duty2x-a/STATUS.md)　移除固定路徑，CFC 20、24 保留候選標記，21、23、25 待查。

[wire-gathering](takeover2/wire-gathering/STATUS.md)　訂正漁師註解及匿名說明。七個入口待驗。

[c5-hw-optional](takeover2/c5-hw-optional/STATUS.md)　排除三件重複定義，保留 141 筆，未登記。

[c5-sys-weather-time](takeover2/c5-sys-weather-time/STATUS.md)　依欄 0 與 43 核對千列，保留 201 空名。

[c5-sys-chocobo-companion](takeover2/c5-sys-chocobo-companion/STATUS.md)　補快照查詢失敗的拒絕範例，僅文件。

[c5-sys-market](takeover2/c5-sys-market/STATUS.md)　僅核對替代決策，使用 adapt-market，未接線。

[E27 六路複驗](expansion-handoff/snow-e27/STATUS.md)　183 份合編、1,900 項離線檢查，與前輪一致。

[c5-sys-loot-coffers](takeover2/c5-sys-loot-coffers/STATUS.md)　7 池 48 筆、31 種物品吻合。只交匿名變更清單，尚未替換。

[c5-sys-treasure-hunt](takeover2/c5-sys-treasure-hunt/STATUS.md)　核對 45 處位置，修正 H2 拒絕說明，消耗道具仍待確認。

[第四、五波](takeover2/waves45/STATUS.md) 16 線靜態複核，12 份分別試套，未整合。

[蒼天後段返區](hw-base/late-returns/STATUS.md)　61 項檢查含 53 次拒絕。67775 需副本參數 5001。

[接取及交件](hw-base/late-endpoints/STATUS.md)　500 項檢查，67775 四項缺列，預設八次漏發，啟用後八次拒絕並可重新選擇。

[五筆背包補列](expansion-handoff/reward-row-replay/STATUS.md)　本機 21 項候選共 567 項檢查，含重開重領、滿包、唯一與非唯一。

[表情資格](hw-base/emote-proof/STATUS.md)　原表對出表情 122、解鎖 306。25 項離線檢查，測試標記完成不放行。

[67699 派送](hw-base/67699-dispatch/STATUS.md)　兩個回呼只證明條件。3、7、24 皆為說話者線索，待同場派送。

[蒼天末段返程](hw-base/closing-returns/STATUS.md)　88 項檢查，67885 條件式交件，67894 第 2 段缺先後。五版增量見 quest-status.json。

[紅蓮五戰](sb-base/battle-replay/STATUS.md)　五筆各自接取，16 個分支，511 項檢查。未驗證跨次嘗試回執。

[紅蓮五戰回執](sb-base/battle-receipts/STATUS.md)　677 項檢查，16 次合成結算，5 次過期拒付。新增五件條件式領獎。

[紅蓮多人交談](sb-base/group-receipts/STATUS.md)　規則層 30 種排列，服務層 7 次結算、2 次過期拒付。68064 須有三個獨立 counter。

[紅蓮後段三戰](sb-base/east-receipts/STATUS.md)　205 項檢查，兩次條件式領獎。68508 第 4 段欄位衝突仍 OPEN。

[紅蓮物件入口](sb-base/tail-receipts/STATUS.md)　物件入口與雙返區 200 項檢查，68721 停在第 2 段。

[漆黑五戰](shb-base/dark-receipts/STATUS.md)　358 項檢查，4 件條件式領獎。69167 同段目標分在 814 和 820，待實測。

[68841 道具交付](shb-base/trade-68841/STATUS.md)　1660 項檢查，24 種順序與逐次重開。第 5 段仍待補證。

[漆黑後段回執](shb-base/dusk-receipts/STATUS.md)　326 項檢查，4 件條件式領獎。69311 的到區回執和戰鬥回執分開驗證。

[68721 返程段複驗](sb-base/tail-receipts/STATUS.md)　把錯查第 4 段的斷言改成核對第 2、3 段。201 項檢查，原先拒付結果不變。

[曉月七戰](ew-base/moon-receipts/STATUS.md)　842 項檢查，14 個領獎分支，含 4 次 HQ。7 件過期拒付。

[黃金五戰](dt-base/sun-receipts/STATUS.md)　五件條件式推進，九個領獎分支，五次過期拒付。70478、70785 仍需現場核對。

[五版戰鬥合編](expansion-handoff/battle-coverage/STATUS.md)　修正三處同名遮蔽，214 份合編，45 筆映射相符。38 筆條件式領獎，7 筆缺證。

[蒼天六站](hw-base/early-evidence/STATUS.md)　七段、五筆位置資料核對，未放行。

[共用標記](hw-base/shared-marker/STATUS.md)　56 項檢查，67138 一次領獎，67140 停在第 5 段。

[三名士兵](hw-base/cheer-67129/STATUS.md)　六種順序、五種獎項均核對，動作 30 為候選。

[事件物品交件](hw-base/early-trades/STATUS.md)　479 項離線檢查，兩種取得方式、10 次領獎，掉落仍 OPEN。

[兩場野外事件](hw-base/patrol-events/STATUS.md)　1,588 項檢查，26 個領獎分支。67140 已接回先前的抵達提案，實機派送 OPEN。

[山麓地三站](hw-base/ridge-events/STATUS.md)　4,848 項檢查，80 段模擬事件，45 次獨立領獎。

[山麓地交件](hw-base/foothill-trades/STATUS.md)　718 項檢查，含四種選項、六種三人順序。

[十個位置](hw-base/ten-placements/STATUS.md)　906 項檢查，兩段模擬事件可重播。缺 2006423 精確位置，不發獎。

[十二站合驗](expansion-handoff/foothill-coverage/STATUS.md)　229 份合編，七包結果與單獨執行一致。

[兩條分支](hw-base/branch-contacts/STATUS.md)　12 條同角色重播，兩種接續順序，36 次領獎。

[連續範圍及雙目標](hw-base/forest-ranges/STATUS.md)　5,532 項檢查，108 段事件，六種雙目標交錯順序，兩次測試檔替換重試。

[搜尋與抵達](hw-base/travel-contacts/STATUS.md)　2,121 項檢查，90 段、39 次領獎。搜尋位置、區域來源、表情及指定頻道另待實機。

[查看與等待](hw-base/cave-trades/STATUS.md)　3,066 項檢查，156 段、42 次領獎。實際物品數量與扣量 OPEN。

[會合與進門](hw-base/hall-visits/STATUS.md)　三站 40 次領獎，僅測試副本補八列物品。實機 OPEN。

[跨區與穿裝](hw-base/desert-contacts/STATUS.md)　四站 25 次領獎，兩件實際穿裝通過，服裝配發來源實機 OPEN。

[蒼天末六包](expansion-handoff/summit-coverage/STATUS.md)　合編 247 份，重播 23 站，18,469 項通過，實機 OPEN。

[紅蓮兩次跨區](sb-base/river-crossings/STATUS.md)　兩種跨區判定，220 項檢查通過，實機 OPEN。

[紅蓮戰鬥與交件](sb-base/spire-events/STATUS.md)　兩種掉落順序、十二種戰鬥排列，1,760 項檢查通過，實機 OPEN。

[新兵與交件](sb-base/recruit-contacts/STATUS.md)　五人 120 種排列及傷員交件，11,125 項離線檢查通過，實機 OPEN。

[港口五次交付](sb-base/port-trades/STATUS.md)　12 次領獎，兩種初始件數均為假設，實機 OPEN。

[接待室與等待](sb-base/room-arrivals/STATUS.md)　八名模擬角色連跑兩站，1,216 項檢查，實機 OPEN。

[飛行門檻對照](takeover2/flight-identity/STATUS.md)　三城現行路線採 70058，原表 66060 保留，未整合。

[紅蓮十站合驗](sb-base/coast-coverage/STATUS.md)　262 份合編，五包 15,773 項檢查通過，出現 17 次檔案操作重試，實機 OPEN。

[混合目標與雙件交易](sb-base/sea-contacts/STATUS.md)　12 名模擬角色各跑三站，3,852 項檢查，7 次檔案操作重試。實機 OPEN。

[範圍、掉落與用物](sb-base/tide-deliveries/STATUS.md)　兩組連跑共 80 次領獎，4,500 項檢查，4 次檔案操作重試。實機 OPEN。

[兩處戰鬥與四人訪談](sb-base/cliff-patrol/STATUS.md)　10,673 項檢查含 8,237 次預期拒絕，73 次領獎含 39 次 HQ，13 次檔案操作重試。實機 OPEN。

[場景回執及五件穿裝](sb-base/watch-posts/STATUS.md)　3,156 項檢查含 2,340 次預期拒絕，24 次領獎含 9 次 HQ，5 次檔案操作重試。實機 OPEN。

[搬運、放置與會合](sb-base/carry-stages/STATUS.md)　3,080 項檢查含 2,320 次預期拒絕，40 次領獎含 31 次 HQ，3 次檔案操作重試。實機 OPEN。

[紅蓮十四站合驗](sb-base/delta-coverage/STATUS.md)　更正同名衝突，delivery.patch 取代 tide-deliveries/tide.patch。25,261 項檢查含 18,889 次預期拒絕，253 次領獎含 161 次 HQ，26 次檔案操作重試。實機 OPEN。

[草原訪談與交件](sb-base/plain-interviews/STATUS.md)　2,712 項檢查含 1,920 次預期拒絕，48 次領獎含 27 次 HQ，3 次檔案操作重試。實機 OPEN。

[八處收集與救援](sb-base/basin-rescue/STATUS.md)　10,014 項檢查含 7,718 次預期拒絕，73 次領獎含 38 次 HQ，1 次檔案操作重試。實機 OPEN。

[交易與搜尋](sb-base/courier-68482/STATUS.md)　1,854 項檢查含 1,404 次預期拒絕，18 次領獎含 9 次 HQ，2 次檔案操作重試。實機 OPEN。

[雙範圍與轉區](sb-base/range-pairs-68065/STATUS.md)　808 項檢查含 600 次預期拒絕，12 次領獎含 3 次 HQ，1 次檔案操作重試。實機 OPEN。

[傷兵救援與選單](sb-base/aid-68073/STATUS.md)　1,350 項檢查含 1,020 次預期拒絕，18 次領獎含 5 次 HQ，2 次檔案操作重試。實機 OPEN。

[監視者、湖區與情報](sb-base/gate-68082/STATUS.md)　1,566 項檢查含 1,170 次預期拒絕，18 次領獎含 10 次 HQ，0 次檔案操作重試。實機 OPEN。

[研究所與掌櫃](sb-base/hall-68502/STATUS.md)　954 項檢查含 684 次預期拒絕，18 次領獎含 0 次 HQ，1 次檔案操作重試。實機 OPEN。

[多瑪換區與結算](sb-base/doma-68561/STATUS.md)　1,148 項檢查含 852 次預期拒絕，12 次領獎含 0 次 HQ，2 次檔案操作重試。實機 OPEN。

[張望與船身檢查](sb-base/ship-68607/STATUS.md)　1,266 項檢查含 924 次預期拒絕，18 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[重複交談與三人會談](sb-base/council-68718/STATUS.md)　6,800 項檢查含 5,252 次預期拒絕，52 次領獎含 0 次 HQ，8 次檔案操作重試。實機 OPEN。

[紅蓮末 31 站合驗](sb-base/last-coverage/STATUS.md)　307 份合編。28,472 項檢查含 21,544 次預期拒絕，287 次領獎含 92 次 HQ，3 次檔案操作重試。六站與實機 OPEN。

[漆黑首四站](shb-base/crystal-68815/STATUS.md)　3,756 項檢查含 2,808 次預期拒絕，48 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[門前區與入境](shb-base/shore-68820/STATUS.md)　7,092 項檢查含 5,418 次預期拒絕，54 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[兩局比點與跳舞](shb-base/cards-68824/STATUS.md)　62,193 項檢查含 1,280 次預期拒絕，24 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[信封與擦拭任務](shb-base/sand-68827/STATUS.md)　884 項檢查含 672 次預期拒絕，8 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[圖書與阿馬羅](shb-base/library-68838/STATUS.md)　1,808 項檢查含 1,352 次預期拒絕，24 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[捕獲與掉落](shb-base/capture-68847/STATUS.md)　1,611 項檢查含 1,185 次預期拒絕，27 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[指定動作與戰鬥歸屬](shb-base/emote-68853/STATUS.md)　2,916 項檢查含 2,214 次預期拒絕，36 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[到區與交付](shb-base/arrival-68858/STATUS.md)　502 項檢查含 376 次預期拒絕，6 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[說話、搬運與交付](shb-base/forest-68861/STATUS.md)　6,576 項檢查含 5,064 次預期拒絕，72 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[壁畫、遺跡與情報](shb-base/mural-68866/STATUS.md)　6,407 項檢查含 4,814 次預期拒絕，76 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[四件交付與八個分支](shb-base/four-items-68871/STATUS.md)　3,624 項檢查含 2,904 次預期拒絕，24 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[照顧與區域搜尋](shb-base/care-68874/STATUS.md)　1,160 項檢查含 864 次預期拒絕，16 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[救助與兩件交付](shb-base/aid-69143/STATUS.md)　3,528 項檢查含 2,664 次預期拒絕，48 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[村民話題與礦山情報](shb-base/trade-69146/STATUS.md)　6,984 項檢查含 5,364 次預期拒絕，72 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[戰鬥位置與掉落數量](shb-base/range-69148/STATUS.md)　448 項檢查含 340 次預期拒絕，6 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[夜視與過場](shb-base/night-69152/STATUS.md)　358 項檢查含 268 次預期拒絕，6 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[路人、到區與物品使用](shb-base/road-69166/STATUS.md)　10,880 項檢查含 8,312 次預期拒絕，122 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[板材筆記與兩輪找碴](shb-base/boards-69169/STATUS.md)　2,013 項檢查含 1,563 次預期拒絕，21 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[透明狀態與間接結算](shb-base/clear-69175/STATUS.md)　3,528 項檢查含 2,772 次預期拒絕，36 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[分批交付與跨區報告](shb-base/cargo-69176/STATUS.md)　11,292 項檢查含 8,592 次預期拒絕，150 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[討伐計數與職能門檻](shb-base/roles-69184/STATUS.md)　1,929 項檢查含 1,425 次預期拒絕，33 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[出口與三人情報](shb-base/depth-69187/STATUS.md)　20,928 項檢查含 16,032 次預期拒絕，192 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[兩次等待與兩份物品](shb-base/desks-69189/STATUS.md)　432 項檢查含 336 次預期拒絕，4 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[患者、話題與選單](shb-base/patients-69211/STATUS.md)　11,280 項檢查含 8,544 次預期拒絕，144 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[演出分支與回歸](shb-base/returns-69302/STATUS.md)　1,291 項檢查含 961 次預期拒絕，21 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[三座終端與連續領獎](shb-base/terminal-69596/STATUS.md)　13,248 項檢查含 10,224 次預期拒絕，144 次領獎含 54 次 HQ，0 次檔案操作重試。實機 OPEN。

[漆黑 157 站覆核](shb-base/route-coverage/STATUS.md)　137 站有條件式領獎紀錄，七站待補證。副本十站條件式整段、一站末段、兩站缺證。未整合。

[曉月與黃金 144 站資料核對](ew-base/source-audit/STATUS.md)　56 站有標記，163 筆單一候選未回填，12 筆查無定位。69991 類型衝突，70282 五項缺本地物品列。

[70282 五選項對照](ew-base/reward-audit/STATUS.md)　本地原始表與五項定義一致，預設關閉。缺裝備完整列與入袋證據。

[曉月前置與移動範圍](ew-base/arrival-proof/STATUS.md)　5,592 項檢查含 4,428 次預期拒絕，38 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[曉月野外與多目標](ew-base/field-proof/STATUS.md)　6,912 項檢查含 5,616 次預期拒絕，36 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[曉月三條分支與交付](ew-base/branch-proof/STATUS.md)　513 項檢查含 408 次預期拒絕，5 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[曉月共用標記與選單](ew-base/shore-proof/STATUS.md)　10,056 項檢查含 8,184 次預期拒絕，72 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[曉月連續移動與跨段目標](ew-base/relay-proof/STATUS.md)　3,876 項檢查含 3,192 次預期拒絕，18 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[曉月跨區和五人交付](ew-base/crossing-proof/STATUS.md)　20,254 項檢查含 16,609 次預期拒絕，122 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[曉月四次交付與連續三站](ew-base/camp-proof/STATUS.md)　1,648 項檢查含 1,336 次預期拒絕，12 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[曉月巡查與搜尋](ew-base/patrol-proof/STATUS.md)　60,785 項檢查含 49,985 次預期拒絕，265 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[曉月同型敵人與裝備箱](ew-base/outpost-proof/STATUS.md)　1,720 項檢查含 1,402 次預期拒絕，10 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[曉月範圍與選單](ew-base/trail-proof/STATUS.md)　5,760 項檢查含 4,635 次預期拒絕，45 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[曉月同型敵人與交箱](ew-base/ridge-proof/STATUS.md)　5,019 項檢查含 4,149 次預期拒絕，25 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[曉月救助與分區擊倒](ew-base/summit-proof/STATUS.md)　16,944 項檢查含 13,992 次預期拒絕，72 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[曉月三人交付與跨區保留](ew-base/tea-proof/STATUS.md)　1,698 項檢查含 1,338 次預期拒絕，18 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[曉月跨區調查與捕獲](ew-base/return-proof/STATUS.md)　7,680 項檢查含 6,168 次預期拒絕，66 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[曉月同行、用物與指定發言](ew-base/gesture-proof/STATUS.md)　33,030 項檢查含 26,550 次預期拒絕，270 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[曉月同行與三處敵人](ew-base/grove-proof/STATUS.md)　9,816 項檢查含 8,016 次預期拒絕，72 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[曉月搜尋與六組二選一](ew-base/dialogue-proof/STATUS.md)　20,224 項檢查含 16,192 次預期拒絕，192 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[曉月搜尋與同行採計](ew-base/haven-proof/STATUS.md)　666 項檢查含 526 次預期拒絕，8 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[曉月跨區與三人情報](ew-base/transit-proof/STATUS.md)　3,480 項檢查含 2,760 次預期拒絕，36 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[曉月第三段人物旗標](ew-base/contact-flags/STATUS.md)　15 人提示、8 人受旗標限制、7 人跨段出現。計分 OPEN。

[曉月追蹤與計分旗標](ew-base/chase-proof/STATUS.md)　2,934 項檢查含 2,394 次預期拒絕，18 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[曉月跨區與事件擊倒](ew-base/splitroute-proof/STATUS.md)　4,944 項檢查含 3,972 次預期拒絕，36 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[曉月物件交付與同種敵人](ew-base/twins-proof/STATUS.md)　9,696 項檢查含 7,752 次預期拒絕，72 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[曉月範圍與分項計數](ew-base/rangegate-proof/STATUS.md)　10,656 項檢查含 8,712 次預期拒絕，72 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[曉月跨區與取消交易](ew-base/crossings-proof/STATUS.md)　7,008 項檢查含 5,568 次預期拒絕，72 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[曉月同行範圍與人物辨識](ew-base/guidepair-proof/STATUS.md)　10,488 項檢查含 8,472 次預期拒絕，72 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[曉月任務物品與五人計分](ew-base/supplies-proof/STATUS.md)　20,575 項檢查含 16,360 次預期拒絕，165 次領獎含 36 次 HQ，0 次檔案操作重試。實機 OPEN。

[曉月雙計數與成對監聽列](ew-base/dualcount-proof/STATUS.md)　8,904 項檢查含 7,104 次預期拒絕，72 次領獎含 20 次 HQ，0 次檔案操作重試。實機 OPEN。

[曉月戒指補表與背包交付](ew-base/satchel-proof/STATUS.md)　9,168 項檢查含 7,368 次預期拒絕，72 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[黃金跨資料片交付與同行](dt-base/voyage-proof/STATUS.md)　51,000 項檢查含 39,960 次預期拒絕，360 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[黃金雙欄進度與物品分支](dt-base/branch-items/STATUS.md)　9,480 項檢查含 7,536 次預期拒絕，72 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[黃金觸發與逐次擊倒](dt-base/encounter-route/STATUS.md)　12,408 項檢查含 10,032 次預期拒絕，72 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[黃金交易與配對事件](dt-base/trade-chain/STATUS.md)　59,760 項檢查含 48,240 次預期拒絕，360 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[黃金雙前置與重複互動](dt-base/route-join/STATUS.md)　311 項檢查含 245 次預期拒絕，3 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[黃金三欄進度與事件範圍](dt-base/gesture-route/STATUS.md)　18,390 項檢查含 14,970 次預期拒絕，90 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[黃金同行停靠與戰鬥範圍](dt-base/escort-stops/STATUS.md)　3,226 項檢查含 2,616 次預期拒絕，16 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[黃金標記與縮減選單](dt-base/paired-markers/STATUS.md)　15,780 項檢查含 12,720 次預期拒絕，123 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[黃金分段交易與五物件順序](dt-base/gathering-orders/STATUS.md)　41,112 項檢查含 33,246 次預期拒絕，243 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[黃金跨區擊倒與物品交易](dt-base/desert-items/STATUS.md)　13,080 項檢查含 10,470 次預期拒絕，90 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[黃金追逐與五人調查](dt-base/trail-groups/STATUS.md)　44,704 項檢查含 36,144 次預期拒絕，256 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[黃金雙段計數與調查](dt-base/rail-search/STATUS.md)　12,816 項檢查含 10,224 次預期拒絕，108 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[黃金同名擊倒與單件交付](dt-base/ridge-trade/STATUS.md)　6,702 項檢查含 5,352 次預期拒絕，54 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[黃金雙同行與引導者](dt-base/paired-escort/STATUS.md)　1,144 項檢查含 904 次預期拒絕，12 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[黃金道具使用與交付](dt-base/event-tools/STATUS.md)　1,092 項檢查含 870 次預期拒絕，9 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[黃金雙跨區與兩類擊倒](dt-base/memory-gates/STATUS.md)　9,162 項檢查含 7,430 次預期拒絕，49 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[黃金換裝與燭臺解答](dt-base/candle-check/STATUS.md)　33,780 項檢查含 27,570 次預期拒絕，180 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[黃金同行交件與零數量擋發](dt-base/escort-gifts/STATUS.md)　33,312 項檢查含 26,904 次預期拒絕，120 次領獎含 0 次 HQ，0 次檔案操作重試。70493 固定獎勵數量為零，結算 OPEN。實機 OPEN。

[黃金跨章銜接與同行調查](dt-base/escort-bridge/STATUS.md)　23,664 項檢查含 19,308 次預期拒絕，144 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[黃金研究室道具與謎題](dt-base/lab-objects/STATUS.md)　68,040 項檢查含 55,440 次預期拒絕，360 次領獎含 0 次 HQ，0 次檔案操作重試。實機 OPEN。

[五版固定獎勵複核](expansion-handoff/fixed-awards/STATUS.md)　178 筆固定獎勵，21 筆品質及 1 筆數量 OPEN。已校正進度表副本與排隊件數並核對六項統計。

[蒼天 67151 配置與交件](hw-base/67151-layout/STATUS.md)　996 項檢查、714 次拒絕，67151 由實例 5941705 核到 6 次條件式領獎。67201 抵達及 67699 場景派送仍 OPEN。

[蒼天 67775 連續交件](hw-base/67775-chain/STATUS.md)　718 項檢查，6 次條件式領獎，4 次缺列停發。僅副本使用補列。

[蒼天 67894 跨區順序](hw-base/67894-order/STATUS.md)　156 的 1018044 與 636 的 1018045 分屬不同段。四種合成順序、16 個反例，缺同場轉段證據。

[紅蓮交件位置、數量與品質](sb-base/port-ledger/STATUS.md)　8,969 項檢查，41 次合成結算。68014 增列條件式領獎，68483 取得量及 68069 固定品質仍 OPEN。

[紅蓮返區監聽核對](sb-base/return-actors/STATUS.md)　6 次接受，825 次拒絕。核對跨區角色與 AL 上限。實際派送順序仍缺證。

[漆黑筆記與收集量](shb-base/memo-collection/STATUS.md)　8,052 項檢查，66 次合成結算。筆記派送與每次取得量仍待證，不提高總數。

[漆黑五站事件核對](shb-base/dispatch-audit/STATUS.md)　13 組位置與監聽候選，648 組錯配拒絕，五站仍 OPEN。

[曉月四站事件核對](ew-base/dispatch-audit/STATUS.md)　17 組候選，1,071 組錯配拒絕。69996 未核到直接領獎指令，四站保持 OPEN。

[黃金五站與零數量異常](dt-base/reward-outlier/STATUS.md)　5,417 列首欄中 70493 為唯一類型 1 零數量且物品有值，未代填。

[七站副本同場核對](expansion-handoff/seven-receipts/STATUS.md)　13 種合成組合符合，1,930 組反例拒絕。未證實際 255 派送，七站維持 OPEN。

[四站場景與勝敗核對](expansion-handoff/four-observations/STATUS.md)　159 場景、84 組戰鬥反例。67176 同文不同鍵，70000 缺獨立勝敗。

[三站首場同角色重播](expansion-handoff/three-first-legs/STATUS.md)　105 項檢查。由接取至首場勝利、返區及第二場入場，第二場拒絕，維持末段分類。

[曉月兩站等待與交談](expansion-handoff/two-entry-gates/STATUS.md)　104 項檢查，條件式轉段 3 次，拒絕 73 組錯誤觀察，維持末段分類。

[蒼天三職起始交談](hw-base/job-start-contacts/STATUS.md)　13 條合成路線完成前導與起始任務，1,058 項檢查，職業切換與實機 OPEN。

[職業鏈 19 站交談](expansion-handoff/job-interviews/STATUS.md)　19 站含蒼天三職，101 種單站順序，3,832 項檢查，原 240 站尚有 221 站缺規則。

[單 NPC 交談 53 站](expansion-handoff/job-single-contact/STATUS.md)　53 站共 1,325 項，含 848 組錯誤輸入拒絕。餘 168 站缺規則。

[搜尋範圍與實例 14 站](expansion-handoff/job-search-contact/STATUS.md)　17 站核對圖層，14 站條件式通過 392 項檢查。餘 154 站缺規則。

[職業鏈交談與擊倒 10 站](expansion-handoff/job-event-groups/STATUS.md)　19 個位置、28 種排列、1,364 項檢查。17 站缺階段分支，另列同行缺口。餘 144 站。

[職業單物件 27 站](expansion-handoff/job-object-events/STATUS.md)　10 站獨立互動、17 站核對 41 個敵人位置，2,919 項檢查。餘 117 站缺規則。

[職業多物件 7 站](expansion-handoff/job-object-sets/STATUS.md)　82 種排列、4,048 項檢查。70387 第三個物件分支待證。餘 110 站。

[職業鏈事件範圍 18 站](expansion-handoff/job-range-events/STATUS.md)　44 個敵人位置，55 種順序，3,025 項檢查。餘 92 站缺規則。

[職業戰鬥勝利與返區 21 站](expansion-handoff/job-battle-return/STATUS.md)　21 站跨重開核對勝利和返區，945 項檢查。餘 71 站缺規則。

[NPC 與附帶物件 9 站](expansion-handoff/job-mixed-contact/STATUS.md)　9 站共 866 項檢查，不以附帶物件替代角色。餘 62 站缺規則。

[職業任務擊倒後救助 8 站](expansion-handoff/job-rescue/STATUS.md)　八站跨重開連續重播 192 項，含 112 組無效條件拒絕。餘 54 站。

[職業道具取得與交付](expansion-handoff/job-item-pairs/STATUS.md)　三組收發共 137 項檢查。70393 只見數量查詢，維持 OPEN。餘 51 站。

任務 26 再核第二波，補漁師四景與兩件複查，重產商店測試入口，維持 HOLD。

[分組交談與同行 5 站](expansion-handoff/job-split-contacts/STATUS.md)　9 條合成路線 618 項檢查，餘 46 站。同行效果編號 OPEN。

[宣傳邀請與照顧三段](expansion-handoff/job-callback-contacts/STATUS.md)　12 路線 702 項檢查，餘 43 段。未驗實際互動效果。

[兩段指定發話](expansion-handoff/job-say/STATUS.md)　四路 112 項檢查，餘 41 段。實機範圍與回傳鍵數值 OPEN。

[連續張望四段](expansion-handoff/job-lookout/STATUS.md)　兩路 106 項檢查，餘 37 段。未驗動作派發。

[單次張望與等待](expansion-handoff/job-single-look/STATUS.md)　五路 183 項檢查，餘 34 段。68757 閱讀物品數量 OPEN。

[取得、交付與出示物品](expansion-handoff/job-item-counts/STATUS.md)　兩路七段共 230 項檢查，新增兩段條件規則，餘 32 段。70393 第 4 段 OPEN。

[單一監聽列 14 段](expansion-handoff/job-listener-contacts/STATUS.md)　17 段中 14 段有條件提案，366 項檢查，餘 18 段。救助、同行及自然派發 OPEN。

[70385 同行與情報](expansion-handoff/job-escort-info/STATUS.md)　三段 108 項檢查，餘 15 段。第 7 段 TEST 配置啟用與效果編號 OPEN。

[遭遇後救助兩路](expansion-handoff/job-range-rescue/STATUS.md)　十路 255 項檢查，新增三段，餘 12 段。實機 OPEN。

[70392 取得與回報](expansion-handoff/job-drop-report/STATUS.md)　46 項檢查，重開後未交付仍擋回報。餘 11 段。

[返區及總部到達](expansion-handoff/job-return-targets/STATUS.md)　24 路 1061 項檢查，新增三段，餘 8 段。實機 OPEN。

[68098 交付與戰鬥](expansion-handoff/job-trade-battle/STATUS.md)　24 條戰鬥返區 1100 項檢查，餘 7 段。實際背包與場景 OPEN。

[68099 廣場情報](expansion-handoff/job-planner-interview/STATUS.md)　六種順序 324 項檢查，餘 6 段。實機 OPEN。

[69609 總部到達](expansion-handoff/job-headquarters-entry/STATUS.md)　三個候選 96 項檢查，餘 5 段。場景派發 OPEN。

[68119 隔段救助](expansion-handoff/job-talk-rescue/STATUS.md)　11 路 284 項檢查，餘 4 段。正式派發 OPEN。

[範圍與物件雙重核對](expansion-handoff/job-range-objects/STATUS.md)　12 路 348 項檢查，餘 2 段。事件派發順序及背包 OPEN。

[70387 三處搜尋](expansion-handoff/job-herb-search/STATUS.md)　六種次序 378 項檢查，餘 1 段。第三物件與遭遇關係 OPEN。

[70393 比試與商人回報](expansion-handoff/job-contest-report/STATUS.md)　五組數量 175 項檢查，原 240 段均有條件提案。全鏈及實機 OPEN。

[948 站交叉核對](expansion-handoff/job-coverage/STATUS.md)　42 站僅受理檢查，另 47 站單站進度待驗跨段。移除 70393 重複紀錄。

[23 段勝利與離場](expansion-handoff/job-direct-wins/STATUS.md)　23 段合成轉段、8 回報、8 對話、7 停在下一段，實機 OPEN。

[17 段地點記點](expansion-handoff/job-site-credit/STATUS.md)　21 條路線，27 次條件記點，實機 OPEN。

[兩段用物與 12 筆配置](expansion-handoff/job-layout-gaps/STATUS.md)　8 個物件及 12 筆 Level 交叉核對，完成條件 OPEN。

[47 段重載](expansion-handoff/job-credit-resume/STATUS.md)　20 動作、27 物品，110 個收據，未接主程式。

[七條戰後回報](expansion-handoff/job-win-report/STATUS.md)　更正 68121，已有交付依據，場景派發仍 OPEN。七條合成路線至回報。

[23 條戰後回報](expansion-handoff/job-release-sweep/STATUS.md)　含前次七條，23 條戰後路線均有條件式回報，交易場景待實測。

[21 條返區回報](expansion-handoff/job-return-report/STATUS.md)　21 條返區到回報、17 段擺位動作，3 段擺位待核。

[24 條返區與 20 段動作](expansion-handoff/job-return-complete/STATUS.md)　含先前 21 條，補 3 條特殊返區及 7 個擺位。

[47 條戰後共用副本](expansion-handoff/job-battle-sweep/STATUS.md)　37 份修補、47 條不重複路線，合成回報通過。

[14 段物品轉段](expansion-handoff/job-item-progress/STATUS.md)　27 段中 13 段有原提案，14 段新增，5 條從指定段到回報。

[27 段物品共用副本](expansion-handoff/job-items-sweep/STATUS.md)　38 次成功事件去重後 27 段，5 組測試共 1742 項斷言，含戰鬥回歸。

[三條收集至回報](expansion-handoff/job-collection-report/STATUS.md)　66 種排列完成，合成 GLA 可誤接新職任務，職業資格另驗。

[153 個任務接取檢查](expansion-handoff/job-accept-gate/STATUS.md)　啟用後 GLA 可接 15、拒 138，含三項誤接。MCH、DRK、RDM 正式目錄資格 OPEN。

[三職正向接取](expansion-handoff/job-native-accept/STATUS.md)　三職合成接取至回報共 66 種。未裁減目錄均因缺處理鍵拒絕，21 個鍵與 1 個綁定只在測試副本排除。

[三職解鎖到下站](expansion-handoff/job-unlock-report/STATUS.md)　三職均由解鎖任務回報授予，重開後換職至下一站回報，測試目錄仍有裁減。

[五職解鎖](expansion-handoff/job-unlock-five/STATUS.md)　新增 AST 與 SAM，含前三職共 315 項斷言。SAM 完整技能目錄仍缺處理鍵。

[五職套用順序](expansion-handoff/job-unlock-five/STATUS.md)　分開驗證合併版與追加版，程式雜湊及測試結果一致。

[七職解鎖](expansion-handoff/job-unlock-seven/STATUS.md)　新增 GNB、DNC，含先前五職，救援與返區拒絕跨場次。

[十一職解鎖](expansion-handoff/job-unlock-eleven/STATUS.md)　十一職共 651 項斷言。四職新增 163 個技能名稱與等級核對。

[青魔道士回報與使用條件](expansion-handoff/job-limited-entry/STATUS.md)　68728 回報及三件獎勵通過。68729 限定職業與水槍來源仍 OPEN。

[第二波入會核對](takeover2/wave2-entry/STATUS.md)　六任務、三主手核對，解鎖 OPEN。

[三城實機觀察](takeover2/cities/STATUS.md)　依 live3 校正。30 站名單核對通過，未實機。

[青魔法水槍](expansion-handoff/job-blue-reward/STATUS.md)　核實 68728.ActionReward 11385。42 項副本檢查，68729 仍 OPEN。

[十二職鏈去重](expansion-handoff/job-chain-audit/STATUS.md)　153 件去重後 29 件條件式接取至回報，40 件後段，84 件仍缺。

[四件直接回報](expansion-handoff/job-direct-four/STATUS.md)　687 項離線檢查，含十一職回歸。

[指定動作與對話](expansion-handoff/job-dialogue-actions/STATUS.md)　9 件新增，927 項含回歸。

[互動回報](expansion-handoff/job-contact-reports/STATUS.md)　新增 23 件，1207 項含回歸。

[位置與用物](expansion-handoff/job-site-reports/STATUS.md)　新增 12 件，1030 項含回歸。

[物品鏈回報](expansion-handoff/job-count-reports/STATUS.md)　新增三件，797 項含回歸。

[多人交談與救援](expansion-handoff/job-interview-reports/STATUS.md)　新增五件，934 項含 12 種排列。

[分支與交付](expansion-handoff/job-branch-reports/STATUS.md)　新增三件，792 項含回歸。

[物品前段](expansion-handoff/job-item-chains/STATUS.md)　新增三件，838 項含回歸。

[戰鬥前段](expansion-handoff/job-battle-chains/STATUS.md)　新增 33 件，1432 項含回歸。

[戰前多人](expansion-handoff/job-battle-contacts/STATUS.md)　新增兩件，1173 項含全排列。

[青魔首段](expansion-handoff/job-blue-first/STATUS.md)　68729 串至回報，44 項離線檢查。

[青魔習得](expansion-handoff/job-blue-learning/STATUS.md)　新增五件，112 項含回歸。

[青魔副本](expansion-handoff/job-blue-duty/STATUS.md)　四件門檻，164 項含回歸。

[青魔連續路線](expansion-handoff/job-blue-chain/STATUS.md)　新增 15 件，379 項含回歸。

[用物證據](expansion-handoff/job-item-observation/STATUS.md)　20 個目標、126 項核對，兩件仍缺取得與轉段證據。

[第二波水晶](takeover2/wave2-map/STATUS.md)　11 筆擺放、32 個 Type 40 引用，互動 OPEN。

[69931 前段觀察](expansion-handoff/69931-observation/STATUS.md)　425 項合成核對，實際切段 OPEN。

[70272 入口](ew-base/70272-service/STATUS.md)　接取到 7，169 項含 150 拒絕。

[70272 全段](ew-base/70272-combined/STATUS.md)　四種選獎，804 項檢查。五版副本 47／4／11。

[69931 兩種等待路徑](ew-base/69931-combined/STATUS.md)　250 項檢查。五版副本 48／3／11。

[討伐戰終局來源](expansion-handoff/trial-completion-sources/STATUS.md)　101 筆兩欄均零，16 個場景物件均 Type 6，三場維持 OPEN。

[70000 返區至交件](ew-base/70000-reunion/STATUS.md)　八人 40,320 種順序、兩條重載路徑。第 5 段勝利 OPEN。

[67176 兩種派送](hw-base/67176-service/STATUS.md)　170 項檢查，實際場景仍 OPEN。

[67176 至 67178](hw-base/67176-chain/STATUS.md)　10 路共 1500 項。目錄只有 66086、66284 兩筆替換。

[69190 觀星室](shb-base/69190-observatory/STATUS.md)　第二場停在 9，兩條獨立後段重播至 69209。

[70415 至 70416](dt-base/70415-service/STATUS.md)　93 項檢查，50／3／9，實際場景 22 仍 OPEN。

[七件單槽交件](expansion-handoff/seven-reports/STATUS.md)　第 255 段共 13 路，606 項含 441 拒絕。

[68043](sb-base/68043-service/STATUS.md)　五路 190 項含拒絕 95，模擬勝利與派送，實機 OPEN。

[67170 至 67172](hw-base/67170-service/STATUS.md)　四路 460 項含拒絕 352，實機 OPEN。

[69210 至 69211](shb-base/69210-service/STATUS.md)　兩路 88 項含拒絕 66，實機 OPEN。

[69933 至 69936](ew-base/69934-service/STATUS.md)　12 路 5787 項含拒絕 4680，實機 OPEN。

[69973 至 69974](ew-base/69973-service/STATUS.md)　227 項含拒絕 147，實機 OPEN。

[69985 至 69986](ew-base/69985-service/STATUS.md)　288 路 28117 項含拒絕 16726，實機 OPEN。

[70212 至 70271 四件](ew-base/70213-service/STATUS.md)　75 路 19802 項含拒絕 14850，實機 OPEN。

[69190 受理至首場返區](shb-base/69190-start/STATUS.md)　六路 542 項含拒絕 438，第二場及實機 OPEN。

[70000](ew-base/70000-start/STATUS.md)　三答受理與雙場資料核對，73 項檢查，兩場勝利和單人結果 OPEN。

[69179](shb-base/69179-start/STATUS.md)　三答經首場到第 5 段，143 項檢查，第二場勝利 OPEN。

[70495、70840](dt-base/dual-duty-start/STATUS.md)　兩件經首場到第 4 段，111 項檢查，第二場勝利 OPEN。

[67201](hw-base/67201-receipts/STATUS.md)　九路重播至領獎，2578 項檢查，實際落點 OPEN。[五版缺證](hw-base/67201-receipts/pending.md)

[67699](hw-base/67699-chain/STATUS.md)　場景 24 條件重播 12 路，1633 項檢查，實際派送 OPEN。

[67201 收據保留](hw-base/67201-retention/STATUS.md)　十次錯誤請求後正確領獎從 0／9 至 9／9，舊進度與真實落點 OPEN。

[67894](hw-base/67894-chain/STATUS.md)　三路合成領獎，445 項檢查，實際派送與順序 OPEN。

[68483、68069](sb-base/port-feasibility/STATUS.md)　3003 種分配、41 路重播，實際取得量與固定品質 OPEN。

[68508](sb-base/68508-chain/STATUS.md)　八路合成領獎，2017 項檢查，實際派送與轉段 OPEN。

[68721](sb-base/68721-chain/STATUS.md)　雙返區 16 路，3009 項檢查，實際派送與順序 OPEN。

[68829、68852](shb-base/memo-trade/STATUS.md)　筆記與交易 42 路、收集 60 路，實際派送與增量 OPEN。

[68841](shb-base/68841-chain/STATUS.md)　交易、戰後斥候與回報合成重播 24 路。場景 43 派送 OPEN。

[68872](shb-base/68872-statues/STATUS.md)　十二組範圍與石像已核，派送與重置 OPEN。

[69151](shb-base/69151-active/STATUS.md)　兩種入圈前狀態已驗，實際啟用 OPEN。

[69167](shb-base/69167-counter/STATUS.md)　六路已驗，寫入 AL 的來源 OPEN。

[69185](shb-base/69185-view-orders/STATUS.md)　五種查看順序 60 路已驗，槽位派送 OPEN。

[69916](ew-base/69916-active/STATUS.md)　五站與末段已驗兩路，啟用 OPEN。

[69971](ew-base/69971-flags/STATUS.md)　四組旗標已驗 324 路，正解 OPEN。

[69987](ew-base/69987-receipts/STATUS.md)　兩順序已驗，實際效果 OPEN。

[69996](ew-base/69996-receiver/STATUS.md)　傳送門三種狀態已驗 144 路，實收 OPEN。

[70463、70482、70908](dt-base/fixed-meals/STATUS.md)　已驗 16 路品質與圖層實例，實收 OPEN。

[70468](dt-base/70468-delta/STATUS.md)　兩答各兩品質已驗，實收 OPEN。

[70493](dt-base/70493-zero/STATUS.md)　3,240 組均拒付，數量 OPEN。

[五版待補證](expansion-handoff/pending-23/STATUS.md)　23 件對應 19 包。18 包有既有重播，68872 靜態核對，均未實機。

[15 件固定品質](expansion-handoff/fixed-quality-15/STATUS.md)　已驗 38 組差額，實收 OPEN。

[67695](hw-base/67695-quality/STATUS.md)　兩欄四種品質已驗 48 路，實收 OPEN。

[68017](sb-base/68017-quality/STATUS.md)　固定欄與四選獎已驗 64 路，實收 OPEN。

[68035](sb-base/68035-quality/STATUS.md)　四人順序與兩種品質已驗 48 路，實收 OPEN。

[69176](shb-base/69176-quality/STATUS.md)　已驗兩品質各 72 路，實收 OPEN。

[69183](shb-base/69183-quality/STATUS.md)　已驗 36 路，實收 OPEN。

[69904](ew-base/69904-quality/STATUS.md)　兩種品質已驗 6 路，實收 OPEN。

[69915](ew-base/69915-quality/STATUS.md)　兩種品質已驗 2 路，實收 OPEN。

[69938](ew-base/69938-quality/STATUS.md)　兩種品質已驗 30 路，實收 OPEN。

[69952](ew-base/69952-quality/STATUS.md)　兩種品質已驗 12 路，實收 OPEN。

[70414](dt-base/70414-quality/STATUS.md)　兩種品質已驗 2 路，實收 OPEN。

[70429](dt-base/70429-quality/STATUS.md)　兩種品質已驗 16 路，實收 OPEN。

[70448](dt-base/70448-quality/STATUS.md)　兩種品質已驗 60 路，實收 OPEN。

[70452](dt-base/70452-quality/STATUS.md)　兩種品質已驗 32 路，實收 OPEN。

[70465](dt-base/70465-quality/STATUS.md)　順序與品質已驗 72 路，實收 OPEN。

[70484](dt-base/70484-quality/STATUS.md)　兩種品質已驗 2 路，實收 OPEN。

[固定品質交接](expansion-handoff/fixed-quality-handoff/STATUS.md)　15 件，574 次本件合成結算，全包含回歸共 1,885 次。品質仍 OPEN。

[68612、68838、69601](expansion-handoff/unidentified-rewards/STATUS.md)　空品號已核三件，實收 OPEN。

[八件表情獎勵](expansion-handoff/emote-eligibility/STATUS.md)　資格已驗 8 件，實收 OPEN。

[69602 零金額結算](expansion-handoff/dusk-emote/STATUS.md)　重開與過期已驗，實收 OPEN。
