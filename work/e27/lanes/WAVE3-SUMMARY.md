# E27 第三波修補支線摘要與 2.0 任務狀態重算（給協調者與擁有者）

日期 2026-12-12。範圍：第三波 18 條（gap-data-1..6、gap-order-1..6、gap-cap-1..4、gap-unlock-1..2），並把三波的結果套到 work/codex/arr-base/quest-status.json 的全部 521 條 2.0 任務上。三波＝HEAD 已追蹤的 107 個支線資料夾；工作樹裡尚未提交的新支線（side-*、leve、fate-* 等）不算。
逐任務結果在 work/e27/lanes/arr-quest-status-v2.json。注意 .gitignore 第 68 行（`/work/**/*.json`）會忽略這個檔，要提交得強制加入。
依據：playable.json、definitions-e25d.json、intro-tour.json、station-trial.json 與 trial/*.json，docs/original-client-play.md 的 E26-live1、E26-live2 與 E27 各節，work/e27/*-paths.txt，以及各支線的 *.patch、register.json、STATUS.md、REVIEW.md。
只做了工程盤點。沒有啟動遊戲、伺服器或套件，也沒有跑任何支線的檢查器。客戶端行為的結論只有「已實機」那 3 條。

## 0. 先講決定（保守預設都已採用）

1. **第三波判定**：integrate 12 條，integrate-after-fix 6 條，合計 18 條。其中 8 條的資料夾裡沒有 REVIEW.md（gap-cap-3、gap-cap-4、gap-data-1、gap-data-5、gap-order-2、gap-order-4、gap-order-5、gap-order-6），判定取自任務摘要，合入前要補一份審查。
2. **合入第三波不會多出任何可接的任務。** 18 條都是 inert：只新增 data/original-client/quests/e27-gap-*/ 底下的檔案，沒有程式讀，register 也是空的或關閉的。
   - 能多出可接任務的是 15 條 definition-ready：第一、二波 msq 支線的 9 條主線、gap-data-2 的 65645 入門導覽列（共 10 條主線），以及 gap-unlock-1 的 5 條副本解鎖任務。
   - 這 15 條都要照各支線 register 的 merge 步驟，手動併進 playable.json。
3. **副本解鎖任務先只合入資料、不登記。** gap-unlock-1 的 5 條（66233、66300、66550、66744、66752）是支線明列可登記的；gap-unlock-2 的 4 條（66406、66515、66925、66947）只是 candidates，register 為空，所以記為 waiting-capability:duty-unlock-effect。兩組卡的都是同一件事：解鎖效果沒有消費者，DutyHost 不認這些任務，Duty Finder 的解鎖位元存在哪裡也不明。這項要擁有者決定（第 5 節第 1 點）。
4. **退役版本 5 條永不提供，記為 out-of-scope**：66060、66211、66572、66672、66718。它們的 issuer 1034221 沒有名字也沒有擺放，ToDo 文字要玩家放棄任務。後繼任務分別是 70058、65781、70057、69409；66718 沒有後繼（OPEN）。
5. **同一任務出現在兩條以上第三波支線的有 22 條**（見 JSON 的 definitionLane、sceneMapLane、alsoIn）。預設規則：
   - 以補資料的支線（gap-data-*）為主定義；
   - gap-cap-4 用自訂分組，其中 9 條（65620、65879、65899、65915、65954、66055、66274、66346、66895）在 gap-cap-1..3 也有定義檔，重疊處以 gap-cap-1..3 為準；
   - 場景表要取代共用的 scenes/<id>.json 時，一次只用一條支線的版本，另一條只當對照。
6. **主線還沒有任何 e27-* 資料夾。** 主線已落地的是 round2-fixes、WP-A 多人交付、WP-B 事件物件安裝組 S1／S2、quest-battle instance 模式和 small-aids，全部預設關，實機結果都是 OPEN。所以已服務的能力仍只有 cutscene、guild-join、hand-over、scene-zone-move。這些開關只寫進各任務的 remaining，不改變任務狀態。
7. **每條合入前都要重跑 `git apply --check`。** 各支線記錄的 HEAD 都不同，工作樹也有其他人未提交的修改。
8. **175 條「可玩未測」裡，自然流程走得到的只有 43 條。** 其餘 132 條的前置鏈上有非可玩任務，要靠 questgrant 或先解開前置。三城主線的自然終點：
   - 烏爾達哈停在第 4 站 66207（等 hand-over-multi）；
   - 格里達尼亞停在第 5 站 65981（等 eobj-interact、quest-battle）；
   - 利姆薩停在第 1 站 65643（待量測，只有試驗檔）。
