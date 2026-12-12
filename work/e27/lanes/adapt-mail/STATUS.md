# adapt-mail STATUS (2026-12-12)

Lane folder: work/e27/lanes/adapt-mail/. Nothing in the main tree was modified. All experiments ran in a scratch directory outside the repo.

## Deliverables
- DESIGN.md: decisions, 改編 table, mail packet list (known / OPEN), gaps G1-G7.
- adapt-mail.patch: 9 NEW files only. `git apply --check` from the repo root passed for all 9.
  - Applying the patch in an empty scratch directory reproduced the staging tree; `diff -r --strip-trailing-cr` showed no differences.
  - src/Reimagined.Runs/ClientMail.cs: rules and state.
  - src/Reimagined.Runs/RunService.Mail.cs: receipted operations.
  - src/Reimagined.OriginalFront/MailHost.cs: JSON adapter.
  - tests/Reimagined.AdaptMail.Checks/{csproj, Program.cs, replay.jsonl}: offline replay and rules checks.
  - work/original-client-run/adapt_mail.py: front.
  - work/original-client-run/test_adapt_mail.py: front offline replay.
  - work/original-client-run/fixtures/adapt-mail-replay.json: the rules' mail-result stream, used by the Python replay.
- HOOKS.md: rules hooks H1-H5 and front hooks B1-B4, one line each.
- apply_hooks_host.py, apply_hooks_bridge.py: insert those exact lines. Used only against scratch copies.
- check_sheet_rows.py: re-reads every cited TC row.
- make_patch.py: builds the patch.

## Switches (all default off)
OF_ADAPT_MAIL, OF_ADAPT_MAIL_352, OF_ADAPT_MAIL_STORE, OF_ADAPT_MAIL_COMPANION, OF_ADAPT_MAIL_STATUS_REF.

OF_ADAPT_MAIL_STATUS_REF has no effect yet: S_MAILBOX_STATUS is None because the opcode is OPEN.

## What I ran
All in scratch. "Fresh copy" below means: a fresh copy of the current src/, plus the patch, plus H1-H5.

| Check | Result |
|---|---|
| Build Reimagined.OriginalFront (whole host), fresh copy | 0 warnings, 0 errors |
| Build and run tests/Reimagined.AdaptMail.Checks, fresh copy | 11/11 |
| Same, with one fixture expectation changed (27,28 → 28,27) | the replay check fails, as it should (mutation test) |
| Existing tests/Reimagined.Store.Checks with H1 applied | 23/23 |
| Hook appliers on CRLF working-tree copies (Program.cs, State.cs, bridge_front.py) | line endings kept (CRLF only) |
| test_adapt_mail.py in a scratch copy of work/original-client-run plus the patch files | 12 tests OK |
| bridge_front.py with B1-B4 inserted (scratch copy) | `ast.parse` OK. Not imported, not run. |
| check_sheet_rows.py | 40/40. Addon / LogMessage / ENpcResident / CustomTalk rows, and the patch header strings equal Addon 1808/1809. |

Tools used: .NET from work/engine_route/dotnet with a private --artifacts-path; Python from work/original-client-study/venv (-I -B -X utf8). Nothing else was started: no game, no listeners, no run-suites.

## Evidence
- MEASURED (TC sheets, rows checked by check_sheet_rows.py):
  - Capacities: Addon 437 (system letters 10), 438 (gift / store letters 20), 439 / 1856 (friend item letters 20, gil not counted).
  - Category names: 1807 / 1808 / 1809.
  - Request button: 1810 / 1811. Take all: 430.
  - Warnings: 1867 / 1868 / 1869.
  - LogMessage 26, 27, 28, 370, 376, 377, 378, 482, 678, 1473, 3902, 3903 (text).
  - ENpcResident 郵差莫古利. CustomTalk 720898 = CmnDefMogLetter_00002.
