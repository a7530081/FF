# 67205 蒼天伊修加爾德

**MEASURED-static** 兩個「導航系統」的角色與位置不同。第 1 階段的原生條件能區分六個敵人擺位。第 2 階段的角色和位置可核對，但兩個條件回呼都沒有該階段，不能由候選場景判定可開副本。最後交件和下一個任務共用阿爾菲諾。這是預設關閉的離線觀察提案，未接入服務及實機。

**合成重播通過。** 主代理在獨立副本查驗 720 種順序、5,040 組部分及全部紀錄、4,320 組重複擺位、72 組錯誤來源或歸屬、55 組回呼輸入與 22 組接取／交件條件。第一次檢查揭露 EOBJECT0 兩個回呼的結果不同，修正後已分開測試。

|階段|本機依據|判定界線|
|---|---|---|
|接取|Quest 前置 67204、等級 60、ClassJobCategory 142。區域 402 導航系統 1012848 的 Level 為 5867844。場景 0 的 QuestOffer 在指令 3，場景 1 的 QuestAccepted 在 48。|角色及位置須吻合。等級職業、先決、場景實際分派及接取成功由宿主確認。|
|1|Quest 監聽槽 1–6 的 ConditionType 均為 3。ConditionValue 對上六個 ENEMY 常數和 Level 的 Type 9、Object 與區域 402。IsAcceptEvent／IsAnnounce 在 21、34、47、60、73、86 比較擺位並要求 UI8AL 小於 6。|目標標點 5872357 是 Type 51 的範圍。5039 和 4397 各有兩個擺位。只計四個種類會漏掉兩個。同階段 ACTOR1 先判斷旗標 1 未設，EOBJECT0 的 IsAcceptEvent 為真但 IsAnnounce 為假，兩者都不能充當擊殺。|
|2|監聽槽 8 和待辦 1 指向另一個導航系統 1012850、Level 5867850、區域 402。兩個回呼由 1 比較到 3、4、5、6、255，階段 2 走到末尾回假。槽 8 的 ConditionBool 為假。|**OPEN** 是否略過條件回呼、直接派發場景 10，及何時切至 3。場景 10 的 172–174 有內容 38 的開放提示，這不能證明派送。|
|3–6|沿用[五版清單](../../expansion-handoff/duty-return/matrix.md)中的 CFC 38、返 507、CFC 90、返 433。場景 13 的指令 16–18 提示開放 InstanceContent 20035。|R10 第 1670 行把 CFC 90 的 Enabled 設為假，仍有對應的原生條件。兩場及返區各自驗證，不允許跳過。|
|255|區域 433 阿爾菲諾 1012857、Level 5912493、槽 18。兩個回呼分別於 207、172 比較 SEQ_FINISH。場景 19 在 70 呼叫 QuestReward，失敗跳過 76 的 QuestCompleted。Quest.GilReward 為 10,000。|67692 蒼天之未來以 67205 為前置，發放 NPC 與位置完全相同。勿因同人就連續派送兩個任務。|

## 重現與接手

- 基準 9524bd0。執行 `py -3 -B -X utf8 work/codex/hw-base/67205-route/verify.py`。只讀本機 Quest、Level、QuestSystemDefine、原始任務腳本、前版副本證據及 R10 的 modules/quest_execution/data/quest_progress_execution.jsonl.gz。角色名稱亦比對 ENpcResident。原始雜湊、位置與流程見 [verified.json](verified.json)。
- [route.patch](route.patch) 新增 tools/quest-observation-67205 下的 rule.py 與 bindings.json。event 只回答原生回呼的部分條件。endpoint 需要宿主確認場景成功。verified_placements 要求同一角色、接取識別、已確認歸屬與擊倒及相異擺位。三項都不寫進度。
- **INFERRED** 六個不同擺位各計一次是保守的核對方式。場景 2–8 有角色歸屬與觸發者檢查，未能證明實際生成、重生、死亡與計數的對應。IsTodoChecked 的 12–15 顯示 UI8AL 至少為 6 的比較，更早有 SEQ_0 分支，沒有代填其值。
- **OPEN** 先記錄六個擺位及各次 UI8AL 變化，再核對第 2 階段互動是否收到場景 10、實際首次入場、兩次勝利與返區，最後觀察場景 19 結果、一次發獎及 67692 可接取時機。
