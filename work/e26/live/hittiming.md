# E26-hittiming 實機步驟（由擁有者操作）

狀態：本檔所有內容只經過工程檢查（Python 測試，假時鐘、假連線），**沒有任何一項在遊戲裡跑過**。代理人沒有啟動遊戲、前端或規則端，也沒有送出任何輸入。
標記：MEASURED-static＝讀本機資料得到；INFERRED＝推論或參考等級；OPEN＝未知，要靠這次實機回答；implementation_choice＝本專案自行決定的做法。
規格與評審：work/e26/specs/combat-timing.md（評審的更正優先）。工程說明：docs/original-client-play.md 的「E26-hittiming」。

## 0. 這一輪的開關（全部只有前端讀，啟動時讀一次；預設全關）

| 開關 | 作用 | 標記 |
| --- | --- | --- |
| `OF_HIT_TMB=1` | 命中後 HP 落下的時間，由固定 0.6 秒改成「該技能 TMB 的 C011 幀數 ÷ 30」。資料：data/original-client/action-hit-frames.json（127 個技能）。沒有資料的技能維持 0.6 秒 | 幀數 MEASURED-static；「C011＝用戶端顯示傷害數字的時刻、從收到 Effect 起算」INFERRED |
| `OF_HIT_TMB_CAP_S`（預設 2.0）、`OF_HIT_TMB_MIN_S`（預設 0.10） | 上面那個延遲的上下限 | implementation_choice |
| `OF_HIT_RESULT=1` | HP 落下時，在原本的 UpdateHpMpTp **之前**多送一個 EffectResultBasic（opcode 280），帶該次 Effect 的序號。前端從來沒送過這個封包 | 整個封包 INFERRED（版面來自 work/e26/ref/combat-timing.md 的本機 exe 靜態筆記，沒有實機樣本）；用戶端收不收、畫面上有沒有東西在等它：OPEN |
| `OF_HIT_RESULT=2` | 診斷用：**只對怪物**，用 280 取代那一個 UpdateHpMpTp（確實送出 280 時才取代）。用來回答「280 自己會不會讓血條動」 | 同上 |
| `OF_MOB_CASTBAR=1` | 怪物讀條的 ActorCast 秒數送「規則秒數 − 0.3」，判定仍在規則時間。只對「規則讀條＝monster-skills.json 的表定讀條，且 ≥ 0.5 秒」的技能生效 | INFERRED（只有國際版 ACT 紀錄，work/e26/ref/monsters.md；沒有 TC 實測） |
| `OF_MOB_CASTBAR_CUT_S`（預設 0.3） | 要減的秒數 | — |

既有開關 `OF_HIT_DELAY_S`（預設 0.6）**不要設成 0**：設 0 是 E24 之前的舊行為，HP 不延後，`OF_HIT_TMB` 與 `OF_HIT_RESULT` 都不會有任何作用。

**一場只開一個新開關**，否則結果無法歸因。順序：基準（全關）→ `OF_HIT_TMB` → `OF_HIT_RESULT=1` →（必要時）`OF_HIT_RESULT=2` → `OF_MOB_CASTBAR`。

## 1. 先知道的限制

| 項目 | 說明 | 標記 |
| --- | --- | --- |
| 只有 127 個技能有資料 | 資料來自本機轉換快取 state/conversion-cache/vfx/actions/presentation.json 列出的技能（GLA／PLD、MRD／WAR、CNJ／WHM、THM／BLM、ARC／BRD 已轉換的技能組）。**PGL／MNK、LNC／DRG、ROG／NIN、ACN／SMN／SCH 沒有資料**，照舊 0.6 秒 | MEASURED-static |
| 自動攻擊（技能 7／8）沒有資料 | 照舊 0.6 秒 | MEASURED-static |
| 怪物技能幾乎都沒有資料 | 怪物技能表 152 個技能編號裡只有 6 個（9、20、97、100、101、364）在資料內，其餘照舊 0.6 秒 | MEASURED-static |
| 同一個目標的 HP 仍然照先後順序落下 | 例如隊友的「戰女神之怒」（1.43 秒）還沒落下時，你的「先鋒劍」（0.47 秒）會等它。同一瞬間有兩下打在同一目標時，HP 一次扣完，時間取較晚的那一下 | implementation_choice（規則端一個目標一次只送一筆 HP） |
| 屍體停留時間變短 | 這一輪沒有改規則端。規則端在結算後 3.6 秒移除屍體，所以倒地後屍體停留約 3.6 − 延遲 秒（先鋒劍約 3.1 秒、火焰約 2.7 秒、上限 2.0 秒的技能約 1.6 秒） | MEASURED-static（Program.cs 的 3 + HitDelaySeconds） |
| 任務擊殺計數可能比怪物倒地早 | 計數與掉落訊息沒有跟著延後。0.6 秒時就有這個現象，延遲變長會更明顯 | 已知狀態 |
| 等待用戶端請求的玩家技能 | 玩家的 Effect 若在等用戶端請求（最多約 1.5 秒），HP 可能在 Effect 之前就先落下。這是既有行為，本輪沒有改善也沒有惡化；這種晚到的 Effect 不會收到 280 | 已知狀態 |

