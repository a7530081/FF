# REVIEW adapt-mail (2026-12-12, HEAD f61df076)

This is a read-only review. The fixes were made in scratch, and the patch that results is FINAL/adapt-mail.patch.

**Verdict:** integrate-after-fix. The fixes M1–M3 below are applied in FINAL.

## Checked OK
- **Applies cleanly and adds only new files.** `git apply --check` passes from the repo root, and the patch adds 9 files and edits nothing. The rules side does need hook H1 to compile: RunService.Mail.cs uses `Career.ClientMail`. Apply H1 in the same commit.
- **Default off.**
  - The rules side builds `MailHost` only when `OF_ADAPT_MAIL == "1"` (H3). With it unset, `mail-op` gets the reply `mail-disabled` (H4).
  - The front reads its switches on every call, and B2/B3 return False when off.
  - The H1 property is `WhenWritingNull`, so saves stay unchanged until mail is used.
- **Hook anchors.** All 9 occur exactly once, both in `git show HEAD:<file>` and in the working tree:
  - State.cs ×1;
  - Program.cs ×4;
  - bridge_front.py ×4.
- **Names and rows are verbatim from TC data.**
  - `check_sheet_rows.py` gives 40/40, covering:
    - Addon 420–1869;
    - LogMessage 26, 27, 28, 370, 376–378, 482, 678, 1473, 3902 and 3903;
    - ENpcResident 1003567, 1001176 and 1005989 (郵差莫古利);
    - CustomTalk 720898 (CmnDefMogLetter_00002);
    - the patch header strings, which equal Addon 1808 and 1809.
  - Separate spot check of the replay's item ids against Item: 5056 青銅錠, 5106 銅礦, 5333 草線, 4551 治療劑. All 4 equal the sheet.
- **Nothing invented.** The letter body is always empty, because no TC letter text was found (gap G3). The subject is always a TC name row. The 5-items-per-letter limit is labelled INFERRED, as an implementation choice.
- **No player-to-player mail.** Friend mail is refused with `friend-mail-not-supported`, and there is no multi-human feature.
- **No collision with the main-tree store Mailbox.** `ClientStore.Mailbox` keeps the store mail. It moves into letters only with `OF_ADAPT_MAIL_STORE=1`, and only on the 1810 request, never on sync (MailHost.cs comment).
- **The tests assert behaviour.**
  - The replay runs through MailHost, and the expected results are compared.
  - There are targeted checks for capacity, the split, unique items, a full bag, persistence, store absorption and the companion letter.
  - STATUS records a mutation test.

## Fixes (applied in FINAL)
- **M1. Switch values are inconsistent between the two sides.**
  - Problem: `adapt_mail.enabled()` accepted `1/on/true/yes`, but the rules side (H3) and `store_flow.enabled` accept only `1`.
  - Failure: with `OF_ADAPT_MAIL=on` and `OF_ADAPT_MAIL_352=on`, the front consumed client 352 while the rules had no MailHost. The 1810 button then claimed nothing, and the store claim never ran.
  - Fix: only `'1'` turns a switch on. A test was added.
- **M2. Store items stranded by a configuration trap.**
  - Problem: the trap is `OF_ADAPT_MAIL_352=1` together with `OF_STORE_MAIL=1`, but without `OF_ADAPT_MAIL_STORE=1`. The front then took 352 away from the store claim, and the store list was never absorbed. STATUS documented this as a known limit.
  - Fix: in that combination the front now leaves 352 to the store claim. A test was added.
- **M3. Wrong sender header on system letters.**
  - Problem: the replay helper always used the Addon 1808 header (特典與商城道具郵件), even for system letters, so the fixture showed system letter 4 under 1808. `MailSystemHeader` (Addon 1809 遊戲管理員郵件) was never used.
  - Fix: the helper now picks the header by category. The fixture was regenerated through `REIMAGINED_MAIL_DUMP`; the only difference is letter 4's senderRef, which goes from 1808 to 1809. A Python test asserts `{reward: 1808, system: 1809}`.

## Noted, not changed
- `ClientMailState.Keys` keeps the newest 1024 delivery keys. A caller that re-delivers a key older than that would mail it again, so callers must use event keys that do not repeat. This is recorded in FINAL/HOOKS.md.
- A store item already inside a letter can be bought again through chat `mail request` without take (STATUS known limit, ClientStore.cs:269). The 1810 path takes the item at once.
- Every rules-side caller of `Deliver` must pass the category header (1808 or 1809) as `SenderRef`. MailRules does not fill it in.
