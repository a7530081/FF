# E27 支線整合清單（給單一整合者）

日期 2026-12-12，HEAD c8bd0532。機器可讀版：`work/e27/lanes/integration-manifest.json`（同一份資料，含每一步的 patch 路徑、sha256、exclude/include）。

這是工程整合計畫。我只讀了各支線的 FINAL/READY.md（blk-* 為 lane 根目錄 READY.md）與 patch，並在主線外的 scratch 依序實際套用。沒有啟動遊戲、伺服器或用戶端，所以下面所有「可玩」都只是候選，不代表客戶端行為。實機量測項目以 `work/e27/lanes/live-checklist/next-session.md` 為準，各支線 READY 也列有自己的量測。

## 總覽

- 支線資料夾 189 個：ready 42、ready-data-only 128、partial-data-only（blk-territories-arr）1、superseded 7、只有審查文件（xrev-*）10、非支線（live-checklist）1。
- 要套用的 patch 共 183 步（171 條支線）。每一步單獨 `git apply --check` 在 HEAD 都通過；依本清單順序在 scratch 全部實際套用也通過（見「套用驗證」）。
- 第 1–3 組合入後的 2.0 可玩候選：11 條。全部是候選、未實機，沒有一條能從正常進度自然走到。分三類：(a) 照合入步驟即可、但各要 questgrant 授予前置：65949、66426、66058、69415、66993、65588、65963 共 7 條；(b) 要先做指定掛鉤：66284（共用 qty-0 多對象規則）、65645（intro-tour 掛鉤加 OF_QUEST_INTRO=1，不需 questgrant）共 2 條；(c) doh-FSH 的 2 條未量測候選（66670、66643）。65614 保留。任務戰鬥 0 條。
- `integration-manifest.json` 被 .gitignore 的 `/work/**/*.json` 排除，不會出現在 git status，整合者要直接讀檔。
- 各 lane 檢查器需要的本機資料夾（不在 git）：data/story/quests、data/story/jobquests、state/test-work/story-schemas、work/codex；在 scratch 跑時要複製或用 --exd／--root 指回主線。
- 套上就會改變現有行為、沒有開關的：runs-flake 01（存檔中斷復原）、rotation-LNC、rotation-PGL、rotation-ACN 0002/0003（自動循環資料）。其他都是新檔或預設關。現在有實機在跑，這幾項要等整合者自己的時段再套。

## 套用驗證

- 方法：主線外 scratch 空 git repo；29 個會被修改的檔先以 git show HEAD:<path> 放入；依 applySteps 順序逐一 git apply（含 exclude/include）。
- 結果：core.autocrlf=true（與主線相同）：183/183 步成功，0 失敗；14 個重複 NPC 檔在合併樹裡逐一和指定勝出版本逐位元相同。主線上以每步的實際參數（含 exclude/include）跑 git apply --check：HEAD c8bd0532 時 183/183 通過（91405f07→c8bd0532 只動 work/codex 與 work/e28）。core.autocrlf=false：rotation-LNC 01、rotation-PGL 02、rotation-ACN 0002/0003 共 4 步失敗，因為 data/jobs 那幾個檔在 index 裡是 CRLF、patch 是 LF；主線請維持 autocrlf=true 或先正規化。
- 沒做：各 lane 檢查器、.NET 建置、run-suites.sh、遊戲與伺服器都沒有在合併後的樹上跑；被排除的 NPC 檔會讓原 lane 的檢查器回報缺檔或差異，要重跑確認。

## 共用規則與必做掛鉤（跨支線，先處理）

- 共用 qty-0 多對象對話規則：對話步驟 qty 為 0 且 todos counterMax>1 時，要計滿 counterMax 個不同對象（msq-b 掛鉤 1、c5-arr-post 選項 A）。66284 要它才可登記；已安裝的 66711、66313 等要重跑。
- DutyQuestResults 改成以 (cfc, quest) 為鍵：CFC 60→67881（蒼天）、CFC 59→68025（紅蓮）會和 2.0 撞鍵。各資料片 duties 也要寫結果合約。
- JobData.cs：rotation-MRD／GLA／ARC／THM 的四個掛鉤不能用 git apply 疊加，改套 `rotation-ARC/FINAL/OPTIONAL-merged-jobdata-hooks-MRD-GLA-ARC-THM.patch.txt`（四行各自預設關；在 HEAD 上 --check 通過，排在四個 0001 之後）。
- Program.cs：wire-crafting、wire-gathering 用相同錨點，依 HOOKS.md 錨點文字插入，不要疊 diff；wire-gathering 的 hooks-reference.patch 只作參考。
- adapt-crafting-gathering HOOKS A1/A2（ClassJobIds 8-18 與 11 個 CategoryJobs）是所有 DoH/DoL 職業任務登記的前提，排在第 2 組最前面。
- 重新從 definitions-e25d 產生 playable.json 會把手動合入的條目洗掉（msq 各支線都提醒）；合入後要重跑各支線的 `--merged` 檢查。
- NPC 檔重複（14 個 npcs/<id>.json 在兩三個 patch 都是新檔）：本清單已用 exclude/include 指定勝出者，見第 7 組與衝突表。

## 第 1 組：2.0 主線（26 條）

### 1. runs-flake　〔ready；無 Codex 版〕
- 套用：`work/e27/lanes/runs-flake/FINAL/01-savestore-interrupted-replace.patch`
- 套用：`work/e27/lanes/runs-flake/FINAL/02-story-quest-spawn-kill-sampling.patch`
- 套用：`work/e27/lanes/runs-flake/FINAL/03-combat-totorak-tick-timing.patch`
- 掛鉤：無；01 直接改 SaveStore.cs（存檔中斷復原），02/03 只改測試。
- 開關：無（01 套上即生效）
- 衝突／勝出：無；不要採用 work/codex/test-fixes/runs-timing.patch（會掩蓋存檔遺失）。
- 合入後可玩：0
- 還需要：02 從未執行過，整合後先跑 Server.Checks story；實機：是否有存檔正處於中斷狀態。
- 注意：套上即生效，沒有開關。

### 2. replay-real-host　〔ready；無 Codex 版〕
- 套用：`work/e27/lanes/replay-real-host/FINAL/replay-real-host.patch`
- 掛鉤：見 FINAL/HOOKS.md；測試工具包，新檔。
- 開關：REPLAY_TRANSPORT=socket 需另加開關（已圍住）
- READY 提到的開關：OF_ARC_SPEC_OVERLAY、OF_CNJ_SPEC_OVERLAY、OF_GLA_SPEC_OVERLAY、OF_MRD_CLASS_SPEC、OF_THM_SPEC_OVERLAY
- 合入後可玩：0
- 還需要：實機：用戶端是否接受真實主機位元組（66105 接取後換區到 130、2377075 區線）。

### 3. gap-data-1　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/gap-data-1/FINAL/gap-data-1.patch`
- 掛鉤：見 FINAL/HOOKS.md 與 register.json merge（場景表修正、擊殺綁定）。
- 開關：無
- 衝突／勝出：66572 與 gap-order-3 重複：採本支線（66572 為退役版，永不提供）。
- 合入後可玩：0
- 還需要：eobj-interact／event-enemies／quest-battle／instance-duty 等未服務能力；各任務的實機量測列在 lane STATUS.md 與 FINAL/READY.md。

### 4. gap-data-2　〔ready；無 Codex 版〕
- 套用：`work/e27/lanes/gap-data-2/FINAL/gap-data-2.patch`
- 掛鉤：見 FINAL/HOOKS.md 與 register.json merge（場景表修正、擊殺綁定）。
- 開關：OF_QUEST_INTRO（只限 65645）
- READY 提到的開關：OF_QUEST_INTRO
- 衝突／勝出：65697 與 gap-order-4 重複：採本支線並保留 gates。
- 合入後可玩：1（65645 冒險者入門）；套 HOOKS（intro-tour 列與 playable.json 條目）且 OF_QUEST_INTRO=1；場景號 INFERRED
- 還需要：eobj-interact／event-enemies／quest-battle／instance-duty 等未服務能力；各任務的實機量測列在 lane STATUS.md 與 FINAL/READY.md。

### 5. gap-data-3　〔ready-data-only；合併 Codex 修正〕
- 套用：`work/e27/lanes/gap-data-3/FINAL/gap-data-3.patch`
- 掛鉤：見 FINAL/HOOKS.md 與 register.json merge（場景表修正、擊殺綁定）。
- 開關：登記後交付任務需 OF_QUEST_ALLOW_HANDOVER=1
- READY 提到的開關：OF_QUEST_ALLOW_HANDOVER
- 衝突／勝出：65665、65888 與 gap-order-4 重複：採本支線（gap-order-4 READY 同意）；65589、70127 由 gap-cap-4 FINAL 讓出。
- 合入後可玩：0
- 還需要：eobj-interact／event-enemies／quest-battle／instance-duty 等未服務能力；各任務的實機量測列在 lane STATUS.md 與 FINAL/READY.md。

### 6. gap-data-4　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/gap-data-4/FINAL/gap-data-4.patch`
- 掛鉤：見 FINAL/HOOKS.md 與 register.json merge（場景表修正、擊殺綁定）。
- 開關：登記後交付任務需 OF_QUEST_ALLOW_HANDOVER=1
- READY 提到的開關：OF_QUEST_ALLOW_HANDOVER
- 衝突／勝出：66992 與 gap-order-3 重複登記：採本支線定義，gap-order-3 只作排序證據。
- 合入後可玩：0
- 還需要：eobj-interact／event-enemies／quest-battle／instance-duty 等未服務能力；各任務的實機量測列在 lane STATUS.md 與 FINAL/READY.md。

### 7. gap-data-5　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/gap-data-5/FINAL/gap-data-5.patch`
- 掛鉤：無程式掛鉤；資料惰性。
- 開關：無
- 衝突／勝出：65682 由本支線持有（gap-cap-4 FINAL 已不帶）。
- 合入後可玩：0
- 還需要：eobj-interact／event-enemies／quest-battle／instance-duty 等未服務能力；各任務的實機量測列在 lane STATUS.md 與 FINAL/READY.md。

### 8. gap-data-6　〔ready-data-only；合併 Codex 修正〕
- 套用：`work/e27/lanes/gap-data-6/FINAL/gap-data-6.patch`
- 掛鉤：無程式掛鉤；資料惰性。
- 開關：無
- 衝突／勝出：65798、65993、69398 由本支線持有（gap-cap-4 FINAL 已不帶）；66060 只留 gap-unlock-1 的退役紀錄，永不提供。
- 合入後可玩：0
- 還需要：eobj-interact／event-enemies／quest-battle／instance-duty 等未服務能力；各任務的實機量測列在 lane STATUS.md 與 FINAL/READY.md。

### 9. gap-cap-1　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/gap-cap-1/FINAL/gap-cap-1.patch`
- 掛鉤：無；登記前需能力服務。
- 開關：登記後交付任務需 OF_QUEST_ALLOW_HANDOVER=1
- READY 提到的開關：OF_QUEST_ALLOW_HANDOVER、OF_QUEST_TRIAL
- 衝突／勝出：65879 65915 65954 66055 66895 歸本支線（gap-cap-4 FINAL 已移除）；65915 另有 trial/65915.json（OF_QUEST_TRIAL），不要重複登記。
- 合入後可玩：0
- 還需要：eobj-interact／event-enemies／quest-battle／instance-duty 等未服務能力；12+ 個任務各列有最短實機量測。

### 10. gap-cap-2　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/gap-cap-2/FINAL/gap-cap-2.patch`
- 掛鉤：無；登記前需能力服務。
- 開關：無
- 衝突／勝出：65620 65899 66274 歸本支線（gap-cap-4 FINAL 已移除）。
- 合入後可玩：0
- 還需要：eobj-interact／event-enemies／quest-battle／instance-duty 等未服務能力；12+ 個任務各列有最短實機量測。

### 11. gap-cap-3　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/gap-cap-3/FINAL/gap-cap-3.patch`
- 掛鉤：無；登記前需能力服務。
- 開關：登記後交付任務需 OF_QUEST_ALLOW_HANDOVER=1
- READY 提到的開關：OF_QUEST_ALLOW_HANDOVER、OF_QUEST_TRIAL
- 衝突／勝出：66346 歸本支線；65621 65659 66106 65691 69389 已在 playable/trial，不可再登記。
- 合入後可玩：0
- 還需要：eobj-interact／event-enemies／quest-battle／instance-duty 等未服務能力；12+ 個任務各列有最短實機量測。

### 12. gap-cap-4　〔ready-data-only；合併 Codex 修正〕
- 套用：`work/e27/lanes/gap-cap-4/FINAL/gap-cap-4.patch`
- 掛鉤：無；登記前需能力服務。
- 開關：無
- 衝突／勝出：只套 FINAL（lane 根目錄 patch 已被取代）；69419 定義歸本支線，gap-order-2 只提供量測列。
- 合入後可玩：0
- 還需要：eobj-interact／event-enemies／quest-battle／instance-duty 等未服務能力；12+ 個任務各列有最短實機量測。

### 13. gap-order-1　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/gap-order-1/FINAL/gap-order-1.patch`
- 掛鉤：無；排序證據與提案資料。
- 開關：無
- READY 提到的開關：OF_QUEST_ALLOW_HANDOVER
- 衝突／勝出：66236 與 side-shroud 同 id 不同結構：兩檔都併，場景對應採本支線。
- 合入後可玩：0
- 還需要：實機場景派送量測；能力未服務。

### 14. gap-order-2　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/gap-order-2/FINAL/gap-order-2.patch`
- 掛鉤：無；排序證據與提案資料。
- 開關：無
- 衝突／勝出：69419 只是量測列，定義由 gap-cap-4 FINAL 提供。
- 合入後可玩：0
- 還需要：實機場景派送量測；能力未服務。

### 15. gap-order-3　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/gap-order-3/FINAL/gap-order-3.patch`
- 掛鉤：無；排序證據與提案資料。
- 開關：無
- 衝突／勝出：66992 讓給 gap-data-4；66572 讓給 gap-data-1；67255、65887 由本支線持有。
- 合入後可玩：0
- 還需要：實機場景派送量測；能力未服務。

