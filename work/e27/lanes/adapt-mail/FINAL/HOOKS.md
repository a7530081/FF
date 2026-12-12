# adapt-mail HOOKS (integrator)

1. From the repo root: `git apply work/e27/lanes/adapt-mail/FINAL/adapt-mail.patch`. It adds 9 new files and changes nothing else.
2. Add the hooks below. Every hook is one line, placed next to a unique anchor.
3. `apply_hooks_host.py <tree>` and `apply_hooks_bridge.py <bridge_front.py>` insert exactly these lines. This lane ran them only against scratch copies.

Without H1 the patch does not compile: RunService.Mail.cs uses Career.ClientMail.

## Rules side (.NET)

| # | File | Anchor (unique) | Insert | Line |
|---|---|---|---|---|
| H1 | src/Reimagined.Runs/State.cs | `public ClientStoreState? ClientStore { get; set; }` | after | `[System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)] public ClientMailState? ClientMail { get; set; }   // adapt-mail HOOK` |
| H2 | src/Reimagined.OriginalFront/Program.cs | `private StoreHost? storeHost;` | after | `private MailHost? mailHost;         // adapt-mail (work/e27/lanes/adapt-mail): 莫古利信箱 (改編), only with OF_ADAPT_MAIL=1` |
| H3 | Program.cs | `inventory = new InventoryHost(runs, Op, Say);` | after | `if (Environment.GetEnvironmentVariable("OF_ADAPT_MAIL") == "1") mailHost = new MailHost(runs, Op, Say, absorbStore: Environment.GetEnvironmentVariable("OF_ADAPT_MAIL_STORE") == "1");   // adapt-mail HOOK` |
| H4 | Program.cs | `case "store-sync" or "store-op":` | before | `case "mail-op": Emit(mailHost is not null ? mailHost.Handle(m) : new { type = "mail-result", ctx = (long?)m["ctx"] ?? 0, op = (string?)m["op"] ?? "", accepted = false, reason = "mail-disabled" }); break;   // adapt-mail HOOK` |
| H5 | Program.cs (inside the `dutyHost.CofferGrant` lambda) | `Console.WriteLine($"DUTY coffer item {item} -> inventory lane` | after | `if (!ok && reason == "bag-full" && mailHost is not null && Environment.GetEnvironmentVariable("OF_ADAPT_MAIL_COMPANION") == "1" && dutyHost?.Active is { } mailDs) Emit(mailHost.CofferOverflow(mailDs.Duty.Cfc, mailDs.Duty.Name, key + "@" + DateTimeOffset.UtcNow.ToUnixTimeMilliseconds(), item));   // adapt-mail HOOK (instance ids restart per session: the time keeps the persisted key unique)` |

Optional, for other lanes. These are not wired here, and the owning lane decides:

- Quest reward that is refused because the bag is full: `Emit(mailHost.Deliver(new MailDelivery("quest", "quest/" + questId + "/" + rewardKey, MailCategory.Reward, items, gil, "", RunService.MailRewardHeader, new MailTextRef("Quest", questId, "Name", tcQuestName))));`
- Market proceeds (adapt-market): `Emit(mailHost.Deliver(new MailDelivery("market", saleKey, MailCategory.Reward, [], proceedsGil, "", RunService.MailRewardHeader, itemNameRef)));`

## Front side (Python, work/original-client-run/bridge_front.py)

| # | Anchor (unique) | Insert | Line |
|---|---|---|---|
| B1 | `import weather_front as wf` | after | `import adapt_mail as amf          # adapt-mail HOOK (work/e27/lanes/adapt-mail): every use is behind OF_ADAPT_MAIL* (default off)` |
| B2 | `if stf is not None and self._store_client(op, p):` (in on_client_ipc) | before | `if amf.on_client_packet(self, op, p): return   # adapt-mail HOOK (OF_ADAPT_MAIL + OF_ADAPT_MAIL_352 for 352)` |
| B3 | `if stf is not None and self._store_on() and text.split()[:1] == ['store']:` | before | ``if amf.on_chat(self, ch[1]): return   # adapt-mail HOOK (`mail ...` chat, OF_ADAPT_MAIL=1)`` |
| B4 | `def r_status_off_result(self, m):` | before | `def r_mail_result(self, m): amf.on_result(self, m)   # adapt-mail HOOK` |

When every switch is off:

- B2 and B3 return False and change nothing. 352 still goes to the store claim.
- B4 is only called when the rules send `mail-result`, and they send it only when OF_ADAPT_MAIL=1, or as the `mail-disabled` reply to a `mail-op`. The front sends `mail-op` only when OF_ADAPT_MAIL=1.

## Tests after integration

- `dotnet build tests/Reimagined.AdaptMail.Checks` and run the dll from the repo root. Expected: 11/11. Saves go to REIMAGINED_MAIL_TMP, or to %TEMP%/reimagined-adapt-mail by default.
- `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/original-client-run/test_adapt_mail.py`. Expected: 12 tests OK.
- To regenerate the fixture: run the checks dll with `REIMAGINED_MAIL_DUMP=work/original-client-run/fixtures/adapt-mail-replay.json`.
- Recommended: rerun `tests/Reimagined.Store.Checks`, because H1 touches the same Career class. With H1 applied it gave 23/23 in scratch.

## FINAL additions (2026-12-12, HEAD f61df076)
- **Patch.** Apply `FINAL/adapt-mail.patch`, which replaces the lane-root patch. It has the same 9 new files and includes the REVIEW fixes M1–M3.
- **Hook appliers.** `FINAL/apply_hooks_host.py` and `FINAL/apply_hooks_bridge.py` are copies of the lane scripts. Every anchor was re-checked: it occurs exactly once at HEAD and once in the working tree.
- **H1 is mandatory and goes in the same commit.** Without it, the Runs build fails.
- **Shared anchors with other lanes.** Each hook inserts one line next to its anchor and never duplicates the anchor text, so the appliers can run in any order. Re-run each applier against the merged tree.
  - adapt-market, c5-sys-chocobo-companion, wire-crafting and wire-gathering use `private StoreHost? storeHost;`.
  - wire-crafting and wire-repair-materia use `inventory = new InventoryHost(...)`.
  - adapt-market uses `public ClientStoreState? ClientStore`.
  - c5-sys-weather-time and wire-crafting use `import weather_front as wf`.
  - adapt-market uses `text.split()[:1] == ['store']`.
- **Switch values.** The switch values are exactly `1`, on both the front and the rules side (M1).
  - `OF_ADAPT_MAIL_352` takes over client 352 only when `OF_STORE_MAIL` is off, or when `OF_ADAPT_MAIL_STORE=1` (M2).
- **Callers of `MailHost.Deliver` (quest, market and other lanes).**
  - Pass `RunService.MailSystemHeader` (Addon 1809) for system letters, and `MailRewardHeader` (Addon 1808) for reward letters.
  - Use event keys that never repeat. Only the newest 1024 keys are remembered for de-duplication.