9. **最先該補的缺資料是三條主線定義缺失**：66280 蠻神拉姆、66282 從森林歸來（三城共通主線第 61–63 站）、66053 陰雲籠罩（第 106–107 站）。msq-b、msq-c、gap-order-5 只提到它們，三波都沒有定義檔。

## 1. 各狀態數量（521 條）

判定順序（JSON 檔頭也有寫）：out-of-scope > playable-live-verified > playable-untested > definition-ready-pending-integration > missing-data > waiting-capability > needs-live-measurement。
同一任務同時有多個缺口時，只取第一個符合的狀態；其餘缺口全部列在 remaining。前置可達性另列在 naturallyReachable 與 upstreamNotPlayable。

| 狀態 | 數量 | 主線 | 職業 class | 職業 job | 其他 |
|---|---|---|---|---|---|
| playable-live-verified | 3 | 3 | 0 | 0 | 0 |
| playable-untested | 175 | 135 | 36 | 4 | 0 |
| definition-ready-pending-integration | 15 | 10 | 0 | 0 | 5 |
| missing-data | 34 | 7 | 18 | 9 | 0 |
| waiting-capability | 281 | 136 | 46 | 69 | 30 |
| needs-live-measurement | 8 | 7 | 0 | 1 | 0 |
| out-of-scope | 5 | 0 | 0 | 0 | 5 |
| 合計 | 521 | 298 | 100 | 83 | 40 |

- **已實機（3）**：66130、66104、66105。都有 MEASURED-live 的完整記錄，從接取到回報。66104、66105 走的是入門導覽（OF_QUEST_INTRO=1），同組的 65621、65644、65659、65660、66106 不算已實機。66069 只接取過，不算。
- **可玩未測（175）**：已在 playable.json，能力也都已服務；其中 5 條入門導覽任務靠 intro-tour.json 服務 attune。自然走得到的 43 條是主線 8 條（66106、66131、65575、65564、65621、65659、65660、65737）與職業 35 條。
- **等能力（281）**：各能力代號出現在幾條任務裡，括號內是「只差這一項」的條數。
  - eobj-interact 167（38）
  - event-enemies 111（40）
  - quest-battle 77（21）
  - instance-duty 52（25）
  - emote 10（3）
  - grand-company 9（3）
  - equip-check 4（4）：65985、66081、66088、66110 是穿著檢查，msq-a 找到
  - duty-unlock-effect 4（4）：gap-unlock-2 的候選
  - hand-over-multi 2（1）
  - 另有 event-npc 2、combo-credit 2、wait-at-location 1、use-action 1
  - 最常見的組合是 eobj-interact＋event-enemies，55 條。
- **缺資料（34）**：
  - 沒有定義檔的 8 條：65610、65662、65886、65992、66053、66280、66282、70058。其中 65610（gap-data-4）、70058（gap-data-2）、65886（class-THM）、65992（gap-order-6）都分析過但留在 OPEN；66053、66280、66282、65662 只被提到。
  - 其餘 26 條的定義檔在第一、二波的職業支線（job-WAR、job-BLM、job-MNK 各 4 條，class-LNC、job-PLD、job-SMN 各 2 條，其他各 1 條），或在 gap-data-3（66894、70127，OPEN）、gap-data-6（65684 的 BNpcName）、gap-order-3（65887）。
  - 注意：第二波 job-* 的定義檔照 definitions-e25d 原樣複製。STATUS 裡的 INFERRED 名稱配對（例如 job-DRG）沒有寫進 gates，這裡照檔面算成缺資料，算法偏保守。
- **待量測（8）**：65643、69391、69394、69399、66412、66979、66996、65748。沒有封閉能力，只剩 order-dp、INFERRED 或 Codex「場景排序」的閘。