### 16. gap-order-4　〔ready-data-only；比對過 Codex 版、未採用〕
- 套用：`work/e27/lanes/gap-order-4/FINAL/gap-order-4.patch`
- 掛鉤：無；排序證據與提案資料。注意：改動列標 order-exact 但依據是靜態推論。
- 開關：無
- READY 提到的開關：OF_QUEST_ALLOW_HANDOVER
- 衝突／勝出：65665、65888、65697 讓給 gap-data-3/2（READY 同意）。
- 合入後可玩：0
- 還需要：實機場景派送量測；能力未服務。

### 17. gap-order-5　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/gap-order-5/FINAL/gap-order-5.patch`
- 掛鉤：無；排序證據與提案資料。
- 開關：無
- 衝突／勝出：15 個任務已由其他支線涵蓋。
- 合入後可玩：0
- 還需要：實機場景派送量測；能力未服務。

### 18. gap-order-6　〔ready-data-only；比對過 Codex 版、未採用〕
- 套用：`work/e27/lanes/gap-order-6/FINAL/gap-order-6.patch`
- 掛鉤：無；排序證據與提案資料。
- 開關：無
- 衝突／勝出：67096：open-chocobo 登記，本支線提供排序證據，side-shroud 的 67096.json 不採用。
- 合入後可玩：0
- 還需要：實機場景派送量測；能力未服務。

### 19. blk-msq-missing　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/blk-msq-missing/blk-msq-missing.patch`
- 掛鉤：把 66280、66282、66053 三個定義載入定義消費者；8 個擊殺名檔只取 kill 欄覆蓋 definitions-e25d。必須先於 msq-b。
- 開關：無
- 衝突／勝出：無路徑衝突；補上 msq-b 依賴的 66280→66282。
- 合入後可玩：0
- 還需要：66280 需 emote（EObj 目標）與事件道具給予；66282/66053 需 eobj-interact（進入區域）；上游 66050 卡 instance-duty、66393 卡 eobj-interact+instance-duty。

### 20. msq-a　〔ready；無 Codex 版〕
- 套用：`work/e27/lanes/msq-a/FINAL/e27a-msq-register.patch`
- 掛鉤：65949 加進 playable.json（排在 65951 之後，limsa 路線）；更新 playable-blocked-e25d.json 與 scenes/index.json。
- 開關：無
- 合入後可玩：1（65949 警惕海盜的目光）；需 questgrant 65951（前置只在 trial）
- 還需要：seq 2/3 場景、計數位元組 UI8AL/UI8AH、4 選 1 獎勵視窗、任務層 actor 1002463-1002465 是否出現。

### 21. msq-b　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/msq-b/FINAL/0001-e27-b-msq-definitions.patch`
- 掛鉤：掛鉤 1（共用規則，阻擋登記）：對話步驟 qty 0 且 todos counterMax>1 時，要計滿 counterMax 個不同對象；改後重跑 66313、66379、66474、66496、66499、66155、66711。之後 66284 加進 playable.json，並以 e27-b/scenes/66284.json 取代 quests/scenes/66284.json。
- 開關：OF_SCENES_NEW=1
- READY 提到的開關：OF_SCENES_NEW
- 合入後可玩：1（66284 橋上的證言）；共用規則掛鉤 1 完成後；需 questgrant 66283
- 還需要：三位商人場景 2/4/6、計數 0/3→3/3、重複對話場景；expAmount 公式未取得（保持 null）。

### 22. msq-c　〔ready；無 Codex 版〕
- 套用：`work/e27/lanes/msq-c/FINAL/msq-c-e27c-definitions.patch`
- 掛鉤：見 FINAL/HOOKS.md：加 2 個任務、取代場景表並設 sceneMapFile、build_scenes OVERRIDES、重建 scene-flags.json、更新衍生清單；65614 保留不登記。
- 開關：OF_SCENES_NEW=1
- READY 提到的開關：OF_SCENES_NEW
- 衝突／勝出：65614 同時列在 msq2x-24-25 open[]，兩邊檢查器都會在它進 playable.json 時報錯：保留到實機量測。
- 合入後可玩：2（66426 艾因哈特家遇難、66058 王狼的最後通牒）；各需 questgrant 66425 / 66057；保留：65614 交織的陰謀
- 還需要：66426 密碼選單答錯的回傳狀態、事件道具 2000697 來源；66058 場景 4/5 過場旗標。

### 23. msq2x-21-23　〔ready；無 Codex 版〕
- 套用：`work/e27/lanes/msq2x-21-23/FINAL/0001-e27-msq2x-21-23.patch`
- 掛鉤：69415 排在 69414 後、66993 排在 66992 後加進 playable.json；以 lane 的 scenes/66993.json 取代共用檔；更新衍生清單。
- 開關：OF_SCENES_NEW=1
- READY 提到的開關：OF_QUEST_ALLOW_HANDOVER、OF_QUEST_TRADE_MULTI、OF_SCENES_NEW
- 衝突／勝出：msq-c STATUS 把 69415、66993 列為 OPEN，已由本支線取代；c5-arr-post 採本支線。
- 合入後可玩：2（69415 拂曉的使命、66993 先鋒組織）；各需 questgrant 69414 / 66992
- 還需要：69415 場景 4、缺 cutscene 460 時的獎勵場景；66993 招募計數 1/5→5/5、場景 14 選單、場景 35 淡出後畫面。

### 24. msq2x-24-25　〔ready；無 Codex 版〕
- 套用：`work/e27/lanes/msq2x-24-25/FINAL/0001-e27-msq2x-24-25-FINAL.patch`
- 掛鉤：65588 排在 65590 前加進 playable.json；取代 scenes/65588.json；更新衍生清單。必須先於 msq2x-255。
- 開關：OF_SCENES_NEW=1
- READY 提到的開關：OF_SCENES_NEW
- 衝突／勝出：65963 已移到 supersededBy → msq2x-255。
- 合入後可玩：1（65588 抄寫師的陰影）；需 questgrant 66996；下一條 65589 卡 event-enemies
- 還需要：seq 2 場景 6（cutscene 606）、ACTOR3 1009960 身分、場景 9 選擇獎勵視窗。

### 25. msq2x-255　〔ready；無 Codex 版〕
- 套用：`work/e27/lanes/msq2x-255/FINAL/0001-e27-msq2x-255-FINAL.patch`
- 掛鉤：65963 排在 65961 與 65964 之間；取代 scenes/65963.json；65964 needsTestGrant 改 []、prerequisitesInList 改 true；更新衍生清單。可選：以提案取代 scenes/65964.json（2.55 片尾與工作人員名單，擁有者決定）。
- 開關：OF_SCENES_NEW=1
- READY 提到的開關：OF_SCENES_NEW
- 合入後可玩：1（65963 漫長的慶功會）；需 questgrant 65962（65962 仍 OPEN）
- 還需要：場景 2 是否緊接、場景 3 YesNo 的 No 回傳值、場景 4 的 18 段過場、場景 4/8 後的 POPRANGE 移位（未服務）。

### 26. c5-arr-post　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/c5-arr-post/FINAL/0001-e27-c5-arr-post.patch`
- 掛鉤：三條 msq2x 合入後重跑 arr_post.py check --merged；其他支線登記後重建 stations.json。
- 開關：無
- 衝突／勝出：69419（gap-cap-4 FINAL 與 gap-order-2）、66992（gap-data-4 與 gap-order-3）重複登記，各選一份（見上）。
- 合入後可玩：0
- 還需要：66711 已安裝但第一次對話就前進，等共用 qty-0 多對象規則（同 msq-b 掛鉤 1）；自然路線停在 69410 追星（event-enemies）。

## 第 2 組：職業與職業任務（含 DoH/DoL 職業模型）（29 條）

### 27. adapt-crafting-gathering　〔ready；無 Codex 版〕
- 套用：`work/e27/lanes/adapt-crafting-gathering/FINAL/adapt-crafting-gathering.patch`
- 掛鉤：見 FINAL/HOOKS.md：A1/A2 把 ClassJobIds 8-18 與 11 個 CategoryJobs 加進規則（DoH/DoL 職業任務的前提），B1-B5 為職業解鎖、真實背包交付、製作、採集。
- 開關：OF_DOH（預設關）
- READY 提到的開關：OF_DOH
- 衝突／勝出：日後 c5-*-jobs 若也改 ClassJobIds 那一行，要手動合併。
- 合入後可玩：0；本身 0；A1/A2 後 doh-MIN/WVR/GSM 各 2 個入門任務成為候選
- 還需要：製作封包、合成視窗證據、驗證過的 IDohValues；同場造訪洩漏已修。

### 28. class-ACN　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/class-ACN/FINAL/class-ACN.patch`
- 掛鉤：無程式掛鉤；資料惰性，沒有讀取者。
- 開關：無
- 合入後可玩：0
- 還需要：eobj-interact、event-enemies、quest-battle（THM 另需 emote 與多 NPC 交付）；場景派送實機量測。

### 29. class-ARC　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/class-ARC/FINAL/class-ARC.patch`
- 掛鉤：無程式掛鉤；資料惰性，沒有讀取者。
- 開關：無
- 合入後可玩：0
- 還需要：eobj-interact、event-enemies、quest-battle（THM 另需 emote 與多 NPC 交付）；場景派送實機量測。

### 30. class-CNJ　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/class-CNJ/FINAL/class-CNJ.patch`
- 掛鉤：無程式掛鉤；資料惰性，沒有讀取者。
- 開關：無
- 合入後可玩：0
- 還需要：eobj-interact、event-enemies、quest-battle（THM 另需 emote 與多 NPC 交付）；場景派送實機量測。

### 31. class-GLA　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/class-GLA/FINAL/class-GLA.patch`
- 掛鉤：無程式掛鉤；資料惰性，沒有讀取者。
- 開關：無
- READY 提到的開關：OF_QUEST_ALLOW_HANDOVER
- 衝突／勝出：65799-65801 由 job-PLD 持有定義
- 合入後可玩：0
- 還需要：eobj-interact、event-enemies、quest-battle（THM 另需 emote 與多 NPC 交付）；場景派送實機量測。

### 32. class-LNC　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/class-LNC/FINAL/class-LNC-data.patch`
- 套用：`work/e27/lanes/class-LNC/FINAL/class-LNC-tools.patch`
- 掛鉤：無程式掛鉤；資料惰性，沒有讀取者。
- 開關：無
- 合入後可玩：0
- 還需要：eobj-interact、event-enemies、quest-battle（THM 另需 emote 與多 NPC 交付）；場景派送實機量測。

### 33. class-MRD　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/class-MRD/FINAL/class-MRD-data.patch`
- 套用：`work/e27/lanes/class-MRD/FINAL/class-MRD-tools.patch`
- 掛鉤：無程式掛鉤；資料惰性，沒有讀取者。
- 開關：無
- 合入後可玩：0
- 還需要：eobj-interact、event-enemies、quest-battle（THM 另需 emote 與多 NPC 交付）；場景派送實機量測。

### 34. class-PGL　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/class-PGL/FINAL/class-PGL-data.patch`
- 套用：`work/e27/lanes/class-PGL/FINAL/class-PGL-tools.patch`
- 掛鉤：無程式掛鉤；資料惰性，沒有讀取者。
- 開關：無
- READY 提到的開關：OF_QUEST_ALLOW_HANDOVER
- 衝突／勝出：66098、66102、66103 與 job-MNK 重複：Lv30 以下由本支線持有
- 合入後可玩：0
- 還需要：eobj-interact、event-enemies、quest-battle（THM 另需 emote 與多 NPC 交付）；場景派送實機量測。

### 35. class-THM　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/class-THM/FINAL/class-THM.patch`
- 掛鉤：無程式掛鉤；資料惰性，沒有讀取者。
- 開關：無
- READY 提到的開關：OF_QUEST_ALLOW_HANDOVER、OF_QUEST_BATTLE、OF_QUEST_EMOTE、OF_QUEST_EOBJ、OF_QUEST_EVENT_ENEMIES、OF_QUEST_TRADE_MULTI
- 衝突／勝出：同 id 的檔案在 gap-data-6/1、gap-order-3、gap-data-3、gap-order-4（不同路徑，皆惰性）
- 合入後可玩：0
- 還需要：eobj-interact、event-enemies、quest-battle（THM 另需 emote 與多 NPC 交付）；場景派送實機量測。

### 36. job-BLM　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/job-BLM/FINAL/job-BLM.patch`
- 掛鉤：無程式掛鉤；資料惰性，沒有讀取者。
- 開關：無
- 衝突／勝出：duty-2 FINAL 已不帶這 11 個檔（只剩 8 檔），job-BLM READY 裡的 --exclude 指示已過時，不需要。
- 合入後可玩：0
- 還需要：每個任務都卡未服務能力（多為 eobj-interact、event-enemies、quest-battle）；職業轉換顯示需實機。

### 37. job-BRD　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/job-BRD/FINAL/job-BRD.patch`
- 掛鉤：無程式掛鉤；資料惰性，沒有讀取者。
- 開關：無
- 合入後可玩：0
- 還需要：每個任務都卡未服務能力（多為 eobj-interact、event-enemies、quest-battle）；職業轉換顯示需實機。

### 38. job-DRG　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/job-DRG/FINAL/job-DRG.patch`
- 掛鉤：無程式掛鉤；資料惰性，沒有讀取者。
- 開關：無
- READY 提到的開關：OF_QUEST_ALLOW_HANDOVER
- 合入後可玩：0
- 還需要：每個任務都卡未服務能力（多為 eobj-interact、event-enemies、quest-battle）；職業轉換顯示需實機。

### 39. job-MNK　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/job-MNK/FINAL/job-MNK.patch`
- 掛鉤：無程式掛鉤；資料惰性，沒有讀取者。
- 開關：無
- 衝突／勝出：66098/66102/66103 讓給 class-PGL
- 合入後可玩：0
- 還需要：每個任務都卡未服務能力（多為 eobj-interact、event-enemies、quest-battle）；職業轉換顯示需實機。

