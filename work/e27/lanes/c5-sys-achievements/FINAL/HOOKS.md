# c5-sys-achievements hooks (all optional; the book is default-off)
No existing file is edited by the patch. To wire it later, the integrator adds, in the front/host layer that owns the player's save:
1. Load once per character: `book = AchievementBook.from_json(table, saved, enabled=FLAG)` (or `AchievementBook(table, enabled=FLAG)` when no save), `table = e27_achievements_rules.load_table()`. FLAG must default False.
2. Feed events (each needs a unique eventId, e.g. the field kill rewardKey digest StoryQuestHost.OnKill already builds at src/Reimagined.Server/StoryQuestHost.cs:82-85):
   - kill: `book.apply({"eventId": id, "kind": "kill"})`
   - quest completion: `book.apply({"eventId": id, "kind": "quest-complete", "quest": questId})`
   - class/job level change: `book.apply({"eventId": id, "kind": "classjob-level", "classJob": row, "level": n})`
   - duty clear: `book.apply({"eventId": id, "kind": "duty-clear", "instanceContent": row})`
3. Persist `book.to_json()` with the character save.
4. Offline test: add `python -I -B -X utf8 work/original-client-run/e27_achievements_check.py` to the offline test list.
No client-facing hook is given: no docs/original-client-*-packets.md describes an achievement list/progress/title packet (OPEN, see STATUS.md).