## 2. 第三波判定表

「僅摘要」表示資料夾裡沒有 REVIEW.md，判定取自任務摘要（交回前已重查一次資料夾）。

| 支線 | 判定 | 來源 | 定義／資料 | 結果重點 | 合入前要修 |
|---|---|---|---|---|---|
| gap-data-1 | integrate | 僅摘要 | 9 定義 | 8 條補到資料（INFERRED）；66572 是退役版本 | 無 |
| gap-data-2 | integrate | REVIEW | 6 定義 | 6 條 RESOLVED，含 65645 入門導覽列；65887 部分；70058 OPEN | 選修：檢查器寫死路徑。整合者要更正 quest-battles/index.json 的 QB14、29、57 |
| gap-data-3 | integrate-after-fix | REVIEW | 8 定義 | 6 條補到資料；66894、70127 OPEN | BNpc 901（66039）與 3179（65589）的 name 是 null，要照 TC 原文補上。65888 和 quest-battles/index.json 的 QB42 段號（4 對 5）要先對齊 |
| gap-data-4 | integrate | REVIEW | 6 定義 | 6 條 INFERRED；65610 OPEN | 用 85 條分組，和其他 gap-data 的 75 條不同 |
| gap-data-5 | integrate | 僅摘要 | 10 定義、6 場景表 | 9 條補到資料；66672 是退役版本 | 無 |
| gap-data-6 | integrate-after-fix | REVIEW | 11 定義 | 8 條 CANDIDATE；65684 的 BNpcName 仍 OPEN；66060、66211、66718 是退役版本 | 兩處絕對路徑；和 gap-cap-4、gap-data-4、gap-unlock-1 的重疊；合入後跑 check_enemy_names.py |
| gap-order-1 | integrate | REVIEW | 2 定義 | 65965、66236 的 order-dp 全部釘住；12 條仍 OPEN | 無 |
| gap-order-2 | integrate | 僅摘要 | 2 場景表 | 65637 釘住；66337 部分；66392 首場 OPEN；15 條要量測 | 摘要提到一個小問題，內容被截斷 |
| gap-order-3 | integrate | REVIEW | 6 定義 | 66050 清掉（弱）；4 條部分釘住 | 無 |
| gap-order-4 | integrate-after-fix | 僅摘要 | 10 定義、10 場景表 | 10 條 order 閘清掉（8 條釘住，65603、66216 只有等價證據）；9 條 OPEN | 修正內容在摘要中被截斷，要向協調者確認 |
| gap-order-5 | integrate | 僅摘要 | 3 定義、3 場景表 | 0 條解決；3 條部分（115 列中釘住 38 列）；11 條 OPEN | 新的 confidence 標籤 e27-static-pin 要由整合者對應 |
| gap-order-6 | integrate-after-fix | 僅摘要 | 8 定義 | 8 條 order 閘清掉；9 條 OPEN | 修正內容被截斷，要確認 |
| gap-cap-1 | integrate | REVIEW | 12 定義 | 12 條封閉登記；65644、66104 已在 playable | 無 |
| gap-cap-2 | integrate | REVIEW | 14 定義、2 份 findings（66079、66105） | 5 條 RESOLVED，關在能力上（65620、65781、65956、66079、66897）；11 條 OPEN | 無 |
| gap-cap-3 | integrate | 僅摘要 | 13 定義 | 13 條封閉登記 | 無 |
| gap-cap-4 | integrate-after-fix | 僅摘要 | 24 定義 | 自訂分組（164 條）；9 條和 gap-cap-1..3 重複定義 | 修正內容被截斷，要確認 |
| gap-unlock-1 | integrate | REVIEW | 20 定義 | 5 條候選列入 register，解鎖效果待實作 | 無 |
| gap-unlock-2 | integrate-after-fix | REVIEW | 4 定義 | 4 條候選（register 空）；8 條 held；3 條退役 | STATUS 的 HEAD 行要更新；註明建置腳本依賴 TC 安裝路徑 |