### 40. job-PLD　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/job-PLD/FINAL/job-PLD.patch`
- 掛鉤：無程式掛鉤；資料惰性，沒有讀取者。
- 開關：無
- 衝突／勝出：持有 65799-65801 定義
- 合入後可玩：0
- 還需要：每個任務都卡未服務能力（多為 eobj-interact、event-enemies、quest-battle）；職業轉換顯示需實機。

### 41. job-SCH　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/job-SCH/FINAL/job-SCH.patch`
- 掛鉤：無程式掛鉤；資料惰性，沒有讀取者。
- 開關：無
- 衝突／勝出：65995-65997 與 job-SMN 重複：由 job-SMN（或 class-ACN）登記一份，本支線為紀錄
- 合入後可玩：0
- 還需要：每個任務都卡未服務能力（多為 eobj-interact、event-enemies、quest-battle）；職業轉換顯示需實機。

### 42. job-SMN　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/job-SMN/FINAL/job-SMN.patch`
- 掛鉤：無程式掛鉤；資料惰性，沒有讀取者。
- 開關：無
- 衝突／勝出：持有 65995-65997
- 合入後可玩：0
- 還需要：每個任務都卡未服務能力（多為 eobj-interact、event-enemies、quest-battle）；職業轉換顯示需實機。

### 43. job-WAR　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/job-WAR/FINAL/job-WAR.patch`
- 掛鉤：無程式掛鉤；資料惰性，沒有讀取者。
- 開關：無
- 合入後可玩：0
- 還需要：每個任務都卡未服務能力（多為 eobj-interact、event-enemies、quest-battle）；職業轉換顯示需實機。

### 44. job-WHM　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/job-WHM/FINAL/job-WHM.patch`
- 掛鉤：無程式掛鉤；資料惰性，沒有讀取者。
- 開關：無
- 合入後可玩：0
- 還需要：每個任務都卡未服務能力（多為 eobj-interact、event-enemies、quest-battle）；職業轉換顯示需實機。

### 45. doh-ALC　〔ready-data-only；合併 Codex 修正〕
- 套用：`work/e27/lanes/doh-ALC/FINAL/doh-ALC.patch`
- 掛鉤：登記入門任務前需 adapt-crafting-gathering HOOKS A1/A2（職業模型）；每個 id 只從一條支線登記。
- 開關：OF_DOH（製作相關）
- READY 提到的開關：OF_DOH
- 衝突／勝出：adapt-crafting-gathering stage1.json 列有相同任務資料（不同資料夾，無檔案衝突），登記時只取本支線。
- 合入後可玩：0
- 還需要：職業模型、真實背包交付（HQ／數量）、製作或採集取得物品、公會加入 YesNo 回傳與職業轉換的實機量測。

### 46. doh-ARM　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/doh-ARM/FINAL/doh-ARM.patch`
- 掛鉤：登記入門任務前需 adapt-crafting-gathering HOOKS A1/A2（職業模型）；每個 id 只從一條支線登記。
- 開關：OF_DOH（製作相關）
- READY 提到的開關：OF_DOH
- 衝突／勝出：adapt-crafting-gathering stage1.json 列有相同任務資料（不同資料夾，無檔案衝突），登記時只取本支線。
- 合入後可玩：0
- 還需要：職業模型、真實背包交付（HQ／數量）、製作或採集取得物品、公會加入 YesNo 回傳與職業轉換的實機量測。

### 47. doh-BSM　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/doh-BSM/FINAL/doh-BSM.patch`
- 掛鉤：登記入門任務前需 adapt-crafting-gathering HOOKS A1/A2（職業模型）；每個 id 只從一條支線登記。
- 開關：OF_DOH（製作相關）
- READY 提到的開關：OF_DOH
- 衝突／勝出：adapt-crafting-gathering stage1.json 列有相同任務資料（不同資料夾，無檔案衝突），登記時只取本支線。
- 合入後可玩：0
- 還需要：職業模型、真實背包交付（HQ／數量）、製作或採集取得物品、公會加入 YesNo 回傳與職業轉換的實機量測。

### 48. doh-BTN　〔ready-data-only；合併 Codex 修正〕
- 套用：`work/e27/lanes/doh-BTN/FINAL/doh-BTN.patch`
- 掛鉤：登記入門任務前需 adapt-crafting-gathering HOOKS A1/A2（職業模型）；每個 id 只從一條支線登記。
- 開關：交付任務需 OF_QUEST_ALLOW_HANDOVER=1
- READY 提到的開關：OF_QUEST_ALLOW_HANDOVER
- 衝突／勝出：adapt-crafting-gathering stage1.json 列有相同任務資料（不同資料夾，無檔案衝突），登記時只取本支線。
- 合入後可玩：0；11 個只用已服務能力，但需 A1 職業模型、場景表、取得道具的方法
- 還需要：職業模型、真實背包交付（HQ／數量）、製作或採集取得物品、公會加入 YesNo 回傳與職業轉換的實機量測。

### 49. doh-CRP　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/doh-CRP/FINAL/doh-CRP.patch`
- 掛鉤：登記入門任務前需 adapt-crafting-gathering HOOKS A1/A2（職業模型）；每個 id 只從一條支線登記。
- 開關：交付任務需 OF_QUEST_ALLOW_HANDOVER=1
- READY 提到的開關：OF_QUEST_ALLOW_HANDOVER
- 衝突／勝出：adapt-crafting-gathering stage1.json 列有相同任務資料（不同資料夾，無檔案衝突），登記時只取本支線。
- 合入後可玩：0；10 個只用已服務能力，但需製作取得物品（9 個要 HQ）
- 還需要：職業模型、真實背包交付（HQ／數量）、製作或採集取得物品、公會加入 YesNo 回傳與職業轉換的實機量測。

### 50. doh-CUL　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/doh-CUL/FINAL/doh-CUL.patch`
- 掛鉤：登記入門任務前需 adapt-crafting-gathering HOOKS A1/A2（職業模型）；每個 id 只從一條支線登記。
- 開關：無
- 衝突／勝出：adapt-crafting-gathering stage1.json 列有相同任務資料（不同資料夾，無檔案衝突），登記時只取本支線。
- 合入後可玩：0
- 還需要：職業模型、真實背包交付（HQ／數量）、製作或採集取得物品、公會加入 YesNo 回傳與職業轉換的實機量測。

### 51. doh-FSH　〔ready；合併 Codex 修正〕
- 套用：`work/e27/lanes/doh-FSH/FINAL/doh-FSH.patch`
- 掛鉤：READY 判 2 個候選；FSH 不在 ClassJobIds（adapt-crafting-gathering A1 會加 18），是否為登記前提要靠職業轉換實機回答；每個 id 只從一條支線登記。
- 開關：交付任務需 OF_QUEST_ALLOW_HANDOVER=1
- READY 提到的開關：OF_QUEST_ALLOW_HANDOVER
- 衝突／勝出：adapt-crafting-gathering stage1.json 列有相同任務資料（不同資料夾，無檔案衝突），登記時只取本支線。
- 合入後可玩：2（66670 如何加入漁師行會、66643 代理漁頭希希蒲）；候選，未量測；66670 不解鎖職業（ClassJobUnlock 0）
- 還需要：職業模型、真實背包交付（HQ／數量）、製作或採集取得物品、公會加入 YesNo 回傳與職業轉換的實機量測。

### 52. doh-GSM　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/doh-GSM/FINAL/doh-GSM.patch`
- 掛鉤：登記入門任務前需 adapt-crafting-gathering HOOKS A1/A2（職業模型）；每個 id 只從一條支線登記。
- 開關：無
- 衝突／勝出：adapt-crafting-gathering stage1.json 列有相同任務資料（不同資料夾，無檔案衝突），登記時只取本支線。
- 合入後可玩：0；A1/A2 後 2 個候選：65723、66144
- 還需要：職業模型、真實背包交付（HQ／數量）、製作或採集取得物品、公會加入 YesNo 回傳與職業轉換的實機量測。

### 53. doh-LTW　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/doh-LTW/FINAL/doh-LTW.patch`
- 掛鉤：登記入門任務前需 adapt-crafting-gathering HOOKS A1/A2（職業模型）；每個 id 只從一條支線登記。
- 開關：交付任務需 OF_QUEST_ALLOW_HANDOVER=1
- READY 提到的開關：OF_QUEST_ALLOW_HANDOVER
- 衝突／勝出：adapt-crafting-gathering stage1.json 列有相同任務資料（不同資料夾，無檔案衝突），登記時只取本支線。
- 合入後可玩：0
- 還需要：職業模型、真實背包交付（HQ／數量）、製作或採集取得物品、公會加入 YesNo 回傳與職業轉換的實機量測。

### 54. doh-MIN　〔ready；無 Codex 版〕
- 套用：`work/e27/lanes/doh-MIN/FINAL/doh-MIN.patch`
- 掛鉤：登記入門任務前需 adapt-crafting-gathering HOOKS A1/A2（職業模型）；每個 id 只從一條支線登記。
- 開關：交付任務需 OF_QUEST_ALLOW_HANDOVER=1
- READY 提到的開關：OF_QUEST_ALLOW_HANDOVER
- 衝突／勝出：adapt-crafting-gathering stage1.json 列有相同任務資料（不同資料夾，無檔案衝突），登記時只取本支線。
- 合入後可玩：0；A1/A2 與場景表後 2 個候選：65728、66133
- 還需要：職業模型、真實背包交付（HQ／數量）、製作或採集取得物品、公會加入 YesNo 回傳與職業轉換的實機量測。

### 55. doh-WVR　〔ready；合併 Codex 修正〕
- 套用：`work/e27/lanes/doh-WVR/FINAL/doh-WVR.patch`
- 掛鉤：登記入門任務前需 adapt-crafting-gathering HOOKS A1/A2（職業模型）；每個 id 只從一條支線登記。
- 開關：無
- 衝突／勝出：adapt-crafting-gathering stage1.json 列有相同任務資料（不同資料夾，無檔案衝突），登記時只取本支線。
- 合入後可玩：0；A1/A2 後 2 個候選：65725、66070
- 還需要：職業模型、真實背包交付（HQ／數量）、製作或採集取得物品、公會加入 YesNo 回傳與職業轉換的實機量測。

## 第 3 組：任務戰鬥（5 條）

### 56. qb-1　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/qb-1/FINAL/qb-1.patch`
- 掛鉤：要服務某場戰鬥時，把它轉成 data/original-client/quest-battles/instance-bindings.json 的一個 battles[] 條目；起點 OPEN 的不能轉。
- 開關：OF_QUEST_BATTLE=instance＋OF_DUTY=1（預設關）；測試權杖 OF_QB_WIRE names=candidate
- READY 提到的開關：OF_DUTY、OF_QB_WIRE、OF_QUEST_BATTLE
- 衝突／勝出：QB26 歸本支線（qb-2 有相同邊界副本）；QB15、QB18 已在主線且一致。
- 合入後可玩：0
- 還需要：敵人列未綁定（由 blk-qb-enemies 補）、起點 PopRange（L-2）、客戶端名牌檢查（L-5）、波次與動作。

### 57. qb-2　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/qb-2/FINAL/qb-2.patch`
- 掛鉤：要服務某場戰鬥時，把它轉成 data/original-client/quest-battles/instance-bindings.json 的一個 battles[] 條目；起點 OPEN 的不能轉。
- 開關：OF_QUEST_BATTLE=instance＋OF_DUTY=1（預設關）；測試權杖 OF_QB_WIRE names=candidate
- READY 提到的開關：OF_DUTY、OF_QB_WIRE、OF_QUEST_BATTLE
- 衝突／勝出：QB26 歸 qb-1、QB52 歸 qb-3：轉換時跳過本支線的副本。
- 合入後可玩：0
- 還需要：敵人列未綁定（由 blk-qb-enemies 補）、起點 PopRange（L-2）、客戶端名牌檢查（L-5）、波次與動作。

### 58. qb-3　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/qb-3/FINAL/qb-3.patch`
- 掛鉤：要服務某場戰鬥時，把它轉成 data/original-client/quest-battles/instance-bindings.json 的一個 battles[] 條目；起點 OPEN 的不能轉。
- 開關：OF_QUEST_BATTLE=instance＋OF_DUTY=1（預設關）；測試權杖 OF_QB_WIRE names=candidate
- READY 提到的開關：OF_DUTY、OF_QB_WIRE、OF_QUEST_BATTLE
- 衝突／勝出：QB52 歸本支線。
- 合入後可玩：0
- 還需要：敵人列未綁定（由 blk-qb-enemies 補）、起點 PopRange（L-2）、客戶端名牌檢查（L-5）、波次與動作。

### 59. qb-4　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/qb-4/FINAL/qb-4.patch`
- 掛鉤：要服務某場戰鬥時，把它轉成 data/original-client/quest-battles/instance-bindings.json 的一個 battles[] 條目；起點 OPEN 的不能轉。
- 開關：OF_QUEST_BATTLE=instance＋OF_DUTY=1（預設關）；測試權杖 OF_QB_WIRE names=candidate
- READY 提到的開關：OF_DUTY、OF_QB_WIRE、OF_QUEST_BATTLE
- 衝突／勝出：無重疊。
- 合入後可玩：0
- 還需要：敵人列未綁定（由 blk-qb-enemies 補）、起點 PopRange（L-2）、客戶端名牌檢查（L-5）、波次與動作。

### 60. blk-qb-enemies　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/blk-qb-enemies/blk-qb-enemies.patch`
- 掛鉤：以 (questBattleId, levelRow, param) 為鍵，把 bnpcNameId／name／matchLevel／nameplateCheck／evidenceTier／evidencePaths 疊到 build_qb_bindings.py 輸出與 qb-1..4 register；helperLike 列不計擊殺波次。
- 開關：無
- 衝突／勝出：疊加在 qb-1..4 之上，不取代；敵人名稱以本支線為準。是否把資料層 bound 當成可開門，是整合者決定（否則保留 candidate）。
- 合入後可玩：0
- 還需要：QB22/57/58/90-92 未綁、QB87/88 場地、QB53 參數、全部名牌實機檢查。

