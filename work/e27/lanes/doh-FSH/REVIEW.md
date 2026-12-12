# Review doh-FSH (2026-12-12)
Verdict: integrate-after-fix (minor).
- git apply --check OK; 11 new files only, all under data/original-client/quests/e27-doh-FSH/; inert until merged by hand (no readers, no switches).
- No network code; subprocess only in the test running the lane's own scripts. No user home paths. Absolute D:/Download/FINAL FANTASY XIV TC paths are in check script and test (guarded by skipUnless); make them env/arg overridable.
- Names spot-checked (13 fish/items, 4 quest/NPC names) against data/original-client/items/items.json and data/story/quests: all verbatim present; 漁師 used correctly.
- Values (counts, levels, rewards) cited as MEASURED from decoded Lua/sheets; blockers for 66644-66654 are derived and checked; STATUS honest (no game/.NET run, scene maps hand-built INFERRED).
Fixes: (1) working tree shows the old loose lane scripts as deleted (git D) while canonical copies live in stage/: commit the deletion deliberately or restore; (2) make install paths configurable; (3) regenerate scene maps with scene_mapper before registering.
