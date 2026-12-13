# Codex 提案修補的總表與順序（主線 950a08ea，2026-12-13）

這一頁給接手整合的人用（Codex 的任務 27，或之後的 Claude Code）。內容是 `tools/claude/patch_audit.py` 對 `work/codex` 底下全部修補檔的盤點結果。工具只讀 git 物件、只寫暫時的索引檔，不動工作目錄，也不啟動任何程式。

標記：MEASURED 是工具實際跑出來的；INFERRED 是我從結果推的，整合前請再確認。「套得上」只代表 `git apply` 乾淨通過，不代表行為正確，也不代表建置或測試通過（這裡沒有 .NET，沒有跑）。

## 重跑

```
git fetch origin
mkdir work\codex\takeover3
cmd /c "git show origin/claude/handbook:tools/claude/patch_audit.py > work\codex\takeover3\patch_audit.py"
python work/codex/takeover3/patch_audit.py --rev HEAD --root work/codex --max-stacks 90 --commit-order work/codex/ --commit-order work/codex/expansion-handoff/job- --md work/codex/takeover3/patch-audit.md --json work/codex/takeover3/patch-audit.json
```

取出工具那一行請用 cmd 的轉向；PowerShell 的 `>` 會把檔案存成 UTF-16，Python 讀不了。資料夾已存在就略過 mkdir。

約三分鐘。主線每整合一批就重跑一次：已進主線的會變成「already in」，被新提交弄壞的會從「alone」掉到「needs earlier」。

## 結果（MEASURED）

修補檔共 1,209 份。

| 狀態 | 份數 | 說明 |
|---|---:|---|
| 可以單獨套上主線 | 968 | 另有 2 份要忽略空白差異（資料檔是 CRLF） |
| 已經在主線裡 | 46 | arr-base 36、live-support 7、takeover 1、hw-base 1、data-upload 1 |
| 要先套前面的修補 | 193 | 見下 |

各資料夾的數字在 `audit-950a08ea.md` 的 By folder。

### 記錄下來的順序都還能用

`work/codex` 裡共有 377 份記錄的順序（`apply-order.md`，以及 `verification.json` / `verified.json` 的 `order` / `patches`）。由長到短重放了 90 份互不為前綴的，全部通過：89 份每一步都乾淨套上；`expansion-handoff/verification.json` 的 140 步有 2 步已在主線且內容相同，其餘 138 步乾淨套上。

193 份「要先套前面的」裡，149 份被這些重放過的順序涵蓋，1 份（`live-support/field/field.patch`）只在沒重放的順序裡，43 份不在任何記錄的順序裡。

### 沒有單一的總順序

照修補檔第一次提交的先後，把還沒進主線的 1,163 份逐一疊上去、套不上就跳過：留下 936 份可以疊成一串，6 份內容已被這一串包含，221 份和這一串衝突（其中 152 份單獨套得上）。所以各資料片的疊加是分岔的，同一層的兄弟提案會改同一段，不能全部一起套。那 936 份的順序在 `audit-950a08ea.json` 的 `commitOrder[0].placed`。

INFERRED：衝突最多的是各資料片的 `guard.patch`（都在 `src/Reimagined.Runs/RunService.Quests.cs` 同一處接著加一行拒絕條件）和 takeover2 裡同一條線的替代版本。整合時每一支要照它自己記錄的順序套，或是把這些逐行的拒絕條件改成一張表，之後就不再互相衝突。

### 不在任何記錄順序裡的 43 份

| 類別 | 份數 | 內容 |
|---|---:|---|
| 內容大多已在主線 | 11 | arr-base 05 到 11 共 8 份、`event-enemy/event-enemy-wiring.patch`、`takeover/patches/02-cutscene.patch`、`takeover/patches/03-event-enemy.patch`。加的行九成以上已在主線同一個檔案裡；INFERRED：是 Claude Code 改寫後整合的版本，原檔可以視為已處理 |
| 照提交先後可以排進去 | 17 | 其中 15 份是 `expansion-handoff/job-*` 職業任務鏈 |
| 仍然沒有位置 | 15 | 見下 |

職業任務鏈（`expansion-handoff/job-*`）共 60 份，沒有寫下順序。照提交先後重放，55 份一次疊上、不用重試，順序列在 `audit-950a08ea.md` 最後一節，可以直接當這一族的套用順序。沒疊上的 5 份：`job-unlock-five/grant.patch`（單獨套得上，和這一串衝突）以及青魔法師的 4 份。

仍然沒有位置的 15 份：

- 青魔法師 4 份：`job-blue-first/selection.patch`、`job-blue-learning/learning.patch`、`job-blue-duty/duty.patch`、`job-blue-chain/chain.patch`。STATUS 只寫到彼此，第一份在主線和它自己記錄的 base 上都套不上。這是唯一一組近期又找不到前置的提案，請 Codex 補一份 `apply-order.md`。
- 早期（12 月 11 到 12 日）的 9 份：`arr-base/round2-duties/final-binding/final-binding.patch`、`data-inventory/gitignore.patch`、`kill-binding/counter-policy.patch`、`paths/local-quest-data.patch`、`paths/relocatable-paths.patch`、`store/store.patch`、`store/local-window-tests.patch`、`test-fixes/data-counts.patch`、`takeover/patches/04-event-enemy-capability.patch`。INFERRED：目標檔案後來被主線改過，要對現在的主線重做或標成作廢；`store.patch` 加的行有八成已在主線，04 是 Codex 自己不建議整份套的草稿。
- takeover2 的 2 份：`c5-sys-chocobo-companion/proposal.patch`、`wire-teleport/proposal.patch`。後者在它記錄的 base 上單獨套得上，是主線之後的提交讓它過期。

## 這份盤點沒有涵蓋的

- 沒有建置、沒有跑 .NET 或前端測試；Codex 的檢查腳本要讀它電腦上的素材與參考資料夾，這裡跑不了，驗證數字仍是 Codex 自己的。
- 沒有判斷任何一份提案的行為對不對，也沒有實機。
- `work/e27/lanes` 的 171 條線另有整合清單（`INTEGRATION-MANIFEST.md`，183 步），不在這份盤點裡。