## 第 4 組：副本與副本解鎖（12 條）

### 61. duty-1　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/duty-1/FINAL/duty-1.patch`
- 掛鉤：補充已追蹤的 duties/cfc-6,8,11,15,57,58.json；bosses[] 以 blk-duty-bosses 為準，本支線提供任務與 clear seq。
- 開關：無
- 衝突／勝出：blk-duty-bosses STATUS 指出本支線把 IC 列 57/58 誤當 CFC（應為 20002/20003）；boss 以 blk-duty-bosses 為準。
- 合入後可玩：0
- 還需要：instance-duty 能力；每個副本一筆實機死亡記錄（BNpcName、BNpcBase、spawn id）與任務階段變化；寶箱、退出與返回獎勵。

### 62. duty-2　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/duty-2/FINAL/duty-2.patch`
- 掛鉤：補充已追蹤的 duties/cfc-16,27,32,72,77,830.json；bosses[] 以 blk-duty-bosses 為準，本支線提供任務與 clear seq。
- 開關：無
- 衝突／勝出：duty2x-b 依賴本支線的 e27-2/cfc-27.json 路徑；FINAL 不含 job-BLM 檔。
- 合入後可玩：0
- 還需要：instance-duty 能力；每個副本一筆實機死亡記錄（BNpcName、BNpcBase、spawn id）與任務階段變化；寶箱、退出與返回獎勵。

### 63. duty-3　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/duty-3/FINAL/duty-3.patch`
- 掛鉤：補充已追蹤的 duties/cfc-59,60,61,79,84.json；bosses[] 以 blk-duty-bosses 為準，本支線提供任務與 clear seq。
- 開關：無
- 衝突／勝出：CFC 60→67881（c5-hw-duties）與 CFC 59→68025（c5-sb-duties）會和 2.0 結果撞鍵，DutyQuestResults 須改成 (cfc, quest) 為鍵。
- 合入後可玩：0
- 還需要：instance-duty 能力；每個副本一筆實機死亡記錄（BNpcName、BNpcBase、spawn id）與任務階段變化；寶箱、退出與返回獎勵。

### 64. duty2x-a　〔ready-data-only；合併 Codex 修正〕
- 套用：`work/e27/lanes/duty2x-a/FINAL/duty2x-a.patch`
- 掛鉤：新副本需要 cfc-<n>.json 與 duties/index.json 條目，DutyHost 才能進入；本支線只提供 boss 與資料。
- 開關：無
- 衝突／勝出：gap-unlock-1/2 期待 cfc-<n>.json 帶 unlock.msqQuest，本支線不提供。
- 合入後可玩：0
- 還需要：instance-duty／8 人討伐戰與 AI 隊友招募、死亡→通關觸發的實機記錄、7.3 BNpcBase 與擺放。

### 65. duty2x-b　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/duty2x-b/FINAL/duty2x-b.patch`
- 掛鉤：新副本需要 cfc-<n>.json 與 duties/index.json 條目，DutyHost 才能進入；本支線只提供 boss 與資料。
- 開關：無
- 衝突／勝出：需先套 duty-2（cfc-27 路徑）。
- 合入後可玩：0
- 還需要：instance-duty／8 人討伐戰與 AI 隊友招募、死亡→通關觸發的實機記錄、7.3 BNpcBase 與擺放。

### 66. duty2x-c　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/duty2x-c/FINAL/duty2x-c.patch`
- 掛鉤：新副本需要 cfc-<n>.json 與 duties/index.json 條目，DutyHost 才能進入；本支線只提供 boss 與資料。
- 開關：無
- 衝突／勝出：無。
- 合入後可玩：0
- 還需要：instance-duty／8 人討伐戰與 AI 隊友招募、死亡→通關觸發的實機記錄、7.3 BNpcBase 與擺放。

### 67. blk-duty-bosses　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/blk-duty-bosses/blk-duty-bosses.patch`
- 掛鉤：每個副本手動把 boss-<cfc>.json 的 role／bnpcNameId／tcName 依序抄進 cfc-N.json bosses[]，並更新 counts.bosses 與 duties/index.json；只有 creditBases 能觸發 boss-down。
- 開關：無
- 衝突／勝出：與 duty-1/2/3 同 14 個 CFC：bosses[] 採本支線（較新，含順序與排除列）；duty-1/2/3 留任務與 clear seq。
- 合入後可玩：0
- 還需要：每個副本最終 actor 死亡時的名稱、base、spawn id 與通關橫幅（先做 830、72、59）；助手同名問題。

### 68. blk-exp-route　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/blk-exp-route/FINAL/blk-exp-route.patch`
- 掛鉤：最小且照原版的修正：在 duties/clear-exp.json 補 CFC 11／13／5 的 InstanceClearExp（94,200／99,600／114,700），並讓 CFC 13、5 與解鎖任務 66515、66550 可玩。
- 開關：無
- 合入後可玩：0
- 還需要：原版每隻怪 EXP、FATE 與理符 EXP 仍 OPEN；目前只靠任務 EXP 到 Lv42。

### 69. gap-unlock-1　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/gap-unlock-1/FINAL/gap-unlock-1.patch`
- 掛鉤：登記 5 個候選要擁有者決定；副本解鎖效果（掛鉤 1）目前沒有消費者。
- 開關：無
- 衝突／勝出：66060 只留本支線的退役紀錄，永不提供；66237 由 open-chocobo 持有。
- 合入後可玩：0；擁有者同意登記後 5 個（66300、66550、66233、66744、66752），但完成也不解鎖副本
- 還需要：副本解鎖效果消費者、回報場景封包與解鎖圖像。

### 70. gap-unlock-2　〔ready-data-only；比對過 Codex 版、未採用〕
- 套用：`work/e27/lanes/gap-unlock-2/FINAL/gap-unlock-2.patch`
- 掛鉤：同 gap-unlock-1：登記要擁有者決定。
- 開關：無
- 衝突／勝出：66925 與 side-shroud 重複：採本支線。
- 合入後可玩：0；擁有者同意後 2 個可服務（66406、66515），另 4 個需 70058 授予
- 還需要：副本解鎖效果（S1）、Content Finder 出現與否的實機量測。

### 71. c5-sys-loot-coffers　〔ready；只採 Codex 文件修正〕
- 套用：`work/e27/lanes/c5-sys-loot-coffers/FINAL/c5-sys-loot-coffers.patch`
- 掛鉤：見 FINAL/HOOKS.md：H1-H3＋F1。
- 開關：OF_E27_LOOT_COFFERS（預設關）
- READY 提到的開關：OF_E27_LOOT_COFFERS
- 合入後可玩：0；修正既有行為：滿包時天然要害沙斯塔夏溶洞通關寶箱不再被消耗（31423 不再遺失）
- 還需要：滿包點寶箱、騰出格子後再點的實機量測。

### 72. c5-sys-weather-time　〔ready；合併 Codex 修正〕
- 套用：`work/e27/lanes/c5-sys-weather-time/FINAL/c5-sys-weather-time-0002.patch`
- 掛鉤：見 FINAL/HOOKS.md。
- 開關：OF_E27_WEATHER_DUTY（預設關）
- READY 提到的開關：OF_E27_WEATHER_DUTY
- 合入後可玩：0；單一 WeatherRate 的副本進場天氣改用表值（793 列，212 列與目前固定晴朗不同）
- 還需要：實機：副本 InitZone 天氣位元組是否被用戶端採用。

## 第 5 組：自動循環（8 條）

### 73. rotation-MRD　〔ready；無 Codex 版〕
- 套用：`work/e27/lanes/rotation-MRD/FINAL/0001-mrd-war-class-spec-lv1-50.patch`
- 不套：work/e27/lanes/rotation-MRD/FINAL/0002-jobdata-class-spec-hook-switch.patch（併入合併掛鉤）
- 掛鉤：JobData.cs 掛鉤改用合併版（見 rotation-ARC）；本支線 FINAL/0002 不單獨套。
- 開關：OF_MRD_CLASS_SPEC=1（預設關）
- READY 提到的開關：OF_MRD_CLASS_SPEC、OF_SPEC_ROTATION
- 合入後可玩：0
- 還需要：Lv4-5 單體連擊、Lv10-25 兩目標超壓斧等實機量測。

### 74. rotation-GLA　〔ready；無 Codex 版〕
- 套用：`work/e27/lanes/rotation-GLA/FINAL/0001-gla-pld-spec-overlay.patch`
- 不套：work/e27/lanes/rotation-GLA/FINAL/0002-optional-loader-hook.patch（併入合併掛鉤）
- 掛鉤：JobData.cs 掛鉤改用合併版。
- 開關：OF_GLA_SPEC_OVERLAY=1（預設關）
- READY 提到的開關：OF_GLA_SPEC_OVERLAY
- 合入後可玩：0
- 還需要：日全蝕兩目標、戰逃反應時機等實機量測。

### 75. rotation-ARC　〔ready；無 Codex 版〕
- 套用：`work/e27/lanes/rotation-ARC/FINAL/01-arc-brd-spec-overlay.patch`
- 不套：work/e27/lanes/rotation-ARC/FINAL/02-ACTIVATE-jobdata-hook.patch（併入合併掛鉤）
- 掛鉤：JobData.cs 合併掛鉤在 rotation-THM 0001 之後套（四個開關都保留）。BRD overlay 要等 H3（BRD 改走 spec 路徑）才會生效。
- 開關：OF_ARC_SPEC_OVERLAY=1（預設關）
- READY 提到的開關：OF_ARC_SPEC_OVERLAY、OF_SPEC_ROTATION、OF_THM_SPEC_OVERLAY
- 合入後可玩：0
- 還需要：風蝕箭節奏等實機量測；H2/H3 工程決定。

### 76. rotation-THM　〔ready；無 Codex 版〕
- 套用：`work/e27/lanes/rotation-THM/FINAL/0001-thm-spec-overlay-and-checks.patch`
- 套用：`work/e27/lanes/rotation-ARC/FINAL/OPTIONAL-merged-jobdata-hooks-MRD-GLA-ARC-THM.patch.txt`；JobData.cs 合併掛鉤（MRD/GLA/ARC/THM 四行，各自預設關）；取代四條支線各自的 JobData.cs 掛鉤
- 不套：work/e27/lanes/rotation-THM/FINAL/0003-jobdata-overlay-hook-OF_THM_SPEC_OVERLAY.patch（併入合併掛鉤）
- 不套：work/e27/lanes/rotation-THM/FINAL/HELD-0002-spec-target-for-element-transitions.patch.txt（保留：改變 BLM 傷害，未做隊伍量測）
- 掛鉤：0001 加 0003（以合併掛鉤取代）；0002 保留不套。
- 開關：OF_THM_SPEC_OVERLAY=1（預設關，且 OF_SPEC_ROTATION 不為 0）
- READY 提到的開關：OF_GLA_SPEC_OVERLAY、OF_MRD_CLASS_SPEC、OF_SPEC_ROTATION、OF_THM_SPEC_OVERLAY、OF_THM_SPEC_OVERLAY_
- 合入後可玩：0
- 還需要：開關打開時跑 Server.Checks PacingChecks；THM Lv35-51 不再空轉、BLM 冰火轉換的實機量測。

### 77. rotation-CNJ　〔ready；無 Codex 版〕
- 套用：`work/e27/lanes/rotation-CNJ/FINAL/0001-cnj-whm-spec-overlay-and-checks.patch`
- 套用：`work/e27/lanes/rotation-CNJ/FINAL/0002-optional-originalfront-hook.patch`
- 掛鉤：0002 是 OriginalFront/Program.cs 一行掛鉤（預設關）。
- 開關：OF_CNJ_SPEC_OVERLAY=1（預設關）
- READY 提到的開關：OF_CNJ_SPEC_OVERLAY、OF_SPEC_ROTATION
- 衝突／勝出：Program.cs 另一處只有 wire-gathering 的 hooks-reference（不套），無衝突。
- 合入後可玩：0
- 還需要：136 個效果的客戶端接受度、DoT 時機。

### 78. rotation-LNC　〔ready；無 Codex 版〕
- 套用：`work/e27/lanes/rotation-LNC/FINAL/01-lnc-life-surge-data.patch`
- 套用：`work/e27/lanes/rotation-LNC/FINAL/02-lnc-rotation-checks.patch`
- 掛鉤：無；資料改動套上即生效，回退 patch 才關。
- 開關：無（套上即生效）
- READY 提到的開關：OF_SPEC_ROTATION
- 合入後可玩：0
- 還需要：龍劍後顯示的狀態 116 或 2175、oGCD 穿插是否被接受。
- 注意：套上即生效，沒有開關。

### 79. rotation-PGL　〔ready；無 Codex 版〕
- 套用：`work/e27/lanes/rotation-PGL/FINAL/02-pgl-mnk-gauges-engine.patch`
- 不套：work/e27/lanes/rotation-PGL/FINAL/01-pgl-mnk-data.patch（02 的子集，只在拒絕引擎掛鉤時改用）
- 掛鉤：02 自帶 Casting.cs×2、Kit.cs、RoleRotation.cs、GameplayKeys.cs 一行掛鉤；若拒絕引擎掛鉤改套 01（兩者不可疊）。
- 開關：無（套上即生效）
- READY 提到的開關：OF_SPEC_ROTATION
- 合入後可玩：0
- 還需要：前端 gauge_wire.py 沒有 MNK 表；疾風迅雷 GCD、鬥氣顯示實機量測。
- 注意：套上即生效，沒有開關。

### 80. rotation-ACN　〔ready；無 Codex 版〕
- 套用：`work/e27/lanes/rotation-ACN/FINAL/rotation-ACN-0001-new-files.patch`
- 套用：`work/e27/lanes/rotation-ACN/FINAL/rotation-ACN-0002-activation-class-files.patch`
- 套用：`work/e27/lanes/rotation-ACN/FINAL/rotation-ACN-0003-manifest-line.patch`
- 掛鉤：0001 惰性；0002/0003 改現有職業檔與 catalog-manifest，套上即生效。
- 開關：無（0002/0003 套上即生效）
- READY 提到的開關：OF_QUEST_LOCK_INTERIM、OF_SPEC_ROTATION
- 合入後可玩：0
- 還需要：召喚與寶石形態效果（Action 25798 等）的客戶端接受度。
- 注意：套上即生效，沒有開關。

