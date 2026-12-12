# READY: adapt-mail (2026-12-12, HEAD f61df076)

## Verdict
**ready.** This is an owner-decided 改編: a mailbox simulated on the NPC side. It is default-off. The original mail window stays empty until the TC mail packets are known (gap G1).

## Codex version
**None.** `work/codex/takeover2/adapt-mail/` does not exist. Codex's mail proposal (an Inbox; WAVE5 line 112, marked "先留") and the c5-sys-mail lane are reference only, and this lane supersedes c5-sys-mail. The c5-sys-mail citations already in use here are ClientStore.cs Mailbox and the 352 claim (findings.md Q6).

## Files the patch adds
`FINAL/adapt-mail.patch` adds 9 new files and edits nothing. Its SHA-256 is 43cfb553ce224ad4c54a90f8b7f1e9e28077e27a8870df70d771e5f54c5ac0a0.
- src/Reimagined.Runs/ClientMail.cs
- src/Reimagined.Runs/RunService.Mail.cs
- src/Reimagined.OriginalFront/MailHost.cs
- tests/Reimagined.AdaptMail.Checks/{Reimagined.AdaptMail.Checks.csproj, Program.cs, replay.jsonl}
- work/original-client-run/adapt_mail.py
- work/original-client-run/test_adapt_mail.py
- work/original-client-run/fixtures/adapt-mail-replay.json

## Fixes applied (see REVIEW.md)
- **M1.** Only `1` turns a switch on, matching the rules side and store_flow.
- **M2.** Client 352 is not taken from the store claim when `OF_STORE_MAIL=1` without `OF_ADAPT_MAIL_STORE=1`.
- **M3.** The sender header follows the category: Addon 1809 for system letters. The fixture was regenerated, and only that field changed.

## Hooks the integrator must add (FINAL/HOOKS.md)
**Rules side, H1–H5:**
- H1: `Career.ClientMail` in State.cs. This one is mandatory, because the patch does not compile without it.
- H2 and H3: the `mailHost` field and its construction under `OF_ADAPT_MAIL`.
- H4: the `mail-op` case.
- H5: the coffer overflow companion letter.

**Front side, B1–B4 in bridge_front.py:**
- B1: the import.
- B2: the client packet.
- B3: chat.
- B4: `r_mail_result`.

`FINAL/apply_hooks_host.py <tree>` and `FINAL/apply_hooks_bridge.py <bridge_front.py>` insert exactly these lines.

## Switches
All default off, and each is on only when set to `1`:
- **`OF_ADAPT_MAIL`**: the feature.
- **`OF_ADAPT_MAIL_352`**: the 1810 配發 button means request plus take all.
- **`OF_ADAPT_MAIL_STORE`**: the store mailbox becomes letters.
- **`OF_ADAPT_MAIL_COMPANION`**: a duty coffer item that is refused because the bag is full comes back as a companion letter.
- **`OF_ADAPT_MAIL_STATUS_REF`**: has no effect, because the opcode is OPEN.

## What it makes playable after integration
No quests, duties or items become newly playable. It adds 2 in-client paths that still need a live check:
1. **Store purchase with mail.** Buy, press 1810 配發, and the items land in the bag. Switches: `OF_STORE`, `OF_STORE_MAIL`, `OF_ADAPT_MAIL`, `OF_ADAPT_MAIL_352` and `OF_ADAPT_MAIL_STORE`.
   - The 352 claim is only MEASURED-static (findings.md Q6.1).
   - Still needed: a live check that 352 is sent with 8 B, and that LogMessage 27 shows the item and count in the right order (STATUS live item 4).
2. **Duty coffer item when the bag is full.** It becomes a companion letter.
   - Switches: `OF_DUTY`, `OF_ADAPT_MAIL` and `OF_ADAPT_MAIL_COMPANION`. `OF_ADAPT_MAIL` is needed because H5 only fires when `mailHost` exists.
   - Take the letter with chat `mail`, or with the 1810 button. The button needs `OF_ADAPT_MAIL_352` too, plus `OF_ADAPT_MAIL_STORE` when `OF_STORE_MAIL` is on (M2).
   - Still needed: a live clear with a full bag.

What stays unavailable:
- **The client mail window list, view, take and delete.** Needs the TC server mail opcodes and layouts (G1), and the client opcodes for view, delete and take (STATUS live items 1 to 3).
- **Quest-reward and market-proceeds letters.** The API exists, but no caller uses it yet.

## Checks run
- **Combined with adapt-market:** see Conflicts below.
All of these ran in scratch from `git archive HEAD`. Nothing ran in the game or on a server.
- `git apply --check FINAL/adapt-mail.patch` from the repo root: OK.
- A real apply into a fresh HEAD copy, plus H1–H5: OK.
- Builds, each with 0 warnings and 0 errors:
  - `dotnet build src/Reimagined.OriginalFront` (the whole host);
  - `dotnet build tests/Reimagined.AdaptMail.Checks`.
- **AdaptMail checks: 11/11.**
- **`test_adapt_mail.py`: 15 tests OK.** That is the earlier 12 plus 3 new tests for M1, M2 and M3.
- `tests/Reimagined.Store.Checks` with H1 applied: 23/23. Its saves went to the scratch copy.
- bridge_front.py with B1–B4 applied: `ast.parse` OK. It was not run.
- `check_sheet_rows.py`: 40/40. The Item spot check gave 4/4.
- Not run: work/e14/run-suites.sh, the game and the servers.

## Conflicts with other lanes
- **File paths and ids.** No other lane patch adds these 9 paths. This was an exact, case-insensitive scan of every `diff --git` path in `work/e27/lanes/*/*.patch` and `*/FINAL/*.patch`. There are no quest ids or register.json entries.
- **c5-sys-mail.** Superseded. Do not integrate its rule set.
- **Codex Inbox.** Not integrated (WAVE5 section 2 keeps one rule set).
- **Hook anchors shared with other lanes.** These are all one-line inserts (FINAL/HOOKS.md).
  - **adapt-market was built together with this lane.** In one scratch HEAD copy, I applied both lanes' patches, then the market applier, the mail host applier and the bridge applier. Results:
    - OriginalFront, AdaptMail.Checks, E27AdaptMarket.Glue.Checks and Store.Checks: 0 warnings, 0 errors;
    - mail 11/11, market glue 5/5, store 23/23;
    - both Python test files OK;
    - bridge `py_compile` OK.
  - **The other lanes were not built together with this one:**
  - adapt-market (storeHost, ClientStore, store chat);
  - c5-sys-chocobo-companion;
  - wire-crafting;
  - wire-gathering;
  - wire-repair-materia;
  - c5-sys-weather-time.
- **adapt-market proceeds.** Market proceeds go through this lane only if adapt-market decides to call `MailHost.Deliver`. Today it does not, so there is no conflict.