- MEASURED (files):
  - Client 352 claim: work/lane-store-re/findings.md:151-155.
  - 836 type 1 clears container 2002: docs/original-client-inventory-packets.md:161.
  - Postman placements and handler 0xB0002: data/original-client/npcs/*.json.
  - Existing store mailbox: src/Reimagined.Runs/ClientStore.cs:128-129 and 320-328.
- INFERRED:
  - Params of LogMessage 27/28. Their SeString macros match 750/751, which are already used.
  - Client 351 is the list request (findings.md:156-159).
  - 5 attachments per letter, from the 48 B REF attachment block.
  - The TC list entry of 232 B equals the Kawari MailboxPreview entry.
- OPEN:
  - Every TC server mail opcode and layout: status, preview list, letter, update.
  - The client opcodes for view / delete / take-attachment.
  - The postman CustomTalk scene.
  - The original's bag-full row, and whether a take is partial or all-or-nothing.
  - Retention period.
  - Market proceeds (no adapt-market lane exists yet).
  - NPC letter text: quest text sheets were not searched.

## Known limits (engineering only)
- The client mail window cannot show any letter: the list packets are OPEN.
- The usable path is the 1810 button with OF_ADAPT_MAIL_352=1, which requests delivery and takes every attachment, or the chat `mail ...`. Letters are listed only in the front log.
- Companion letters exist only for coffer items refused with bag-full (H5). No other companion content.
- Quest and market sources are API only. No quest lane calls them yet.
- Known limit: a store item turned into a letter by chat `mail request` (no take) can be bought again while it sits in the letter. ClientStore.cs:269 checks only the bag and the store list. The 1810 path with OF_ADAPT_MAIL_352 takes the item at once, so it is not affected.
- OF_ADAPT_MAIL_352 with OF_STORE_MAIL also needs OF_ADAPT_MAIL_STORE. Otherwise the store list is never moved, and the 1810 button no longer claims it.
- Sibling lanes checked: no adapt-market lane exists. The c5-sys-retainers and open-retainer patches contain nothing about mail and none of this lane's hook anchors.

## Live measurements needed
1. Talk to a 郵差莫古利 with the login-burst recorder running. Record:
   - the event start / scene for 0xB0002;
   - the client opcode sent when the mail window opens (351 or 510 / 580 / 386?);
   - every server opcode the client waits for.
2. With the window open, press 1810 配發. Confirm 352 (8 B) and the 10 s cooldown. Then press 領取全部 and delete one letter, and record those client opcodes and sizes. They are expected near the REF Kawari sizes 64 / 16.
3. Replay guess: send the REF 16 B MailboxStatus on one candidate opcode at a time in a no-input run, and watch for the 「收到了新的郵件」 (Addon 1114) notification.
4. With OF_ADAPT_MAIL=1 OF_ADAPT_MAIL_352=1 OF_ADAPT_MAIL_STORE=1 OF_STORE=1, buy one item with mail and press 1810. Check in the chat log that LogMessage 27 shows the item and its count in the right order.

## Top open item
G1: the TC 7.3 server mail packets (MailboxStatus / preview list / letter). Until they are known, the original mail window stays empty, and the 352 → take-all interim (改編) is the only in-client path.

## 2026-12-12 FINAL pass (HEAD f61df076)
- **Review fixes.** REVIEW.md was written, and M1–M3 are applied in `FINAL/adapt-mail.patch`.
- **"Known limits" line about `OF_ADAPT_MAIL_352` with `OF_STORE_MAIL` (DESIGN.md line 61): superseded by M2.** In that combination without `OF_ADAPT_MAIL_STORE`, the front now leaves client 352 to the store claim. Store items can no longer be stranded.
- **Switches.** A switch is on only when set to `1`, on both sides (M1).
- **Header.** System letters carry Addon 1809 (M3). The fixture was regenerated, and only that field changed.
- **Test results.** AdaptMail 11/11 and Python 15/15. Store.Checks gives 23/23 with H1 applied.
- **Built together with adapt-market.** Results:
  - OriginalFront, AdaptMail, E27AdaptMarket.Glue and Store checks all build with 0 warnings and 0 errors;
  - test results 11/11, 5/5 and 23/23.
- **Not measured.** These are engineering checks only; nothing was run in the client.