## 第 6 組：2.0 支線內容與系統（45 條）

### 81. blk-territories-arr　〔partial-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/blk-territories-arr/blk-territories-arr.patch`；排除 144.json
- 套用：`work/e27/lanes/blk-npcs-sb/blk-npcs-sb.patch`；只取 144.json；只取 144 金碟遊樂園：blk-npcs-sb 版有 138 NPC（含本支線 14 個 instanceId）、73 EObj，且帶 handlers；本支線 14 列 handlers 為空，但 levelRow／layer 與 2 列位置和 sb 版不同，不是乾淨超集
- 不套：work/e27/lanes/blk-territories-arr/blk-territories-arr-siblings.patch（可選，沒有任務依賴）
- 掛鉤：合入後主線要重跑 tools/server/build_served_index.py；144/250/340/341/388 要烘焙 pack 才能服務。siblings patch（40 檔）可選，不在套用清單。
- 開關：無
- 衝突／勝出：npcs/144.json 與 blk-npcs-sb 重複：本清單建議採 blk-npcs-sb（內容較完整，帶 handlers/appearance），本支線的 144 排除；兩版 levelRow 與 layer 不同，要以本支線檢查器 --applied 重跑確認（屬本清單建議，非 lane 指定）。
- 合入後可玩：0
- 還需要：served-index 重建；部分為 stub。

### 82. side-lanoscea　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/side-lanoscea/FINAL/side-lanoscea.patch`
- 掛鉤：見 FINAL/HOOKS.md／register.json；把可登記的任務加進 playable.json。
- 開關：交付任務需 OF_QUEST_ALLOW_HANDOVER=1
- READY 提到的開關：OF_QUEST_ALLOW_HANDOVER
- 衝突／勝出：66747 解鎖 c5-sys-treasure-hunt（先套本支線）。blk-exp-route 的 questId 是誤報。
- 合入後可玩：19；39 個已登記中 19 個依前置可達；全部未實機
- 還需要：場景順序實機（G1）、事件道具與 NpcTrade（G3）、擊殺計數綁定（G2）。

### 83. side-north　〔ready-data-only；採 Codex 版〕
- 套用：`work/e27/lanes/side-north/FINAL/side-north.patch`
- 掛鉤：見 FINAL/HOOKS.md／register.json；把可登記的任務加進 playable.json。
- 開關：交付任務需 OF_QUEST_ALLOW_HANDOVER=1
- READY 提到的開關：OF_QUEST_ALLOW_HANDOVER、OF_SCENES_NEW
- 衝突／勝出：66957 由 open-glamour 持有獎勵，保留到其授予掛鉤落地。
- 合入後可玩：5；19 個合入中 5 個可達；66846、66957 因獎勵消費者未服務而保留；全部未實機
- 還需要：場景順序實機（G1）、事件道具與 NpcTrade（G3）、擊殺計數綁定（G2）。

### 84. side-shroud　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/side-shroud/FINAL/side-shroud.patch`
- 掛鉤：見 FINAL/HOOKS.md／register.json；把可登記的任務加進 playable.json。
- 開關：交付任務需 OF_QUEST_ALLOW_HANDOVER=1
- 衝突／勝出：66236（gap-order-1）、67096（gap-order-6/open-chocobo）、66925（gap-unlock-2）不採本支線版本。
- 合入後可玩：15；registerNow:false，整合者要逐一登記；15 個前置都已服務；全部未實機
- 還需要：場景順序實機（G1）、事件道具與 NpcTrade（G3）、擊殺計數綁定（G2）。

### 85. side-thanalan　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/side-thanalan/FINAL/side-thanalan.patch`
- 掛鉤：見 FINAL/HOOKS.md／register.json；把可登記的任務加進 playable.json。
- 開關：交付任務需 OF_QUEST_ALLOW_HANDOVER=1
- 衝突／勝出：66241 另有 Codex takeover2/quest-66241，採本支線；66235 由 open-dye 使用（本支線保留）。
- 合入後可玩：26；40 個已登記中 26 個依前置可達；全部未實機
- 還需要：場景順序實機（G1）、事件道具與 NpcTrade（G3）、擊殺計數綁定（G2）。