## 2. 準備

1. **規則端**：本階段沒有改任何 .NET 程式，單就本階段不需要重建。但 E26 前面幾個階段（開場區、副本等）改過規則端，而 `Play-Original.ps1` 只在 `work\original-front-build\bin\Reimagined.OriginalFront\release\Reimagined.OriginalFront.dll` 不存在時才建置；如果還沒照那些階段的步驟重建過，請先重建（與 work/e26/opening-live-steps.md 第 2 節、work/e26/live/duty.md 第 2 節相同的指令）：

   ```powershell
   $root = 'D:\Download\remake'
   $env:DOTNET_CLI_HOME = "$root\work\engine_route\dotnet-home"; $env:NUGET_PACKAGES = "$root\work\engine_route\nuget"; $env:MSBuildEnableWorkloadResolver = 'false'
   & "$root\work\engine_route\dotnet\dotnet.exe" build "$root\src\Reimagined.OriginalFront\Reimagined.OriginalFront.csproj" -c Release --artifacts-path "$root\work\original-front-build" -m:1 -p:BuildInParallel=false
   ```

2. 用存檔副本：`.\Play-Original.cmd -State <副本資料夾>`（放在 `state\original-client-runs\<名稱>` 底下）。建議兩個角色副本：一個 THM（火焰、暴雪、雷電）、一個 GLA（先鋒劍、暴亂劍、戰女神之怒），能招募隊友更好。
3. 每一場開始前先清掉上一場的開關（或開新的 PowerShell 視窗），再設這一場的開關，**在同一個視窗**啟動：

   ```powershell
   Remove-Item Env:OF_HIT_TMB, Env:OF_HIT_TMB_CAP_S, Env:OF_HIT_TMB_MIN_S, Env:OF_HIT_RESULT, Env:OF_MOB_CASTBAR, Env:OF_MOB_CASTBAR_CUT_S, Env:OF_HIT_DELAY_S -ErrorAction SilentlyContinue
   ```

