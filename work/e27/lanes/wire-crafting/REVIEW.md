# REVIEW: wire-crafting lane (read-only review, 2026-12-12)

**Verdict: integrate.** The patch and the HOOKS.md part A lines can go in as they are. The nits below are optional.

Scope: this was a read-only review. I edited nothing except this file. I ran no suites, no game and no server, and made no git writes.

## Checks
| Item | Result |
|---|---|
| `git apply --check wire-crafting.patch` at current HEAD 58ece803 (dirty tree) | OK |
| Patch adds only new files | Yes, 4 `new file` entries: `src/Reimagined.OriginalFront/E27/CraftingWire.cs`, `E27/CraftingWireChecks.cs`, `work/original-client-run/e27_crafting_flow.py`, `work/original-client-run/e27_crafting_replay.py`. No existing file is modified. `src/Reimagined.OriginalFront/E27/` does not exist yet, so nothing collides. |
| Inert until registered, default off | Nothing in the repo calls these files until the HOOKS.md A1-A4 / P1-P4 lines are added. The switch is `OF_CRAFT=1`, and only A2 reads it. The front reads it on every call. With the switch off, P2 returns False, P3/P4 forward to `r_unknown`, and P1 has no import side effects. One behaviour change with the switch off is documented: after A3, the host answers `craft-*` with a `crafting-disabled` refusal instead of giving no answer. The rules port is null, so an enabled host only refuses. |
| Hook anchors | All 7 distinct anchors occur exactly once at HEAD 58ece803 and in the working tree (`grep -cF`). The target symbols exist: `Op` (Func<string,Operation>), `Emit`, `Say`, `Check(bool,string)`, `RuleException.Code`, `SlotChange` (7-arg), `InvContainers.Crystals = 2001`, `inventory_packets.system_log_message`, `inventory_flow.reply_to_server_change`, `HQ_OFFSET`, `InventoryMirror`, `bridge._inv_send`, `inv_mirror`. |
| Absolute user paths or private data in the patch | None. The replay's exd default is relative to ROOT (`../FINAL FANTASY XIV TC/...`, read-only). |
| Network or process code | None. The replay uses a fake `Link`. The front only calls the existing `bridge.link.send`. No socket, subprocess or listener is added. |
| Checks assert something | Yes. The 21 host checks cover: switch off, unbound port, unknown recipe/op/attempt, one attempt at a time, settle refusal keeps the attempt working, forged client fields are ignored, no double settle, cancel, per-instance attempt keys, owner/character ownership, exception becomes a refusal, bad field type. The 30 replay checks decode 835 and 488 bytes at the documented offsets, check the mirror, and compare names and LogMessage texts with data. |
| Nothing invented | The stub recipe is labelled as a stub. The chat rows are labelled candidates (INFERRED use) and sit behind a second switch that is off by default. Unknowns are listed as OPEN rather than filled in. |
| STATUS.md honest | Yes. It separates MEASURED, INFERRED and OPEN, and it says that nothing ran in the client and no crafting rules were exercised. |

## Name spot-check against local TC sheets (tools/job_audit/local_excel.py, read-only exd), 32 entries, all match
- **Item Column0:** 2 火之碎晶, 5056 青銅錠, 5106 銅礦, 5107 錫礦.
- **LogMessage Column0** (texts as the lane cites them, after the leading player-name macro):
  - 1134 的背包已滿，無法進行製作作業。
  - 1135-1142: wrong class for 木工師 / 鍛造師 / 甲冑師 / 金工師 / 皮革師 / 裁縫師 / 鍊金術師 / 烹調師.
  - 1143 等級不足…
  - 1144 素材不足…, 1145 水晶不足…, 1146 素材與水晶不足…
  - 1150 開始製作「」。, 1151 …×…, 1156 製作「」成功！, 1157 …×…成功！
  - 1160 製作失敗了……, 1161 中止了製作作業。
- **CraftType 0-7:** 木工 鍛造 甲冑 金工 皮革 裁縫 鍊金 烹調.
- **Recipe row 1:** the raw columns contain 1, 5056, 5106, 5107 and 2, as STATUS says.

## Nits (optional, not blocking)
1. STATUS.md and HOOKS.md cite HEAD 73e5d7ef. HEAD is now 58ece803. The patch still applies and every anchor is still unique.
2. STATUS.md "What I ran" includes the absolute scratch path, which contains the local user name. The path is outside the patch, but it could be replaced with `<scratchpad>/wc`.
3. In the CraftingWireChecks stub, the crystal slot is written as `FireShard - 2`, which evaluates to slot 0. A literal `0` would be clearer.
4. A4 adds 21 lines to `--self-test`. Any recorded self-test totals will move by 21.