### 86. leve　〔ready-data-only；合併 Codex 修正〕
- 套用：`work/e27/lanes/leve/FINAL/leve.patch`
- 掛鉤：無程式掛鉤；資料或規則庫，預設不被呼叫。
- 開關：OF_E27_LEVES
- READY 提到的開關：OF_E27_LEVES
- 衝突／勝出：open-levequest 是解鎖任務與發布人的唯一來源。
- 合入後可玩：0
- 還需要：理符戰鬥與發布人資料；leve-0001 有一行測試要注意（見 open-levequest）。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 87. open-levequest　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/open-levequest/FINAL/open-levequest-final.patch`
- 掛鉤：無程式掛鉤；資料或規則庫，預設不被呼叫。
- 開關：無
- 合入後可玩：0
- 還需要：16 個解鎖任務、53 位發布人、88 個 Lv1-15 戰鬥理符的唯一來源。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 88. c5-sys-leves　〔ready；無 Codex 版〕
- 套用：`work/e27/lanes/c5-sys-leves/FINAL/c5-sys-leves-0001.patch`
- 掛鉤：見 FINAL/HOOKS.md。
- 開關：OF_E27_LEVES
- READY 提到的開關：OF_E27_LEVES
- 衝突／勝出：open-levequest 是解鎖任務與發布人的唯一來源。
- 合入後可玩：0
- 還需要：理符日誌規則（C#）；需 GuildLeve 視窗封包與 director 0x8001。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 89. fate-1　〔ready-data-only；比對過 Codex 版、未採用〕
- 套用：`work/e27/lanes/fate-1/FINAL/fate-1.patch`
- 掛鉤：無程式掛鉤；資料或規則庫，預設不被呼叫。
- 開關：OF_E27_FATE1
- READY 提到的開關：OF_E27_FATE1
- 衝突／勝出：與 c5-sys-fates 共 80 個 FATE id，名稱一致；位置與怪物取本支線。
- 合入後可玩：0
- 還需要：207 個 FATE 的位置與怪物；規則在 c5-sys-fates。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 90. fate-2　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/fate-2/FINAL/fate-2.patch`
- 掛鉤：無程式掛鉤；資料或規則庫，預設不被呼叫。
- 開關：OF_E27_FATE2
- READY 提到的開關：OF_E27_FATE2
- 衝突／勝出：與 c5-sys-fates 共 71 個 FATE id；fate-1 與本支線 id 不重疊。
- 合入後可玩：0
- 還需要：182 列；與 fate-1 不重疊。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 91. c5-sys-fates　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/c5-sys-fates/FINAL/c5-sys-fates-0001.patch`
- 掛鉤：見 FINAL/HOOKS.md。
- 開關：OF_E27_FATES
- READY 提到的開關：OF_E27_FATES
- 合入後可玩：0
- 還需要：FATE 唯一規則主機；需 FATE 封包。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 92. open-aetheryte　〔ready-data-only；合併 Codex 修正〕
- 套用：`work/e27/lanes/open-aetheryte/FINAL/open-aetheryte-FINAL.patch`
- 掛鉤：無程式掛鉤；資料或規則庫，預設不被呼叫。
- 開關：無
- 合入後可玩：0
- 還需要：以太之光資料。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 93. wire-teleport　〔ready；合併 Codex 修正〕
- 套用：`work/e27/lanes/wire-teleport/FINAL/wire-teleport-0001.patch`
- 掛鉤：見 FINAL/HOOKS.md。
- 開關：OF_E27_TELEPORT／OF_AETHERNET_VALIDATE_SOURCE
- READY 提到的開關：OF_AETHERNET_VALIDATE_SOURCE、OF_E27_TELEPORT
- 衝突／勝出：取代 sys-teleport（互斥）。
- 合入後可玩：0
- 還需要：取代 sys-teleport；開關要等 ctx.Territory 實機量測後再開。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 94. open-chocobo　〔ready-data-only；合併 Codex 修正〕
- 套用：`work/e27/lanes/open-chocobo/FINAL/open-chocobo-FINAL.patch`
- 掛鉤：無程式掛鉤；資料或規則庫，預設不被呼叫。
- 開關：無
- 合入後可玩：0
- 還需要：陸行鳥任務（66236-66238、67096 登記者）。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 95. c5-sys-chocobo-companion　〔ready；合併 Codex 修正〕
- 套用：`work/e27/lanes/c5-sys-chocobo-companion/FINAL/c5-sys-chocobo-companion-FINAL.patch`
- 掛鉤：見 FINAL/HOOKS.md。
- 開關：OF_E27_CHOCOBO_COMPANION
- READY 提到的開關：OF_CLASS_CHANGE、OF_E27_CHOCOBO_COMPANION
- 合入後可玩：0
- 還需要：採 Codex HOOKS 的 H3 try/catch；召喚一律拒絕直到 spawn 封包量到。用 FINAL/apply_hooks.py。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 96. open-dye　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/open-dye/FINAL/open-dye.patch`
- 掛鉤：無程式掛鉤；資料或規則庫，預設不被呼叫。
- 開關：無
- 合入後可玩：0
- 還需要：染色表；c5-sys-glamour 讀它。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 97. open-glamour　〔ready-data-only；比對過 Codex 版、未採用〕
- 套用：`work/e27/lanes/open-glamour/FINAL/open-glamour.patch`
- 掛鉤：無程式掛鉤；資料或規則庫，預設不被呼叫。
- 開關：無
- 衝突／勝出：side-north 的 66957 等本支線授予掛鉤。
- 合入後可玩：0
- 還需要：幻化資料；c5-sys-glamour 讀它（先套）。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 98. c5-sys-glamour　〔ready；無 Codex 版〕
- 套用：`work/e27/lanes/c5-sys-glamour/FINAL/c5-sys-glamour-0001.patch`
- 掛鉤：見 FINAL/HOOKS.md。
- 開關：OF_E27_GLAMOUR
- READY 提到的開關：OF_E27_GLAMOUR
- 合入後可玩：0
- 還需要：需投影台 EObj 2009439 擺放與持久化欄位。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 99. open-grand-company　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/open-grand-company/FINAL/open-grand-company.patch`
- 掛鉤：無程式掛鉤；資料或規則庫，預設不被呼叫。
- 開關：無
- READY 提到的開關：OF_GC
- 衝突／勝出：必須先於 c5-sys-grand-company。
- 合入後可玩：0
- 還需要：唯一 GC 規則；必須先於 c5-sys-grand-company。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 100. c5-sys-grand-company　〔ready；無 Codex 版〕
- 套用：`work/e27/lanes/c5-sys-grand-company/FINAL/c5-sys-grand-company-0001.patch`
- 掛鉤：見 FINAL/HOOKS.md。
- 開關：OF_E27_GC
- READY 提到的開關：OF_E27_GC、OF_E27_GC_SEAL_SLOTS
- 合入後可玩：0
- 還需要：event_flow.py 兩個前端掛鉤（F1/F2，檔案為 CRLF）。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 101. open-guildhest　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/open-guildhest/FINAL/open-guildhest.patch`
- 掛鉤：無程式掛鉤；資料或規則庫，預設不被呼叫。
- 開關：無
- 合入後可玩：0
- 還需要：14 個行會令（CFC 42-55）與 3 個解鎖任務；整合 open-levequest 與 side 後重跑檢查器。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 102. open-hunting-log　〔ready-data-only；採 Codex 版〕
- 套用：`work/e27/lanes/open-hunting-log/FINAL/open-hunting-log-final.patch`
- 掛鉤：無程式掛鉤；資料或規則庫，預設不被呼叫。
- 開關：無
- 衝突／勝出：採 Codex 0002，不可再套 0001（同路徑）。
- 合入後可玩：0
- 還需要：採 Codex 0002 完整取代 0001（兩者加同路徑，絕不同時套）。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 103. c5-sys-hunts　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/c5-sys-hunts/FINAL/c5-sys-hunts-0001.patch`
- 掛鉤：見 FINAL/HOOKS.md。
- 開關：OF_E27_HUNTS
- READY 提到的開關：OF_E27_HUNTS
- 合入後可玩：0
- 還需要：討伐令。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 104. open-materia　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/open-materia/FINAL/open-materia-final.patch`
- 掛鉤：無程式掛鉤；資料或規則庫，預設不被呼叫。
- 開關：無
- READY 提到的開關：OF_QUEST_ALLOW_HANDOVER
- 合入後可玩：0
- 還需要：魔晶石解鎖；需 GeneralAction 授予。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 105. wire-repair-materia　〔ready；無 Codex 版〕
- 套用：`work/e27/lanes/wire-repair-materia/FINAL/wire-repair-materia-FINAL.patch`
- 掛鉤：見 FINAL/HOOKS.md。
- 開關：OF_REPAIR
- READY 提到的開關：OF_REPAIR、OF_SCENE_PROBE
- 衝突／勝出：取代 sys-repair。
- 合入後可玩：0
- 還需要：取代 sys-repair；64 個修理 NPC 只辨識。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 106. open-retainer　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/open-retainer/FINAL/open-retainer-final.patch`
- 掛鉤：無程式掛鉤；資料或規則庫，預設不被呼叫。
- 開關：無
- READY 提到的開關：OF_QUEST_EVENT_ENEMIES
- 合入後可玩：0
- 還需要：雇員解鎖任務與櫃台；c5-sys-retainers 互補。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 107. c5-sys-retainers　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/c5-sys-retainers/FINAL/c5-sys-retainers-0001.patch`
- 掛鉤：見 FINAL/HOOKS.md。
- 開關：OF_E27_RETAINERS
- READY 提到的開關：OF_E27_RETAINERS
- 合入後可玩：0
- 還需要：1104 列雇員探險目錄。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 108. c5-sys-treasure-hunt　〔ready；只採 Codex 文件修正〕
- 套用：`work/e27/lanes/c5-sys-treasure-hunt/FINAL/c5-sys-treasure-hunt.patch`
- 掛鉤：見 FINAL/HOOKS.md。
- 開關：OF_TREASURE_HUNT
- READY 提到的開關：OF_TREASURE_HUNT
- 衝突／勝出：需 side-lanoscea 的 66747 先合入。
- 合入後可玩：0
- 還需要：寶物地圖；66747 來自 side-lanoscea（先套）。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 109. c5-sys-achievements　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/c5-sys-achievements/FINAL/c5-sys-achievements-FINAL.patch`
- 掛鉤：見 FINAL/HOOKS.md。
- 開關：無
- 合入後可玩：0
- 還需要：708 條成就規則已備，但沒有成就封包與事件來源。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 110. c5-sys-beast-tribes　〔ready；無 Codex 版〕
- 套用：`work/e27/lanes/c5-sys-beast-tribes/FINAL/c5-sys-beast-tribes-FINAL.patch`
- 掛鉤：見 FINAL/HOOKS.md。
- 開關：OF_TRIBE
- READY 提到的開關：OF_TRIBE、OF_TRIBE_PER_TRIBE_DAILY、OF_TRIBE_RESET_UTC_HOUR
- 合入後可玩：0
- 還需要：用 FINAL/apply_hooks.py；沒有蠻族任務在 playable.json，掛鉤不會觸發。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 111. c5-sys-collections　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/c5-sys-collections/FINAL/c5-sys-collections.patch`
- 掛鉤：見 FINAL/HOOKS.md。
- 開關：OF_COLLECTIONS
- READY 提到的開關：OF_COLLECTIONS、OF_STORE
- 合入後可玩：0
- 還需要：探索筆記 340 條等實機封包。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 112. c5-sys-emotes　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/c5-sys-emotes/FINAL/c5-sys-emotes-0001.patch`
- 掛鉤：見 FINAL/HOOKS.md。
- 開關：OF_E27_EMOTES
- READY 提到的開關：OF_E27_EMOTES、OF_QUEST_EMOTE
- 合入後可玩：0
- 還需要：只交叉核對既有 E26 情感動作路徑。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 113. c5-sys-npc　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/c5-sys-npc/FINAL/c5-sys-npc.patch`
- 掛鉤：見 FINAL/HOOKS.md。
- 開關：無
- 合入後可玩：0
- 還需要：美容師、改名、CustomTalk；美容費用沒有本機來源。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 114. c5-sys-fishing　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/c5-sys-fishing/FINAL/c5-sys-fishing.patch`
- 掛鉤：無程式掛鉤；資料或規則庫，預設不被呼叫。
- 開關：無
- 合入後可玩：0
- 還需要：釣場資料；釣魚在範圍內，等封包（擁有者已決定照原版）。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 115. sys-gathering　〔ready；無 Codex 版〕
- 套用：`work/e27/lanes/sys-gathering/FINAL/gathering-default-off.patch`
- 掛鉤：無程式掛鉤；資料或規則庫，預設不被呼叫。
- 開關：OF_GATHER
- READY 提到的開關：OF_GATHER
- 合入後可玩：0
- 還需要：wire-gathering 的編譯前提（先套）。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 116. wire-gathering　〔ready；採 Codex 版〕
- 套用：`work/e27/lanes/wire-gathering/FINAL/wire-gathering.patch`
- 不套：work/e27/lanes/wire-gathering/FINAL/hooks-reference.patch（參考，不套）
- 掛鉤：見 FINAL/HOOKS.md。
- 開關：OF_GATHER 等
- READY 提到的開關：OF_DOH、OF_GATHER、OF_GATHER_HANDLER_TYPE、OF_GATHER_SCENE、OF_GATHER_SELECT_MAP、OF_SCENE_PROBE
- 衝突／勝出：依賴 sys-gathering；採集規則擁有者要在 sys-gathering 與 adapt-crafting-gathering 之間選一。
- 合入後可玩：0
- 還需要：採 Codex patch；hooks-reference.patch 只作參考，掛鉤照 HOOKS.md 依錨點手動插入。採集規則擁有者（sys-gathering 或 adapt-crafting-gathering DohStage1Rules）由整合者選一。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 117. wire-crafting　〔ready；無 Codex 版〕
- 套用：`work/e27/lanes/wire-crafting/FINAL/wire-crafting.patch`
- 掛鉤：見 FINAL/HOOKS.md。
- 開關：OF_CRAFT
- READY 提到的開關：OF_CRAFT、OF_CRAFT_LOG_LINES、OF_DOH
- 衝突／勝出：Program.cs 錨點與 wire-gathering 相同。
- 合入後可玩：0
- 還需要：Program.cs 錨點與 wire-gathering 相同，依錨點插入不要疊 diff；規則由 adapt-crafting-gathering 提供。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 118. sys-gold-saucer　〔ready；無 Codex 版〕
- 套用：`work/e27/lanes/sys-gold-saucer/FINAL/gold-saucer-final.patch`
- 掛鉤：無程式掛鉤；資料或規則庫，預設不被呼叫。
- 開關：OF_SAUCER
- READY 提到的開關：OF_SAUCER
- 合入後可玩：0
- 還需要：幻卡等；帳本只在記憶體。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 119. wire-gold-saucer　〔ready；無 Codex 版〕
- 套用：`work/e27/lanes/wire-gold-saucer/FINAL/wire-gold-saucer-FINAL.patch`
- 掛鉤：見 FINAL/HOOKS.md。
- 開關：OF_SAUCER
- READY 提到的開關：OF_SAUCER
- 合入後可玩：0
- 還需要：與 sys-gold-saucer 互補。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 120. sys-housing　〔ready；採 Codex 版〕
- 套用：`work/e27/lanes/sys-housing/FINAL/housing-final.patch`
- 掛鉤：無程式掛鉤；資料或規則庫，預設不被呼叫。
- 開關：OF_HOUSING
- READY 提到的開關：OF_HOUSING
- 合入後可玩：0
- 還需要：採 Codex proposal（與修正版逐位元相同）。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 121. wire-housing　〔ready；無 Codex 版〕
- 套用：`work/e27/lanes/wire-housing/FINAL/wire-housing-FINAL.patch`
- 掛鉤：見 FINAL/HOOKS.md。
- 開關：OF_HOUSING
- READY 提到的開關：OF_HOUSING
- 合入後可玩：0
- 還需要：只接受雷雷納斯→海霧村一條，且 339 尚未服務。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 122. wire-mounts-minions　〔ready；無 Codex 版〕
- 套用：`work/e27/lanes/wire-mounts-minions/FINAL/wire-mounts-minions-FINAL.patch`
- 掛鉤：見 FINAL/HOOKS.md。
- 開關：OF_E27_MOUNTS_MINIONS
- READY 提到的開關：OF_E27_MOUNTS_MINIONS、OF_STORE
- 衝突／勝出：取代 sys-mounts；不要再套 Codex mounts.patch。
- 合入後可玩：0
- 還需要：取代 sys-mounts；不要再套 Codex mounts.patch。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 123. wire-shops　〔ready；無 Codex 版〕
- 套用：`work/e27/lanes/wire-shops/FINAL/wire-shops.patch`
- 掛鉤：見 FINAL/HOOKS.md。
- 開關：OF_SHOP_BUYBACK_VALIDATE
- READY 提到的開關：OF_E27_SHOPS_PROBE、OF_E27_SHOPS_PROBE_LOG、OF_SHOP_BUYBACK_VALIDATE
- 衝突／勝出：取代 sys-shops（互斥）。
- 合入後可玩：0
- 還需要：取代 sys-shops。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 124. adapt-mail　〔ready；無 Codex 版〕
- 套用：`work/e27/lanes/adapt-mail/FINAL/adapt-mail.patch`
- 掛鉤：見 FINAL/HOOKS.md。
- 開關：OF_ADAPT_MAIL 等
- READY 提到的開關：OF_ADAPT_MAIL、OF_ADAPT_MAIL_352、OF_ADAPT_MAIL_COMPANION、OF_ADAPT_MAIL_STATUS_REF、OF_ADAPT_MAIL_STORE、OF_DUTY、OF_STORE、OF_STORE_MAIL
- 衝突／勝出：取代 c5-sys-mail。
- 合入後可玩：0
- 還需要：擁有者決定的 NPC 模擬郵件（改編）；用 FINAL/apply_hooks_host.py、apply_hooks_bridge.py；與 adapt-market 一起建置過。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

### 125. adapt-market　〔ready；無 Codex 版〕
- 套用：`work/e27/lanes/adapt-market/FINAL/e27-adapt-market-1-core.patch`
- 套用：`work/e27/lanes/adapt-market/FINAL/e27-adapt-market-2-glue.patch`
- 掛鉤：見 FINAL/HOOKS.md。
- 開關：OF_E27_MARKET（預設關）
- READY 提到的開關：OF_E27_MARKET、OF_E27_MARKET_VIRTUAL_RETAINER
- 衝突／勝出：取代 c5-sys-market。
- 合入後可玩：0
- 還需要：擁有者決定的 NPC 模擬市場（改編）；兩個 patch 依序套，再用 FINAL/apply_hooks.py；LogMessage 398/399 的 Town 參數留空。（實機量測見 FINAL/READY.md；本項不新增可玩任務）

## 第 7 組：資料片（等級上限→蒼天→紅蓮→漆黑→曉月→黃金）（46 條）

### 126. blk-level-cap　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/blk-level-cap/blk-level-cap.patch`
- 掛鉤：HOOKS.md A1-A8：依階段提高 MAX_LEVEL，各階段 EXP、能力值、技能資料都到位後才提高。quest-exp-1-100.json 可直接替換（1-60 列與現檔相同）。
- 開關：無
- 衝突／勝出：c5-sb-optional 的 quest-exp-61-70.json 與本支線 61-70 列逐值相同：採本支線（涵蓋 1-100），c5-sb-optional 那份保持惰性。RPR/SGE 起始組 21 列不屬任何支線、VPR/PCT 11 列重複（HOOKS C，整合者指派）。
- 合入後可玩：0
- 還需要：45 個中間等級的 MAIN、LevelHP、K 沒有來源；Lv50 以上裝備與怪物 HP。

### 127. blk-npcs-hw　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/blk-npcs-hw/0001-e27-blk-npcs-hw.patch`
- 掛鉤：合入後重跑 tools/server/build_served_index.py；地圖要轉換 scene 才會出現在 served-index。
- 開關：無
- 衝突／勝出：399 與 blk-npcs-sb 重複：採本支線（多 6 個 EObj）。
- 合入後可玩：0
- 還需要：解除 x-* 的「地圖沒有 NPC 資料」阻擋；仍需場景派送、能力、地圖服務。

### 128. blk-npcs-sb　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/blk-npcs-sb/blk-npcs-sb.patch`；排除 144.json, 399.json, 621.json
- 掛鉤：合入後重跑 tools/server/build_served_index.py；地圖要轉換 scene 才會出現在 served-index。
- 開關：無
- 衝突／勝出：144 已在第 6 組先取用；399 讓給 blk-npcs-hw；621 讓給 blk-npcs-ew（以 instanceId 比對，ew 為 sb 與 shb 的超集）；612、635、737 採本支線（紅蓮自己的地圖；612 與 shb 互有對方沒有的列，635 與 ew 各有 5 個 NPC 不同，737 的 ew 版少 29 個 EObj）——612/635 不是乾淨超集，屬本清單建議，需在 scratch 以三條檢查器重跑確認。
- 合入後可玩：0
- 還需要：解除 x-* 的「地圖沒有 NPC 資料」阻擋；仍需場景派送、能力、地圖服務。

### 129. blk-npcs-shb　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/blk-npcs-shb/blk-npcs-shb-no-overlap.patch`；排除 612.json
- 不套：work/e27/lanes/blk-npcs-shb/blk-npcs-shb.patch（完整版，與 blk-npcs-ew 重疊）
- 掛鉤：合入後重跑 tools/server/build_served_index.py；地圖要轉換 scene 才會出現在 served-index。
- 開關：無
- 衝突／勝出：採 lane 自己指定的 no-overlap 版（621、813、815、817、819、820、844 讓給 blk-npcs-ew，ew 為超集）；612 另讓給 blk-npcs-sb（本清單建議，shb 版多 2 個 EObj 要人工併入或記為待查）。
- 合入後可玩：0
- 還需要：解除 x-* 的「地圖沒有 NPC 資料」阻擋；仍需場景派送、能力、地圖服務。

### 130. blk-npcs-ew　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/blk-npcs-ew/blk-npcs-ew.patch`；排除 635.json, 737.json
- 掛鉤：合入後重跑 tools/server/build_served_index.py；地圖要轉換 scene 才會出現在 served-index。
- 開關：無
- 衝突／勝出：635、737 讓給 blk-npcs-sb（本清單建議）；962、987 採本支線（曉月自己的地圖，dt 版把 7 個 EObj 改列為 levelOnlyEobjs）。work/lane-world-data/out 的 level-only 檔不採用。
- 合入後可玩：0
- 還需要：解除 x-* 的「地圖沒有 NPC 資料」阻擋；仍需場景派送、能力、地圖服務。

### 131. blk-npcs-dt　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/blk-npcs-dt/blk-npcs-dt.patch`；排除 962.json, 987.json
- 掛鉤：合入後重跑 tools/server/build_served_index.py；地圖要轉換 scene 才會出現在 served-index。
- 開關：無
- 衝突／勝出：962、987 讓給 blk-npcs-ew（本清單建議）。
- 合入後可玩：0
- 還需要：解除 x-* 的「地圖沒有 NPC 資料」阻擋；仍需場景派送、能力、地圖服務。

### 132. x-hw-1　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/x-hw-1/FINAL/x-hw-1.patch`
- 掛鉤：把可玩定義加進 playable.json、複製場景表，然後跑 check --merged。
- 開關：無
- READY 提到的開關：OF_QUEST_TEST_AID、OF_SCENES_NEW
- 衝突／勝出：副本／任務戰鬥定義以同資料片 c5-*-duties、c5-*-jobs 為準（互補，不重複）。
- 合入後可玩：1（67136 尋找勞班）；需 Lv51 與 67135 完成；level 上限 50
- 還需要：蒼天地圖 NPC 資料與服務、等級上限、場景派送、eobj-interact／event-enemies／quest-battle／instance-duty 等未服務能力。