分組不一致：gap-data-4 用 85 條，其他 gap-data 用 75 條；gap-cap-4 用自己的 164 條，gap-cap-1..3 用 84 條（index % 4）。所以有任務被兩條支線處理，也有沒有定義檔的缺資料任務（第 1 節的 8 條）。

## 3. 第三波整合順序

0. 每條在目前的 HEAD 重跑 `git apply --check`。8 條「僅摘要」的支線先補審查。
1. 補資料的支線先合，因為其他支線的定義是從 definitions-e25d 複製的，資料要以這幾條為準：gap-data-2 → gap-data-4 → gap-data-1 → gap-data-5 → gap-data-3（after-fix）→ gap-data-6（after-fix）。
2. 只碰場景順序的支線：gap-order-1 → gap-order-3 → gap-order-2 → gap-order-5 → gap-order-4（after-fix）→ gap-order-6（after-fix）。
   - 65665、65697、65888 同時有 gap-data 和 gap-order-4 的資料，66992 同時有 gap-data-4 和 gap-order-3 的，合併時要逐列對照。
3. 等能力的支線：gap-cap-1 → gap-cap-2 → gap-cap-3 → gap-cap-4（after-fix，重疊處以前三條為準）。
4. 解鎖任務的支線：gap-unlock-1 → gap-unlock-2（after-fix）。只合入資料，不登記（決定 0-3）。
5. 第 1–4 步都不改變遊戲行為。真正的登記另成一步：
   - 第一、二波 msq 支線的 9 條主線（65949、66284、66426、66058、65614、69415、66993、65588、65963），加上 65645 的 intro-tour 列；
   - 66284 要等第 5 節第 2 點有結論；
   - 之後重建 scene-flags 表，再跑 check_enemy_names.py 與 playable 相關檢查。

## 4. 最短實機量測清單（依城市、主線站號）

站號取自 quest-status.json 的 stations。支線 register 用的是另一套編號，例如 66058 在這裡是第 156／157 站，在 msq-c 是 136。
每一項只量一次。表中的「解開」是指那項能力或那條任務量完後，可以往下走的範圍。

**0. 共通基礎（先做，next-session.md 第 2、3 項）**：換區救援、對話隱藏 HUD 模式 3。所有任務都用得到。

**烏爾達哈**

| 站 | 任務 | 量什麼 | 開關 | 解開 |
|---|---|---|---|---|
| 3→4 | 66131 前往烏爾達哈調車庫 | Lv3→4 與 -Roam（next-session 第 1 項） | 基本啟動行 | 自然流程的最後一條可玩主線 |
| 4 | 66207 美味的慰勞品 | 三名衛兵的多人交付視窗 | OF_QUEST_TRADE_MULTI＋OF_QUEST_ALLOW_HANDOVER＋OF_SCENES_NEW | hand-over-multi；烏爾達哈主線的牆 |
| 5 | 66086 大霸王樹下 | QB37 提示、進場、結果、返回 | OF_QUEST_BATTLE=instance（names=candidate）＋OF_DUTY=1 | quest-battle（21 條只差這一項） |
| 9 | 65856 成功的兩面 | 四名孩子的交付 | OF_QUEST_TRADE_MULTI（trial/65856） | hand-over-multi |
| 15 | 69389 其名為屈伊伯龍男爵 | K1 事件敵人 | OF_QUEST_TRIAL＋OF_QUEST_EVENT_ENEMIES | event-enemies（40 條只差這一項） |

**格里達尼亞**

| 站 | 任務 | 量什麼 | 開關 | 解開 |
|---|---|---|---|---|
| 1 | 65575 歡迎來到森林之都 | 開場過場（next-session 第 6 項） | 基本啟動行 | 格里達尼亞開場 |
| 2 | 65621、65659、65660 冒險者入門 | 入門導覽的 attune | OF_QUEST_INTRO=1 | 格里達尼亞的起點任務 |
| 8 | 69391 森林面對的威脅 | order-dp 場景；EObj 2000010 缺，ToDo 0 不強制 | 尚無試驗檔（S3 deferred） | 自身 |
| 12 | 65913 蒼月茸的威脅 | 事件物件點擊載體 C1–C7 | S1：OF_QUEST_TRIAL=65913,66003＋OF_QUEST_EOBJ=1 | eobj-interact（167 條有此缺口，38 條只差這一項） |