4. 請開螢幕錄影（60 fps 最好）。這一輪要回答的問題都是「數字與血條差幾幀」，肉眼只能看出大概。
5. 記錄位置：`work\original-client-run\logs\`，前端 `play-<stamp>-front.log` 與同場的 `lobby-b-<數字>-play.log`（兩個都搜尋）。本輪相關的前端記錄行：

   | 記錄行 | 意思 |
   | --- | --- |
   | `HIT <目標> amount <量> instance <編號> effect sent; HP due +0.47 s` | 一個帶傷害的 Effect 送出了；後面的秒數是這一下 HP 要等多久。全關時永遠是 `+0.60 s` |
   | `HPSEND <目標> hp=<值> reason=effect inst=<編號> held 0.60 s` | 規則端送來命中後的 HP，先扣住（這裡的秒數是暫定值，`HIT` 行才是最後的值） |
   | `HPSEND <目標> hp=<值> reason=effect inst=<編號> released` | HP 送給用戶端了 |
   | `ERB <目標> seq <序號> hp <值> inst <編號> (EffectResultBasic 280, INFERRED layout) 0.47 s after its Effect` | 送出一個 280（只有 `OF_HIT_RESULT` 開著才有） |
   | `ERB <目標> seq <序號> not sent: ...` | 280 送不出去（HP 仍照常送）。請回報原文 |
   | `MOBCASTBAR action <技能> rules 3.00 s, bar 2.70 s (INFERRED: minus 0.30 s)` | 這次怪物讀條被縮短 |
   | `MOBCASTBAR action <技能> 2.50 s kept (...)` | 這次沒縮短，括號裡是原因（表裡沒有這個技能／規則秒數與表不同／短於 0.5 秒） |

6. 每一場結束後可以跑記錄閘門（只看前端送了什麼，不代表用戶端顯示了什麼）：

   ```powershell
   & 'D:\Download\remake\work\original-client-study\venv\Scripts\python.exe' -B 'D:\Download\remake\work\e26\tools\hit_timing_gate2.py' 'D:\Download\remake\work\original-client-run\logs\play-<stamp>-front.log'
   ```

   （`play-<stamp>-front.log` 是前端的標準輸出，與 E24／E25 的 `*-stdout.log` 是同一種內容；閘門已對一份既有的 E25 記錄跑過，格式相符。最近幾場 Play-Original 的記錄裡沒有戰鬥，所以沒有直接拿 `play-*-front.log` 驗過。）

   最後一行 `GATE2 PASS (0 violations)` 才算通過；`delays used` 那一行列出這一場用到的延遲（全關時只有 `0.60`）。如果該檔沒有任何 `HIT` 行，改用同場的 `lobby-b-<數字>-play.log`。

## 3. 基準場：全部關閉（一定要先做）

不設任何本輪開關，照常啟動。

1. THM對原野怪放「火焰」（技能 141）數次、「暴雪」（142）數次、「雷電」（144）數次。
2. GLA對原野怪用「先鋒劍」（9）數次。
3. 錄影逐幀看：從 **讀條跑完（或先鋒劍揮出）** 到 **傷害數字出現**、到 **血條變短**，各是幾幀。

| 要記下的數字 | 如果 C011 的假設成立，預期 |
| --- | --- |
| 火焰：數字出現時間 | 約 0.87 秒（26 幀 ÷ 30） |
| 暴雪 | 約 0.70 秒 |
| 雷電 | 約 0.90 秒 |
| 先鋒劍 | 約 0.47 秒 |
| 血條變短時間（全關） | 0.6 秒左右（不分技能） |
| 自動攻擊：數字與血條誰先 | 沒有預期值，請記下差幾幀（用來決定自動攻擊的延遲） |

如果數字出現的時間和上表**差很多**（例如每個技能都一樣、或都接近 0），C011 的假設就不成立：不用做第 4 節，直接回報這張表。

## 4. A 場：`OF_HIT_TMB=1`

```powershell
$env:OF_HIT_TMB = '1'
.\Play-Original.cmd -State <副本資料夾>
```

前端記錄的 `HIT` 行應該出現不同的秒數（`+0.87 s`、`+0.70 s`、`+0.47 s`…）。全部都還是 `+0.60 s`＝開關沒傳到前端（不是同一個視窗啟動），或 `OF_HIT_DELAY_S` 被設成 0。

| 動作 | 看到 | 意思 |
| --- | --- | --- |
| THM：火焰、暴雪、雷電 | 血條與數字在同一幀（或差 1–2 幀）變化 | 假設成立，這三個技能的值可用 |
| 同上 | 血條比數字**晚**一段固定時間 | 起算點比 Effect 早（例如用戶端從讀條結束前就開始算）。記下差幾幀 |
| 同上 | 血條比數字**早** | C011 不是數字出現的時刻，或用戶端另有延遲。記下差幾幀 |
| GLA：先鋒劍（用戶端自己按的瞬發技） | 血條與數字同時 | 瞬發技也是從收到 Effect 起算 |
| 同上 | 血條比數字晚（數字先出來） | **OPEN 的那一題**：用戶端從自己送出請求的時刻起算，不是從收到 Effect。請記下「按下技能到 Effect」大約多久（看動作開始到數字的幀數），之後要把這段時間扣掉 |
| 一擊打死怪物 | 怪物在數字出現時倒下，不會先倒；屍體停留約 3 秒（火焰約 2.7 秒） | 倒地跟著命中時間 |
| 同上 | 怪物先倒下、數字才出來 | 回報該場記錄裡 `DEATH ... held until its lethal hit lands` 與 `HIT` 兩行 |
| 你和招募的隊友同時打一隻怪 | 記下：兩個人的數字各自出現時，血條是各扣一次還是一次扣完 | 預期：同一瞬間結算的兩下會一起扣（已知限制）；不同時間的會各扣各的，但短的可能等長的 |
| 自動攻擊 | 與基準場相同 | 沒有資料，照舊 0.6 秒 |
| 怪物打你 | 你的 HP 條在怪物的攻擊數字出現時變化；MP 不會跳 | 多數怪物技能沒有資料，照舊 0.6 秒 |

20 次以上的連續施放裡如果出現「目前狀態無法使用」（LogMessage 579）且之後所有技能都放不出來，請回報；這個開關不改 Effect 封包本身，理論上與它無關，但要確認。

## 5. B 場：`OF_HIT_RESULT=1`（風險最高的一項，單獨做）

```powershell
$env:OF_HIT_RESULT = '1'
.\Play-Original.cmd -State <副本資料夾>
```

（要同時觀察命中時間的話，等 A 場有結論後再加 `OF_HIT_TMB=1` 做第二次；第一次只開這一個。）

前端記錄每一下命中應該有一行 `ERB ...`，緊接在 `HPSEND ... released` 之後。

| 看到 | 意思／下一步 |
| --- | --- |
| 一切和基準場相同（數字、血條、動作都正常），沒有斷線、沒有卡住 | 用戶端收下了 280。請特別比對：數字有沒有**出現兩次**、命中反應（怪物被打的動作）有沒有變得比較準 |
| 數字或命中反應的時間變了（例如變成跟著 280 出現） | 重要發現：用戶端在等確認。記下差幾幀。之後 `OF_HIT_TMB` 的延遲要以這個為準 |
| 斷線、畫面凍結、或用戶端當掉 | 280 的版面或時機不對。回報前端最後 30 行。關掉開關即可還原 |
| 連續施放約 20 次內出現「目前狀態無法使用」（LogMessage 579）且之後放不出技能 | 280 干擾了用戶端的施放狀態。回報出現前最後幾行 `ERB` 與 `EFFECT`。關掉開關即可還原 |
| 怪物打你時，你的 HP 條與隊伍列的 HP 在命中時變化，MP 沒有跳動 | 玩家當目標的路徑正常 |
| 你的 MP 在被打時突然歸零或跳動 | 280 的 +8 欄位被用戶端當成別的東西。回報 |
| **角色倒地、等待復活期間**被打（或倒地後） | 不應該出現新的 `ERB p...` 行（倒地期間前端不送 HP，也就不送 280）。復活站起來後 HP 正常。如果倒地期間角色站起來或 HP 條亂跳，回報 |
| 記錄裡有 `ERB ... not sent` | 前端自己拒絕送（例如還沒進區）。回報原文 |

### B2 場（只有 B 場沒出事才做）：`OF_HIT_RESULT=2`

```powershell
$env:OF_HIT_RESULT = '2'
.\Play-Original.cmd -State <副本資料夾>
```

這一場**只對怪物**把「命中後的 HP 封包」換成 280。

| 看到 | 意思 |
| --- | --- |
| 怪物血條照常隨命中變短 | 280 自己就會更新 HP（與靜態筆記一致）。之後可以考慮只送 280 |
| 怪物血條**不動**，直到自動攻擊的文字傷害、持續傷害或倒地才跳 | 用戶端沒有照筆記處理 280（版面錯，或這個 opcode 不是它）。回報；`OF_HIT_RESULT=1` 的結果也要重新解讀 |
| 怪物血條在倒地時才一次歸零 | 同上 |

做完請關掉（這是診斷模式，不是要長期開的設定）。

## 6. C 場：`OF_MOB_CASTBAR=1`

```powershell
$env:OF_MOB_CASTBAR = '1'
.\Play-Original.cmd -State <副本資料夾>
```

找會讀條放範圍技的怪（地上有預兆圈的那種，讀條 2.5 或 3.0 秒）。前端記錄每次讀條有一行 `MOBCASTBAR ...`。

| 看到 | 意思 |
| --- | --- |
| 讀條條在傷害出現前約 0.3 秒跑滿，預兆圈在命中時消失，傷害時間不變 | 與國際版紀錄一致 |
| 讀條條跑滿後預兆圈也提早消失 | 用戶端用讀條秒數決定預兆圈的長度。記下；這樣的話玩家看到的安全時間會比規則短 0.3 秒 |
| 在最後 0.3 秒（條已滿）走出範圍：沒有受傷 | 判定仍在規則時間（預期） |
| 同上，但仍然受傷 | 回報該次 `MOBCAST`、`MOBCASTBAR` 與命中的 `HIT` 行 |
| 讀條條跑滿後怪物提早做下一個動作、或動作被切斷 | 用戶端以讀條結束當成施放結束。記下 |
| 記錄全是 `MOBCASTBAR ... kept (...)` | 這隻怪的技能不符合條件（括號裡有原因）。換一隻怪 |

## 7. 回報時請附

- 每一場的 stamp、開了哪個開關、角色職業與等級。
- 第 3 節的表（基準的幀數）。這是最重要的一份：它決定資料表能不能用。
- 各場的表格裡你看到的是哪一列；不在表裡的現象請直接描述。
- 每一場的 `hit_timing_gate2.py` 最後兩行。
- 有錄影的話，檔名與大約的時間點。