### 133. x-hw-2　〔ready-data-only；合併 Codex 修正〕
- 套用：`work/e27/lanes/x-hw-2/FINAL/x-hw-2.patch`
- 掛鉤：把可玩定義加進 playable.json、複製場景表，然後跑 check --merged。
- 開關：無
- READY 提到的開關：OF_QUEST_ALLOW_HANDOVER、OF_SCENES_NEW
- 衝突／勝出：副本／任務戰鬥定義以同資料片 c5-*-duties、c5-*-jobs 為準（互補，不重複）。
- 合入後可玩：1（67531 令人懷念的香氣）；場景派送 INFERRED
- 還需要：蒼天地圖 NPC 資料與服務、等級上限、場景派送、eobj-interact／event-enemies／quest-battle／instance-duty 等未服務能力。

### 134. x-hw-3　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/x-hw-3/FINAL/x-hw-3.patch`
- 掛鉤：阻擋解除後逐一把定義加進 playable.json 並複製場景表；目前不登記。
- 開關：無
- 衝突／勝出：副本／任務戰鬥定義以同資料片 c5-*-duties、c5-*-jobs 為準（互補，不重複）。
- 合入後可玩：0
- 還需要：蒼天地圖 NPC 資料與服務、等級上限、場景派送、eobj-interact／event-enemies／quest-battle／instance-duty 等未服務能力。

### 135. x-hw-4　〔ready；比對過 Codex 版、未採用〕
- 套用：`work/e27/lanes/x-hw-4/FINAL/0001-e27-x-hw-4.patch`
- 掛鉤：把可玩定義加進 playable.json、複製場景表，然後跑 check --merged。
- 開關：無
- READY 提到的開關：OF_SCENES_NEW
- 衝突／勝出：副本／任務戰鬥定義以同資料片 c5-*-duties、c5-*-jobs 為準（互補，不重複）。
- 合入後可玩：2（67886 靈魂繼承者、67891 路易索瓦的得意門生）；Lv60；前置未服務，需授予
- 還需要：蒼天地圖 NPC 資料與服務、等級上限、場景派送、eobj-interact／event-enemies／quest-battle／instance-duty 等未服務能力。

### 136. c5-hw-jobs　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/c5-hw-jobs/FINAL/c5-hw-jobs.patch`
- 掛鉤：無；資料惰性。
- 開關：無
- 衝突／勝出：67645、67646、67659 由本支線持有（WAVE5 第 31 項說法錯誤）；不要再併 Codex proposals/new-job-definitions.json。
- 合入後可玩：0
- 還需要：職業模型（ClassJobIds 止於 NIN 30）、等級上限 >50、前置任務服務

### 137. c5-hw-duties　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/c5-hw-duties/FINAL/c5-hw-duties.patch`
- 掛鉤：無；資料惰性。
- 開關：無
- 衝突／勝出：DutyQuestResults 要改成 (cfc, quest) 為鍵；replay() 早一階段已修正。不要套 Codex *-base/duty-results。
- 合入後可玩：0
- 還需要：instance-duty 能力、每個副本的實機死亡記錄與任務階段變化

### 138. c5-hw-currents　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/c5-hw-currents/FINAL/c5-hw-currents.patch`
- 掛鉤：見 FINAL/HOOKS.md。
- 開關：無
- 衝突／勝出：本支線 H1 只改 ARR 區域里程碑，坐騎門檻保留 66060；與 ew/shb/dt 的 70058 提案不同，要擁有者決定。
- 合入後可玩：0
- 還需要：地圖服務、風脈泉 EObj 互動與封包、飛行門檻決定

### 139. c5-hw-optional　〔ready-data-only；合併 Codex 修正〕
- 套用：`work/e27/lanes/c5-hw-optional/FINAL/c5-hw-optional.patch`
- 掛鉤：無；資料惰性。
- 開關：無
- 衝突／勝出：採 Codex replacement 並改兩處；不要套 lane 根目錄 patch 或 Codex replacement.patch 原檔。
- 合入後可玩：0
- 還需要：地圖 NPC 資料、場景表、能力

### 140. x-sb-1　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/x-sb-1/FINAL/x-sb-1.patch`
- 掛鉤：阻擋解除後逐一把定義加進 playable.json 並複製場景表；目前不登記。
- 開關：無
- READY 提到的開關：OF_SCENES_NEW
- 衝突／勝出：副本／任務戰鬥定義以同資料片 c5-*-duties、c5-*-jobs 為準（互補，不重複）。
- 合入後可玩：0
- 還需要：紅蓮地圖 NPC 資料與服務、等級上限、場景派送、eobj-interact／event-enemies／quest-battle／instance-duty 等未服務能力。

### 141. x-sb-2　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/x-sb-2/FINAL/x-sb-2-e27-definitions.patch`
- 掛鉤：阻擋解除後逐一把定義加進 playable.json 並複製場景表；目前不登記。
- 開關：無
- 衝突／勝出：副本／任務戰鬥定義以同資料片 c5-*-duties、c5-*-jobs 為準（互補，不重複）。
- 合入後可玩：0
- 還需要：紅蓮地圖 NPC 資料與服務、等級上限、場景派送、eobj-interact／event-enemies／quest-battle／instance-duty 等未服務能力。

### 142. x-sb-3　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/x-sb-3/FINAL/x-sb-3.patch`
- 掛鉤：阻擋解除後逐一把定義加進 playable.json 並複製場景表；目前不登記。
- 開關：無
- 衝突／勝出：副本／任務戰鬥定義以同資料片 c5-*-duties、c5-*-jobs 為準（互補，不重複）。
- 合入後可玩：0
- 還需要：紅蓮地圖 NPC 資料與服務、等級上限、場景派送、eobj-interact／event-enemies／quest-battle／instance-duty 等未服務能力。

### 143. x-sb-4　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/x-sb-4/FINAL/0001-e27-x-sb-4.patch`
- 掛鉤：阻擋解除後逐一把定義加進 playable.json 並複製場景表；目前不登記。
- 開關：無
- 衝突／勝出：副本／任務戰鬥定義以同資料片 c5-*-duties、c5-*-jobs 為準（互補，不重複）。
- 合入後可玩：0
- 還需要：紅蓮地圖 NPC 資料與服務、等級上限、場景派送、eobj-interact／event-enemies／quest-battle／instance-duty 等未服務能力。

### 144. c5-sb-jobs　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/c5-sb-jobs/FINAL/c5-sb-jobs.patch`
- 掛鉤：無；資料惰性。
- 開關：無
- 合入後可玩：0
- 還需要：職業模型（ClassJobIds 止於 NIN 30）、等級上限 >50、前置任務服務

### 145. c5-sb-duties　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/c5-sb-duties/FINAL/c5-sb-duties.patch`
- 掛鉤：無；資料惰性。
- 開關：無
- 衝突／勝出：DutyQuestResults 要改成 (cfc, quest) 為鍵；replay() 早一階段已修正。不要套 Codex *-base/duty-results。
- 合入後可玩：0
- 還需要：instance-duty 能力、每個副本的實機死亡記錄與任務階段變化

### 146. c5-sb-currents　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/c5-sb-currents/FINAL/c5-sb-currents.patch`
- 掛鉤：見 FINAL/HOOKS.md。
- 開關：無
- 衝突／勝出：飛行坐騎門檻：本支線提案以 70058 滿足 MountFlyingCondition（sheet 66060 已退役）
- 合入後可玩：0
- 還需要：地圖服務、風脈泉 EObj 互動與封包、飛行門檻決定

### 147. c5-sb-optional　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/c5-sb-optional/FINAL/c5-sb-optional.patch`
- 掛鉤：無；資料惰性。
- 開關：無
- 衝突／勝出：quest-exp-61-70.json 與 blk-level-cap 重複且逐值相同：採 blk-level-cap。
- 合入後可玩：0
- 還需要：地圖 NPC 資料、場景表、能力

### 148. c5-sys-blue-mage　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/c5-sys-blue-mage/FINAL/c5-sys-blue-mage-FINAL.patch`
- 掛鉤：見 FINAL/HOOKS.md。
- 開關：OF_E27_BLUE_MAGE
- READY 提到的開關：OF_E27_BLUE_MAGE
- 衝突／勝出：124 個青魔法目錄，0 個敵人對技能配對，沒有 BLU 職業模型。
- 合入後可玩：0
- 還需要：藍魔職業模型與敵人技能配對

### 149. x-shb-1　〔ready-data-only；只採 Codex 文件修正〕
- 套用：`work/e27/lanes/x-shb-1/FINAL/0001-e27-x-shb-1.patch`
- 掛鉤：阻擋解除後逐一把定義加進 playable.json 並複製場景表；目前不登記。
- 開關：無
- 衝突／勝出：副本／任務戰鬥定義以同資料片 c5-*-duties、c5-*-jobs 為準（互補，不重複）。
- 合入後可玩：0
- 還需要：漆黑地圖 NPC 資料與服務、等級上限、場景派送、eobj-interact／event-enemies／quest-battle／instance-duty 等未服務能力。

### 150. x-shb-2　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/x-shb-2/FINAL/0001-e27-x-shb-2.patch`
- 掛鉤：阻擋解除後逐一把定義加進 playable.json 並複製場景表；目前不登記。
- 開關：無
- 衝突／勝出：副本／任務戰鬥定義以同資料片 c5-*-duties、c5-*-jobs 為準（互補，不重複）。
- 合入後可玩：0
- 還需要：漆黑地圖 NPC 資料與服務、等級上限、場景派送、eobj-interact／event-enemies／quest-battle／instance-duty 等未服務能力。

### 151. x-shb-3　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/x-shb-3/FINAL/0001-e27-x-shb-3.patch`
- 掛鉤：阻擋解除後逐一把定義加進 playable.json 並複製場景表；目前不登記。
- 開關：無
- 衝突／勝出：副本／任務戰鬥定義以同資料片 c5-*-duties、c5-*-jobs 為準（互補，不重複）。
- 合入後可玩：0
- 還需要：漆黑地圖 NPC 資料與服務、等級上限、場景派送、eobj-interact／event-enemies／quest-battle／instance-duty 等未服務能力。

### 152. x-shb-4　〔ready-data-only；只採 Codex 文件修正〕
- 套用：`work/e27/lanes/x-shb-4/FINAL/0001-e27-x-shb-4.patch`
- 掛鉤：把可玩定義加進 playable.json、複製場景表，然後跑 check --merged。
- 開關：無
- 衝突／勝出：副本／任務戰鬥定義以同資料片 c5-*-duties、c5-*-jobs 為準（互補，不重複）。
- 合入後可玩：3（69546 找回你的心、69549 代理首領希卡爾多、69550 子彈穿透激浪）；只靠測試授予（69545／69548 阻擋）
- 還需要：漆黑地圖 NPC 資料與服務、等級上限、場景派送、eobj-interact／event-enemies／quest-battle／instance-duty 等未服務能力。

### 153. c5-shb-jobs　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/c5-shb-jobs/FINAL/c5-shb-jobs-final.patch`
- 掛鉤：無；資料惰性。
- 開關：無
- 衝突／勝出：59 個職業與職能任務由 c5-shb-jobs 持有；optional 已刪 7 個重複草稿。
- 合入後可玩：0
- 還需要：職業模型（ClassJobIds 止於 NIN 30）、等級上限 >50、前置任務服務

### 154. c5-shb-duties　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/c5-shb-duties/FINAL/c5-shb-duties-final.patch`
- 掛鉤：見 FINAL/HOOKS.md。
- 開關：無
- 衝突／勝出：DutyQuestResults 要改成 (cfc, quest) 為鍵；replay() 早一階段已修正。不要套 Codex *-base/duty-results。
- 合入後可玩：0
- 還需要：instance-duty 能力、每個副本的實機死亡記錄與任務階段變化

### 155. c5-shb-currents　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/c5-shb-currents/FINAL/c5-shb-currents-final.patch`
- 掛鉤：無；資料惰性。
- 開關：無
- 衝突／勝出：飛行坐騎門檻：本支線提案以 70058 滿足 MountFlyingCondition（sheet 66060 已退役）
- 合入後可玩：0
- 還需要：地圖服務、風脈泉 EObj 互動與封包、飛行門檻決定

### 156. c5-shb-optional　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/c5-shb-optional/FINAL/c5-shb-optional-final.patch`
- 掛鉤：無；資料惰性。
- 開關：無
- 衝突／勝出：59 個職業與職能任務由 c5-shb-jobs 持有；optional 已刪 7 個重複草稿。
- 合入後可玩：0
- 還需要：地圖 NPC 資料、場景表、能力

### 157. x-ew-1　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/x-ew-1/FINAL/x-ew-1.patch`
- 掛鉤：阻擋解除後逐一把定義加進 playable.json 並複製場景表；目前不登記。
- 開關：無
- 衝突／勝出：副本／任務戰鬥定義以同資料片 c5-*-duties、c5-*-jobs 為準（互補，不重複）。
- 合入後可玩：0
- 還需要：曉月地圖 NPC 資料與服務、等級上限、場景派送、eobj-interact／event-enemies／quest-battle／instance-duty 等未服務能力。

### 158. x-ew-2　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/x-ew-2/FINAL/x-ew-2.patch`
- 掛鉤：阻擋解除後逐一把定義加進 playable.json 並複製場景表；目前不登記。
- 開關：無
- 衝突／勝出：副本／任務戰鬥定義以同資料片 c5-*-duties、c5-*-jobs 為準（互補，不重複）。
- 合入後可玩：0
- 還需要：曉月地圖 NPC 資料與服務、等級上限、場景派送、eobj-interact／event-enemies／quest-battle／instance-duty 等未服務能力。

