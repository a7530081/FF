# REVIEW c5-sys-emotes
Verdict: integrate (optional nit fix).
- git apply --check OK; 6 new files, all under data/original-client/e27-sys-emotes/ and work/original-client-run/e27_emotes_*; nothing existing touched.
- Inert: OF_E27_EMOTES default off, gate raises when off, no host/hook until HOOKS.md applied (log line only). No sockets/subprocess; no private data.
- Spot-check: 14 entries (11,12,59,180 + 10 random) match Emote sheet name/timeline0/unlockLink/hasCancel; all 278 names and unlockLinks equal the sheet.
- No second rule set (explicitly defers to QuestRules.Emote); no multi-human; test asserts 10 checks; STATUS honest (INFERRED/OPEN labelled).
- Nit: test hardcodes fallback D:/Download/FINAL FANTASY XIV TC/... path (read-only source, and b.EXD does not exist, so the re-derive guard always uses that default); prefer a relative/env lookup.
