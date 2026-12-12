# REVIEW: wire-shops (read-only review, 2026-12-12)

Verdict: **integrate**, but only as the chosen one of the two alternatives. Do not also integrate sys-shops (same rule, same switch `OF_SHOP_BUYBACK_VALIDATE`).

## Checked
- `git apply --check work/e27/lanes/wire-shops/wire-shops.patch` from the repo root: OK. HEAD is now 95e2d89a, not 6ab75b63 as STATUS says. `git diff 6ab75b63 HEAD` shows no change under src/Reimagined.OriginalFront, src/Reimagined.Runs or event_flow.py, so the base is still valid.
- New files: 4, all `new file` from /dev/null: `src/Reimagined.OriginalFront/E27/E27Shops{Wire,Checks}.cs` and `work/original-client-run/e27_shops_{wire,replay_test}.py`. None of them exist in the tree yet. They are outside the lane folder, but they are the declared target paths and the lane folder holds only the patch, STATUS, HOOKS and this review.
- Inert by default: nothing calls the new code until hooks H1-H4 and F1-F3 are added. `Attach` and `Guard` return null unless the env value is exactly "1". The probe returns at once unless `OF_E27_SHOPS_PROBE=1`. The Python test name `e27_shops_*` is not matched by the `test_*.py` glob.
- Hook anchors: all 7 occur exactly once in the current working tree (Program.cs H1-H4 anchors, event_flow.py F1-F3 anchors). The index is LF and the working tree is CRLF, as HOOKS.md says.
- No absolute user paths and no private data. The project root comes from a parameter or `REIMAGINED_PROJECT` or a walk up the tree. Temp dirs come from `Path.GetTempPath` / `tempfile`. The code has no sockets, no HTTP and no process calls. The only I/O is an optional JSONL append to an operator-given path.
- Host claims verified in code: `ShopBuyback` (RunService.Quests.cs:360) never looks up the shop id, while ShopBuy and ShopSell refuse `unknown-shop` (:293, :324). `ShopCatalog.Find/Count/SellPrice`, `RunService.Buyback`, `BuybackLine` fields and the `QuestHost` primary constructor all match what the patch uses.
- The checks assert real values: gil before and after, buy-back list length, the refusal reason, ctx and shopId, that the refusal keys equal QuestHost's shop-result keys, byte-identical packets with the probe off, and the probe record contents.

## Name spot-check against the installed TC sheets (named_tables/exd, read with tools/job_audit/local_excel.py), 12 entries, all verbatim
GilShop 262151 = 購買道具; GilShop 263244 = empty name (matches shops.json: no items, no seller); ENpcResident 1001276 = 麥森塔, title 黑兔堂採購部長; PlaceName 23 黑衣森林, 506 格里達尼亞城區, 52 格里達尼亞新街; Item 4868 基沙爾野菜, 6003 微炸彈, 6004 自走人偶001號, 5594 1級黑暗物質; LogMessage 1687 exists (the Gil buy line that STATUS asks to confirm in play).

## Honesty of STATUS.md
Accurate. The front-side "cannot fire" point is labelled INFERRED, and the stale-shop case and the front refusal answer are labelled SYNTHETIC. U3, the 946 size, client display, SpecialShop and questGate stay OPEN. Everything is marked engineering-only and scratch-run. I did not rerun the 21/21 or 9/9 runs: this review was read-only.

## Notes (none block integration)
1. Update the base hash in STATUS.md / HOOKS.md (6ab75b63 -> current HEAD) at integration time.
2. The lane's own value is low (hardening only, unreachable through our front, per STATUS). The probe (U3 / 946 size) is its most useful part for the next live session.
3. Item 5594 with price 2 and gil 3 in the Python replay are synthetic host answers, not catalogue values. They are labelled as such, so nothing needs to change.