### 159. x-ew-3　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/x-ew-3/FINAL/x-ew-3.patch`
- 掛鉤：阻擋解除後逐一把定義加進 playable.json 並複製場景表；目前不登記。
- 開關：無
- 衝突／勝出：副本／任務戰鬥定義以同資料片 c5-*-duties、c5-*-jobs 為準（互補，不重複）。
- 合入後可玩：0
- 還需要：曉月地圖 NPC 資料與服務、等級上限、場景派送、eobj-interact／event-enemies／quest-battle／instance-duty 等未服務能力。

### 160. x-ew-4　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/x-ew-4/FINAL/x-ew-4.patch`
- 掛鉤：阻擋解除後逐一把定義加進 playable.json 並複製場景表；目前不登記。
- 開關：無
- 衝突／勝出：副本／任務戰鬥定義以同資料片 c5-*-duties、c5-*-jobs 為準（互補，不重複）。
- 合入後可玩：0
- 還需要：曉月地圖 NPC 資料與服務、等級上限、場景派送、eobj-interact／event-enemies／quest-battle／instance-duty 等未服務能力。

### 161. c5-ew-jobs　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/c5-ew-jobs/FINAL/c5-ew-jobs.patch`
- 掛鉤：無；資料惰性。
- 開關：無
- 衝突／勝出：34 個職能任務只由 c5-ew-jobs 持有（optional 已移除）。
- 合入後可玩：0
- 還需要：職業模型（ClassJobIds 止於 NIN 30）、等級上限 >50、前置任務服務

### 162. c5-ew-duties　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/c5-ew-duties/FINAL/c5-ew-duties.patch`
- 掛鉤：無；資料惰性。
- 開關：無
- 衝突／勝出：DutyQuestResults 要改成 (cfc, quest) 為鍵；replay() 早一階段已修正。不要套 Codex *-base/duty-results。
- 合入後可玩：0
- 還需要：instance-duty 能力、每個副本的實機死亡記錄與任務階段變化

### 163. c5-ew-currents　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/c5-ew-currents/FINAL/c5-ew-currents.patch`
- 掛鉤：無；資料惰性。
- 開關：無
- 衝突／勝出：飛行坐騎門檻：本支線提案以 70058 滿足 MountFlyingCondition（sheet 66060 已退役）；舊 c5-ew-currents-0001.patch 已被取代
- 合入後可玩：0
- 還需要：地圖服務、風脈泉 EObj 互動與封包、飛行門檻決定

### 164. c5-ew-optional　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/c5-ew-optional/FINAL/c5-ew-optional.patch`
- 掛鉤：無；資料惰性。
- 開關：無
- 衝突／勝出：34 個職能任務只由 c5-ew-jobs 持有（optional 已移除）。
- 合入後可玩：0
- 還需要：地圖 NPC 資料、場景表、能力

### 165. x-dt-1　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/x-dt-1/FINAL/0001-e27-x-dt-1.patch`
- 掛鉤：阻擋解除後逐一把定義加進 playable.json 並複製場景表；目前不登記。
- 開關：無
- READY 提到的開關：OF_QUEST_TRADE_MULTI
- 衝突／勝出：副本／任務戰鬥定義以同資料片 c5-*-duties、c5-*-jobs 為準（互補，不重複）。
- 合入後可玩：0
- 還需要：黃金地圖 NPC 資料與服務、等級上限、場景派送、eobj-interact／event-enemies／quest-battle／instance-duty 等未服務能力。

### 166. x-dt-2　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/x-dt-2/FINAL/x-dt-2-e27-definitions.patch`
- 掛鉤：阻擋解除後逐一把定義加進 playable.json 並複製場景表；目前不登記。
- 開關：無
- 衝突／勝出：副本／任務戰鬥定義以同資料片 c5-*-duties、c5-*-jobs 為準（互補，不重複）。
- 合入後可玩：0
- 還需要：黃金地圖 NPC 資料與服務、等級上限、場景派送、eobj-interact／event-enemies／quest-battle／instance-duty 等未服務能力。

### 167. x-dt-3　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/x-dt-3/FINAL/x-dt-3.patch`
- 掛鉤：阻擋解除後逐一把定義加進 playable.json 並複製場景表；目前不登記。
- 開關：無
- 衝突／勝出：副本／任務戰鬥定義以同資料片 c5-*-duties、c5-*-jobs 為準（互補，不重複）。
- 合入後可玩：0
- 還需要：黃金地圖 NPC 資料與服務、等級上限、場景派送、eobj-interact／event-enemies／quest-battle／instance-duty 等未服務能力。

### 168. c5-dt-jobs　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/c5-dt-jobs/FINAL/c5-dt-jobs.patch`
- 掛鉤：無；資料惰性。
- 開關：無
- 衝突／勝出：47 個 id 由 c5-dt-jobs 持有，optional 只留目錄。
- 合入後可玩：0
- 還需要：職業模型（ClassJobIds 止於 NIN 30）、等級上限 >50、前置任務服務

### 169. c5-dt-duties　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/c5-dt-duties/FINAL/c5-dt-duties.patch`
- 掛鉤：無；資料惰性。
- 開關：無
- 衝突／勝出：DutyQuestResults 要改成 (cfc, quest) 為鍵；replay() 早一階段已修正。不要套 Codex *-base/duty-results。
- 合入後可玩：0
- 還需要：instance-duty 能力、每個副本的實機死亡記錄與任務階段變化

### 170. c5-dt-currents　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/c5-dt-currents/FINAL/c5-dt-currents.patch`
- 掛鉤：無；資料惰性。
- 開關：無
- 衝突／勝出：飛行坐騎門檻：本支線提案以 70058 滿足 MountFlyingCondition（sheet 66060 已退役）
- 合入後可玩：0
- 還需要：地圖服務、風脈泉 EObj 互動與封包、飛行門檻決定

### 171. c5-dt-optional　〔ready-data-only；無 Codex 版〕
- 套用：`work/e27/lanes/c5-dt-optional/FINAL/c5-dt-optional.patch`
- 掛鉤：無；資料惰性。
- 開關：無
- 衝突／勝出：47 個 id 由 c5-dt-jobs 持有，optional 只留目錄。
- 合入後可玩：0
- 還需要：地圖 NPC 資料、場景表、能力

## 被取代、保留與不整合的項目

### 被取代的支線（不套）

- c5-sys-mail → adapt-mail：只有 STATUS.md；其 ClientStore.cs Mailbox 引用給 adapt-mail 用。
- c5-sys-market → adapt-market：只有 STATUS/REVIEW，沒有 patch。
- sys-crafting → adapt-crafting-gathering：FINAL 刻意沒有 patch；lane 根目錄 crafting.patch 不要套（一次完成製作，和原版逐步製作相反）。
- sys-mounts → wire-mounts-minions：不套 sys-mounts-final.patch。
- sys-repair → wire-repair-materia：不套 sys-repair-final.patch。
- sys-shops → wire-shops：兩條互斥；0002 只是掛鉤參考。
- sys-teleport → wire-teleport：兩條互斥；ref-default-off-teleport.patch 是參考。

### 保留（資料可合入，但不登記或不套）

- rotation-THM HELD-0002（改變 BLM 傷害，未做隊伍量測）。
- 65614 交織的陰謀（msq-c 帶資料但不登記；msq2x-24-25 與 c5-arr-post 檢查器會擋）。arr-quest-status-v2.json 仍把它列為可登記，以 FINAL 為準。
- side-north 的 66846、66957（獎勵消費者未服務；66957 等 open-glamour 授予掛鉤）。
- blk-territories-arr-siblings.patch（40 個 phase／副本地圖 NPC 檔，可選，沒有任務依賴）。
- rotation-PGL 01（02 的子集，只在拒絕引擎掛鉤時改用）；四條 rotation 各自的 JobData.cs 掛鉤 patch（改用合併版）；blk-npcs-shb 完整版。
- 各 lane 根目錄的舊 patch 一律不套，只套 FINAL（c5-ew-currents-0001、c5-hw-*、gap-cap-4、c5-hw-optional 等 READY 都明講）。
- 66060（退役版，後繼 70058）、66572（退役版）：只留紀錄，永不提供。

### 其他資料夾

- xrev-曉月/漆黑/紅蓮/蒼天/黃金 -a/-b（10 個）：只有 REVIEW-FOR-CODEX.md，是對 Codex 資料片交付的審查，沒有 patch。
- live-checklist：下一場實機清單。

## Codex 版本的採用情形

- 採 Codex 版（整份或檔案集）：side-north、open-hunting-log、wire-gathering、sys-housing
- 我方為底，合併 Codex 修正：gap-data-3、gap-data-6、gap-cap-4、doh-ALC、doh-BTN、doh-FSH、doh-WVR、duty2x-a、c5-sys-weather-time、leve、open-aetheryte、wire-teleport、open-chocobo、c5-sys-chocobo-companion、x-hw-2、c5-hw-optional
- 只採 Codex 文件或 HOOKS 說明修正：c5-sys-loot-coffers、c5-sys-treasure-hunt、x-shb-1、x-shb-4
- 比對過 Codex 版但沒用：gap-order-4、gap-order-6、gap-unlock-2、fate-1、open-glamour、x-hw-4
- takeover2 裡沒有同名支線的資料夾（70127-return、cities、gap-definitions、missing-34、quest-66241、xrev-markers、wave2/3/45）只當線索；quest-66241 讓給 side-thanalan，xrev-markers 的 EW 10 已被 c5-ew-duties 取代。
- 其餘支線沒有 Codex takeover2 版本，或 Codex 資料只當線索。Codex 的通過數都是宣稱，各支線已用本機表重核。
- 明確不要套的 Codex 檔：*-base/duty-results（bosses 為空）、test-fixes/runs-timing.patch、proposals/new-job-definitions.json 的 67645/67646/67659、c5-hw-optional replacement.patch 原檔、takeover2/sys-shops（只改 run-suites.sh）、Codex mounts.patch。

## 跨支線衝突總表（勝出者）

- 69419：gap-cap-4 FINAL 帶定義；gap-order-2 只有量測列。
- 66992：gap-data-4 定義；gap-order-3 只作排序證據。
- 65963：msq2x-255（msq2x-24-25 已移到 supersededBy）。
- 65665、65888、65697：gap-data-3／gap-data-2（gap-order-4 READY 同意）。
- 66098、66102、66103：class-PGL；65799-65801：job-PLD；65995-65997：job-SMN（或 class-ACN），只登記一份。
- 67645、67646、67659：c5-hw-jobs（WAVE5 第 31 項錯）；職能任務：c5-ew-jobs（34）、c5-shb-jobs（59）、c5-dt-jobs（47）。
- QB26：qb-1；QB52：qb-3；敵人名稱：blk-qb-enemies 疊加在 qb-1..4 上。
- 14 個 2.0 副本的 bosses[]：blk-duty-bosses；duty-1/2/3 提供任務與 clear seq。duty-2 FINAL 已不帶 job-BLM 檔，job-BLM READY 的 --exclude 指示過時。
- quest-exp 61-70：blk-level-cap 的 quest-exp-1-100.json（與 c5-sb-optional 那份逐值相同）。
- 66236：兩檔都併，場景採 gap-order-1；67096：open-chocobo 登記；66925：gap-unlock-2；66241：side-thanalan。
- NPC 檔：144→blk-npcs-sb（超集，第 6 組先以 include 取用）；399→blk-npcs-hw；621、813、815、817、819、820、844→blk-npcs-ew（超集；shb 用 no-overlap 版）；612、635、737→blk-npcs-sb；962、987→blk-npcs-ew。前兩類有 lane 說明或超集依據；612、635 兩邊互有對方沒有的列，737、962、987 依「地圖所屬資料片」規則，都是本清單的建議，要在 scratch 以各 lane 檢查器重跑確認。
- sys-* 與 wire-* 同主題：一律採 wire-*（shops、teleport、mounts、repair），sys-gathering 例外（wire-gathering 編譯依賴它）。

## 擁有者還要決定的事（只列會改變套用內容的）

- 飛行坐騎門檻：c5-ew／shb／dt-currents 提案以 70058 滿足 MountFlyingCondition（sheet 值 66060 已退役），c5-hw-currents H1 卻保留 66060、只改 ARR 區域里程碑。要選一個規則套到所有資料片。
- 副本解鎖任務是否先登記：gap-unlock-1 的 5 條（66300、66550、66233、66744、66752）與 gap-unlock-2 的 2 條（66406、66515）用已服務能力就能完成，但完成後不會解鎖副本（沒有消費者）。
- 65964 希望的燈火是否改用 msq2x-255 的場景提案（補上 2.55 片尾過場與工作人員名單）。

已採預設、需要時再改（不是待答問題）：c5-sys-collections、c5-sys-loot-coffers、c5-sys-chocobo-companion D1–D3（副本內不召喚、有招募隊友時不召喚）、c5-sys-glamour 投影方式、c5-sys-grand-company 晉升與轉籍、c5-sys-leves 配額、c5-sys-fates 的 AI 隊友貢獻與等級同步。

不是擁有者決定：風脈泉任務 id 不一致（data/story 標 67326/67333/67364/67410，AetherCurrent 表連 67328/67334/67365/67437）要實機確認；採集規則擁有者與 PGL 01／02 是整合者的工程選擇。

## 合入後仍然最卡的地方

- 2.0 等待能力的 281 條任務中：eobj-interact 167、event-enemies 111、quest-battle 77、instance-duty 52（arr-quest-status-v2.json 統計，可重疊）。這四項不開，2.0 主線自然走不下去；本清單合入的主線候選全都要靠 questgrant。
- 場景派送與 order-dp：多數改綁標 INFERRED，要逐條實機量測。
- 任務戰鬥：98 場的敵人資料到位，但起點 PopRange、名牌檢查、波次未做，instance 模式預設關。
- 副本：14 個 2.0 副本 boss 已綁，但死亡→通關觸發、寶箱、退出、返回獎勵都沒有實機記錄。
- DoH/DoL：職業模型（A1/A2）、真實背包交付、製作與採集封包。
- 資料片：等級上限 50、45 個中間等級能力值沒有來源、地圖服務（served-index）與場景轉換。
