# Review doh-BTN
Verdict: integrate-after-fix (minor).
- git apply --check OK; 18 new files only (13 quest json, register.json, crosscheck, tools/tests under e27-doh-BTN); registerNow false everywhere; nothing reads them.
- 13 quest names + NPC 弗弗茶 verified verbatim in data/story/quests; item names (乳膠 etc.) are not in data/story, taken from sheets by the builder, not re-checked here.
- Fix: _sheets.py hardcodes D:/Download/FINAL FANTASY XIV TC paths (read-only install, no user name); make them env/arg-overridable. check_btn.py uses subprocess only to run the builder locally (no network).
- Hand-over counts are text-parsed (not from the sheet column); STATUS honestly says check_btn ran only in a scratch repo, no .NET/play.
