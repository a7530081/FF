# REVIEW: c5-sys-retainers (read-only review, 2026-12-12)

Verdict: **integrate** (nits below are optional, none blocks).

## Checks

| Check | Result |
|---|---|
| `git apply --check c5-sys-retainers-0001.patch` at current HEAD (fb0e1baf) | OK |
| New files only | Yes: 5 new files (`data/original-client/e27-sys-retainers/{register,ventures}.json`, `work/original-client-run/e27_retainers_{build,rules,test}.py`). No existing file is modified. The `e27_*` prefix in work/original-client-run follows the other E27 lanes. |
| Inert / default-off | Yes. `Ventures()` and `inferred_tier()` call `_gate()` and raise PermissionError unless `OF_E27_RETAINERS == "1"`. Nothing imports the module. register.json has `"playable": false` and nothing reads it. HOOKS.md adds no hook, only the unset-list line. |
| Absolute user paths / private data in patch | None. The only absolute path is `D:/Download/nj4h96/tables` (the local conversion pack, overridable by env `E27_TABLES`) and `exdio.EXD` via the existing tool. |
| Network / process code | None. The rules import only json/os/pathlib (the test asserts this via AST). No socket, subprocess or listener in the builder or test. |
| Names verbatim | 993 names in ventures.json (items, ClassJobCategory, ClassJob) compared with nj4h96 tables: 0 mismatches. 17 spot-checks read directly from the TC named_tables EXD via exdio: Item 2 火之碎晶, 5 土之碎晶, 8 火之水晶, 12 雷之水晶, 13 水之水晶, 5291 柔軟的粗皮, 5318 結實的筋腱, 4850 蜂蜜, 5111 鐵礦, 21072 探險幣, 7064 傳喚鈴; ClassJobCategory 17 採掘師, 18 園藝師, 19 漁師, 34 戰鬥精英 魔法導師; RetainerTaskRandom 30001 探索委託：平地1級. All match the patch. |
| Values not copied unverified from Codex | The Codex claims (task 1, Normal 1) are re-measured from the EXD by the builder and asserted in the test. The column names are labelled INFERRED. The open/closed split is a conservative rule choice and is labelled as such. |
| No second rule set | open-retainer only lists RetainerTask script calls and a gap entry; it has no venture rules. No other lane patch mentions RetainerTask/VentureCost/MaxTimemin. Codex rules.patch is replaced, not kept alongside. |
| No multi-human features | Owner-only checks; market selling is excluded. |
| Tests assert something | Yes: rebuilt catalogue == committed file, verbatim names, link integrity, purity, and a replay of refusals (switch off, other actor, wrong class, random task, cost, level, bool-as-int, double send, early collect, bad tier, full bag, replayed serial). |
| STATUS.md honest | Yes. It states that no .NET, suite, server or game was run and that the replay is rule-level only; no client behaviour is claimed. |

## Nits (optional)

1. STATUS.md "What I ran" gives the full scratch path under the user profile (`C:/Users/<user>/AppData/...`). That path is not in the patch. It could be shortened to "session scratchpad".
2. STATUS.md says the apply check was run at HEAD c8be4ac6; it also applies at fb0e1baf.
3. Item 7064 傳喚鈴 is checked here but is not in ventures.json (owned by open-retainer); no action needed.

I did not run the lane test, .NET, suites, servers or the game. The patch was not applied.