**利姆薩**

| 站 | 任務 | 量什麼 | 開關 | 解開 |
|---|---|---|---|---|
| 1 | 65643 歡迎來到海洋之都 | order-dp 場景與升降梯 | OF_QUEST_TRIAL=65643 | 利姆薩唯一入口（目前 0 條主線走得到） |
| 2 | 65644 冒險者入門；65645 冒險者入門 | 入門導覽 attune（65645 要先加 intro-tour 列） | OF_QUEST_INTRO=1 | 利姆薩的起點任務 |
| 8 | 66003 芳香的陸上勇者 | 和 65913 同一場（S1） | S1 | eobj-interact |
| 12 | 65938 土地的希望 | S2 加 K1 事件敵人 | S2：S1＋65938＋OF_QUEST_EVENT_ENEMIES=1 | event-enemies（K1） |
| 17 | 65949 警惕海盜的目光 | seq 2、3 的 order-dp（要先登記、questgrant 65951） | 登記後 | 自身 |
| — | 65748 月與影（NIN） | 30 場景鏈的 INFERRED 對應 | 待登記 | 自身 |

**不分城**：69393（emote，OF_QUEST_EMOTE），解開 3 條只差 emote 的任務。

**三城共通主線（整合或登記後才量；沒有封閉能力；站號為格里達尼亞與利姆薩／烏爾達哈）**：
- 69394（49/50）、66284（64/65）、69399（78/79）、66412（108/109）、66426（116/117）、66058（156/157）
- 69415（172/173）、66979（187/188）、66993（196/197）、66996（199/200）、65588（200/201）、65614（209/210）、65963（240/241）
- 這些站號都在三城的自然終點之後，量的時候要用 questgrant 跳過前置。

**可玩未測的通關走查**：175 條（主線部分烏爾達哈 111、格里達尼亞 111、利姆薩 108 條）。自然流程只走得到 43 條，到上面列的牆就停；牆後的任務要等牆解開，或用 questgrant 逐條驗。JSON 的 upstreamNotPlayable 寫了每條卡在哪一條前置。

## 5. 等擁有者決定（括號內是已採用的保守預設）

1. **副本解鎖任務要不要先登記**（只合入資料、不登記）。gap-unlock-1 的 5 條是支線明列可登記的，能用現有能力走完，只是完成後不會解鎖副本；gap-unlock-2 的 4 條連支線都還沒列入 register。
2. **66284 橋上的證言**（等共用規則修好再登記）：現行規則在數量 0 時，第一位商人就會結束這一步。審查要求先修規則，或接受它提早結束。
3. **INFERRED 的場景釘選要不要在實機前就升級成 order-exact**（不升級）：涉及 speaker-pair、e27-static-pin 等標籤。只有支線明列可登記的任務才登記，其餘維持原 confidence，等實機確認。
4. **退役版本**（永不提供，用後繼任務）：66060、66211、66572、66672、66718。66718 沒有後繼，它的副本（CFC 9）要不要由別的任務帶入，仍 OPEN。
5. **grand-company 與 equip-check 兩類閘**（維持封閉）：前者 9 條，要國防聯軍的狀態與階級；後者 4 條主線，要穿著檢查。兩者都要規則端新功能，在擁有者決定改編方式之前不放寬。

## 6. 限制

- 狀態是從檔案機械推算的。各支線 STATUS 裡的解決清單（資料已補、order 閘已清、退役、可登記）是我手動整理成表，再套到每條任務；結果寫在 JSON 的 remaining。各支線的檢查器沒有重跑。
- 「已補資料」與「order 閘已清」幾乎都是 INFERRED 或 CANDIDATE，整合後每一條都還要實機確認。
- naturallyReachable 只看 quest-status.json 的 prerequisites 與 join，不在 521 內的前置一律視為不可達；等級、職業與國防聯軍條件沒有算進去。
- 第二波的 doh-*、open-*、qb-*、sys-*、xrev-* 不改變任何 2.0 任務的狀態，只出現在 mentionedOnlyIn。
