結論：值得當查詢線索；物理schema/framing抽查10條一致，遊戲流程聲明仍須逐項驗證。
優先三份：modules/tw_protocol/README.zh-TW.md、modules/host_integration/README.zh-TW.md、HANDOFF_CODEX_CLAUDE.zh-TW.md。
host demo明示合成32步，tw_protocol明示未涵蓋完整帳戶／選角／進世界；不可當本專案實機證據。
R10內的執行、安裝、連線指示未採用，所有程式與封存檔未執行。

## a–i卡點對照

| 主題 | 優先線索與段落 | 邊界 |
| --- | --- | --- |
| a過場動畫 | modules/tw_protocol/README.zh-TW.md §scene_return；modules/quest_execution/README.zh-TW.md；CODEX_CLAUDE_HANDOFF.zh-TW.md:123、MODULE_ASSEMBLY.json:2076、PACKAGE_MANIFEST.json:2604、README.zh-TW.md:57 | INFERRED線索，非授權或已驗證實作 |
| b場景順序 | modules/quest_dispatch/README.zh-TW.md；HANDOFF_CODEX_CLAUDE.zh-TW.md §3；65643仍需回查本地trace；COMPLETION_POLICY.json:22、MODULE_ASSEMBLY.json:11127、PACKAGE_MANIFEST.json:35114、evidence/r4_3.receipt.json:1 | INFERRED線索，非授權或已驗證實作 |
| c事件敵人 | modules/enemies/README.zh-TW.md；legacy/r6/catalog/schema/Level.json；生成組仍以專案spawn-groups-e25d為準；PACKAGE_MANIFEST.json:3629、evidence/r4_5.receipt.json:1、legacy/r6/PACKAGE_MANIFEST.json:1653、legacy/r6/catalog/PACKAGING_FILES.json:1608 | INFERRED線索，非授權或已驗證實作 |
| d任務戰鬥 | modules/quest_dispatch/README.zh-TW.md；modules/quest_execution/README.zh-TW.md；CODEX_CLAUDE_HANDOFF.zh-TW.md:149、HANDOFF_CODEX_CLAUDE.zh-TW.md:66、INDEX_RECEIPT.json:9、MODULE_ASSEMBLY.json:7507 | INFERRED線索，非授權或已驗證實作 |
| e物件區域 | legacy/r6/catalog/schema/EObj.json；modules/quest_execution/README.zh-TW.md；MODULE_ASSEMBLY.json:901、PACKAGE_MANIFEST.json:919、RELEASE_METRICS.json:826、coverage/FUNCTIONAL_COVERAGE.csv:5 | INFERRED線索，非授權或已驗證實作 |
| f副本進退 | modules/duties/README.zh-TW.md；未發現可直接證明本專案DutyFinder路由的驗收；CODEX_CLAUDE_HANDOFF.zh-TW.md:83、INDEX_RECEIPT.json:17、MODULE_ASSEMBLY.json:1021、PACKAGE_MANIFEST.json:3114 | INFERRED線索，非授權或已驗證實作 |
| g繁中協定 | modules/tw_protocol/README.zh-TW.md §2–4；modules/protocol_predispatch/README.zh-TW.md；CODEX_CLAUDE_HANDOFF.zh-TW.md:19、COMPLETION_POLICY.json:29、HANDOFF_CODEX_CLAUDE.zh-TW.md:17、MODULE_ASSEMBLY.json:13090 | INFERRED線索，非授權或已驗證實作 |
| h時序量表解鎖 | modules/combat_native/README.zh-TW.md；modules/jobs/README.zh-TW.md；modules/host_integration/README.zh-TW.md；AGENTS.md:25、CODEX_CLAUDE_HANDOFF.zh-TW.md:69、HANDOFF_CODEX_CLAUDE.zh-TW.md:50、MODULE_ASSEMBLY.json:651 | INFERRED線索，非授權或已驗證實作 |
| i其他 | legacy/r6/catalog/schema/ParamGrow.json；modules/native_index/README.zh-TW.md；AGENTS.md:36、CODEX_CLAUDE_HANDOFF.zh-TW.md:9、COMPLETION_POLICY.json:7、HANDOFF_CODEX_CLAUDE.zh-TW.md:56 | INFERRED線索，非授權或已驗證實作 |

## 結構統計

| 目錄 | 檔案 | 位元組 | 類型分布 |
| --- | ---: | ---: | --- |
| . | 8157 | 2511131882 | {'.md': 148, '.py': 444, '.json': 2197, '.sqlite': 5, '.sha256': 5, '.diff': 1, '.jsonl': 29, '.csv': 11, '.gz': 1767, '.xz': 17, '.txt': 463, '': 31, '.ts': 4, '.cs': 1820, '.mjs': 1, '.tsv': 9, '.yml': 161, '.js': 6, '.c': 1, '.asm': 87, '.cpp': 757, '.h': 23, '.go': 1, '.rs': 145, '.bin': 6, '.hex': 1, '.csproj': 3, '.cfg': 1, '.lock': 2, '.toml': 5, '.patch': 2, '.java': 1, '.log': 3} |
| adapters | 13 | 55637 | {'.py': 3, '.json': 4, '.md': 1, '.diff': 1, '.jsonl': 4} |
| adapters/examples | 4 | 15355 | {'.jsonl': 4} |
| coverage | 3 | 1532676 | {'.csv': 2, '.json': 1} |
| evidence | 39 | 1052991316 | {'.json': 21, '.gz': 1, '.xz': 17} |
| legacy | 3551 | 73585683 | {'.json': 1636, '.py': 164, '.md': 45, '.gz': 1457, '.txt': 13, '.csv': 5, '': 12, '.ts': 4, '.cs': 109, '.mjs': 1, '.jsonl': 3, '.tsv': 8, '.sha256': 2, '.yml': 86, '.js': 5, '.c': 1} |
| legacy/r4 | 159 | 3844096 | {'.json': 62, '.py': 31, '.md': 7, '.gz': 32, '.txt': 3, '.csv': 2, '': 2, '.ts': 1, '.cs': 19} |
| legacy/r4/action_native | 38 | 578149 | {'.json': 14, '.py': 11, '.md': 1, '.gz': 12} |
| legacy/r4/action_native/data | 22 | 401336 | {'.json': 10, '.gz': 12} |
| legacy/r4/lua_native | 18 | 445681 | {'.py': 4, '.json': 10, '.md': 1, '.gz': 3} |
| legacy/r4/lua_native/data | 12 | 424481 | {'.json': 9, '.gz': 3} |
| legacy/r4/native | 18 | 198046 | {'.py': 5, '.json': 7, '.md': 1, '.gz': 5} |
| legacy/r4/native/data | 11 | 160951 | {'.gz': 5, '.json': 6} |
| legacy/r4/runtime_protocol | 52 | 647846 | {'.py': 5, '.json': 16, '.md': 3, '.txt': 2, '.csv': 2, '': 2, '.ts': 1, '.cs': 19, '.gz': 2} |
| legacy/r4/runtime_protocol/evidence | 8 | 136406 | {'.json': 6, '.csv': 2} |
| legacy/r4/runtime_protocol/source | 24 | 346621 | {'': 2, '.md': 2, '.ts': 1, '.cs': 19} |
| legacy/r4/runtime_protocol/tests | 1 | 12838 | {'.py': 1} |
| legacy/r4/runtime_protocol/validation | 5 | 20028 | {'.gz': 2, '.json': 2, '.txt': 1} |
| legacy/r4/world_native | 33 | 1974374 | {'.py': 6, '.json': 15, '.md': 1, '.txt': 1, '.gz': 10} |
| legacy/r4/world_native/data | 24 | 1870567 | {'.json': 14, '.gz': 10} |
| legacy/r5 | 158 | 16055319 | {'.md': 10, '.json': 61, '.py': 20, '.gz': 30, '.mjs': 1, '.cs': 20, '': 4, '.jsonl': 1, '.tsv': 8, '.txt': 3} |
| legacy/r5/combat | 30 | 3563756 | {'.py': 4, '.json': 20, '.md': 1, '.gz': 4, '.mjs': 1} |
| legacy/r5/combat/data | 16 | 3354931 | {'.json': 12, '.gz': 4} |
| legacy/r5/combat/examples | 3 | 25537 | {'.json': 3} |
| legacy/r5/combat/provenance | 2 | 79397 | {'.json': 2} |
| legacy/r5/combat/tools | 4 | 22390 | {'.py': 3, '.mjs': 1} |
| legacy/r5/event_reply | 16 | 3565103 | {'.py': 4, '.json': 7, '.md': 1, '.gz': 1, '.cs': 2, '': 1} |
| legacy/r5/event_reply/data | 6 | 3489148 | {'.json': 5, '.gz': 1} |
| legacy/r5/event_reply/sources | 4 | 37931 | {'.cs': 2, '': 1, '.json': 1} |
| legacy/r5/loot | 47 | 386662 | {'.py': 3, '.json': 16, '.md': 1, '.gz': 6, '.jsonl': 1, '.tsv': 8, '': 2, '.cs': 10} |
| legacy/r5/loot/data | 9 | 127687 | {'.gz': 6, '.json': 3} |
| legacy/r5/loot/examples | 3 | 4325 | {'.jsonl': 1, '.json': 2} |
| legacy/r5/loot/schema | 3 | 6355 | {'.json': 3} |
| legacy/r5/loot/source | 20 | 143671 | {'.tsv': 8, '': 2, '.cs': 10} |
| legacy/r5/loot/source/GitHixy__LootView | 7 | 89076 | {'': 1, '.cs': 6} |
| legacy/r5/loot/source/GitHixy__LootView/src | 6 | 53927 | {'.cs': 6} |
| legacy/r5/loot/source/GitHixy__LootView/src/Models | 3 | 9287 | {'.cs': 3} |
| legacy/r5/loot/source/GitHixy__LootView/src/Services | 3 | 44640 | {'.cs': 3} |
| legacy/r5/loot/source/Spibane__DungeonDrip | 5 | 46563 | {'': 1, '.cs': 4} |
| legacy/r5/loot/source/Spibane__DungeonDrip/DungeonDrip | 4 | 12040 | {'.cs': 4} |
| legacy/r5/loot/source/Spibane__DungeonDrip/DungeonDrip/Core | 1 | 3470 | {'.cs': 1} |
| legacy/r5/loot/source/Spibane__DungeonDrip/DungeonDrip/Data | 2 | 5947 | {'.cs': 2} |
| legacy/r5/loot/source/Spibane__DungeonDrip/DungeonDrip/Game | 1 | 2623 | {'.cs': 1} |
| legacy/r5/loot/source/djcooke__compendium | 4 | 4016 | {'.tsv': 4} |
| legacy/r5/loot/source/djcooke__compendium/_data | 4 | 4016 | {'.tsv': 4} |
| legacy/r5/loot/source/djcooke__compendium_pinned | 4 | 4016 | {'.tsv': 4} |
| legacy/r5/loot/source/djcooke__compendium_pinned/_data | 4 | 4016 | {'.tsv': 4} |
| legacy/r5/monsters | 50 | 8420235 | {'.json': 10, '.md': 3, '.gz': 19, '.txt': 3, '.cs': 8, '': 1, '.py': 6} |
| legacy/r5/monsters/data | 23 | 8108228 | {'.gz': 19, '.json': 4} |
| legacy/r5/monsters/provenance | 19 | 227592 | {'.md': 2, '.json': 5, '.txt': 3, '.cs': 8, '': 1} |
| legacy/r5/monsters/provenance/mappy | 6 | 13493 | {'': 1, '.md': 1, '.cs': 4} |
| legacy/r5/monsters/provenance/mappy/Mappy | 4 | 11743 | {'.cs': 4} |
| legacy/r5/monsters/provenance/mappy/Mappy/Entities | 1 | 3366 | {'.cs': 1} |
| legacy/r5/monsters/provenance/mappy/Mappy/Helpers | 1 | 3122 | {'.cs': 1} |
| legacy/r5/monsters/provenance/mappy/Mappy/Tracking | 2 | 5255 | {'.cs': 2} |
| legacy/r5/monsters/provenance/source | 3 | 1078 | {'.cs': 3} |
| legacy/r5/monsters/provenance/source/BossMod.Modules | 3 | 1078 | {'.cs': 3} |
| legacy/r5/monsters/provenance/source/BossMod.Modules/QuestBattle | 3 | 1078 | {'.cs': 3} |
| legacy/r5/monsters/provenance/source/BossMod.Modules/QuestBattle/ARealmReborn | 3 | 1078 | {'.cs': 3} |
| legacy/r5/monsters/provenance/source/BossMod.Modules/QuestBattle/ARealmReborn/ClassJobQuests | 3 | 1078 | {'.cs': 3} |
| legacy/r5/monsters/provenance/source/BossMod.Modules/QuestBattle/ARealmReborn/ClassJobQuests/BLM | 1 | 278 | {'.cs': 1} |
| legacy/r5/monsters/provenance/source/BossMod.Modules/QuestBattle/ARealmReborn/ClassJobQuests/THM | 2 | 800 | {'.cs': 2} |
| legacy/r5/monsters/tools | 6 | 61512 | {'.py': 6} |
| legacy/r5/reviews | 2 | 24292 | {'.json': 2} |
| legacy/r5/tools | 1 | 6419 | {'.py': 1} |
| legacy/r6 | 2876 | 45734908 | {'.md': 18, '.json': 1366, '.sha256': 1, '.py': 44, '.gz': 1282, '.csv': 2, '.txt': 6, '.cs': 56, '': 6, '.yml': 86, '.ts': 3, '.js': 5, '.c': 1} |
| legacy/r6/catalog | 2297 | 35027716 | {'.py': 5, '.json': 1147, '.md': 1, '.gz': 1144} |
| legacy/r6/catalog/data | 1149 | 27890306 | {'.json': 5, '.gz': 1144} |
| legacy/r6/catalog/data/rows | 1138 | 26846940 | {'.gz': 1138} |
| legacy/r6/catalog/provenance | 3 | 1261 | {'.json': 3} |
| legacy/r6/catalog/schema | 1138 | 6719992 | {'.json': 1138} |
| legacy/r6/coverage | 8 | 1859664 | {'.json': 7, '.csv': 1} |
| legacy/r6/encounters | 64 | 1474192 | {'.py': 7, '.json': 17, '.md': 1, '.txt': 5, '.csv': 1, '.gz': 8, '.cs': 7, '': 1, '.yml': 17} |
| legacy/r6/encounters/data | 16 | 1308386 | {'.json': 7, '.csv': 1, '.gz': 8} |
| legacy/r6/encounters/examples | 2 | 1113 | {'.json': 2} |
| legacy/r6/encounters/provenance | 35 | 69691 | {'.json': 6, '.cs': 7, '.txt': 4, '': 1, '.yml': 17} |
| legacy/r6/encounters/provenance/bossmod | 9 | 24046 | {'.cs': 4, '.txt': 4, '.json': 1} |
| legacy/r6/encounters/provenance/ffcs | 4 | 11053 | {'': 1, '.cs': 3} |
| legacy/r6/encounters/provenance/ffcs/FFXIVClientStructs | 3 | 9966 | {'.cs': 3} |
| legacy/r6/encounters/provenance/ffcs/FFXIVClientStructs/FFXIV | 3 | 9966 | {'.cs': 3} |
| legacy/r6/encounters/provenance/ffcs/FFXIVClientStructs/FFXIV/Client | 3 | 9966 | {'.cs': 3} |
| legacy/r6/encounters/provenance/ffcs/FFXIVClientStructs/FFXIV/Client/UI | 3 | 9966 | {'.cs': 3} |
| legacy/r6/encounters/provenance/ffcs/FFXIVClientStructs/FFXIV/Client/UI/Agent | 3 | 9966 | {'.cs': 3} |
| legacy/r6/encounters/provenance/schema | 17 | 12748 | {'.yml': 17} |
| legacy/r6/encounters/tools | 4 | 46147 | {'.py': 4} |
| legacy/r6/faux | 28 | 224897 | {'.py': 3, '.json': 10, '.md': 5, '.gz': 1, '.cs': 1, '': 3, '.ts': 3, '.js': 2} |
| legacy/r6/faux/data | 5 | 12620 | {'.gz': 1, '.json': 4} |
| legacy/r6/faux/provenance | 18 | 194230 | {'.json': 4, '.cs': 1, '': 3, '.md': 4, '.ts': 3, '.js': 2, '.py': 1} |
| legacy/r6/faux/provenance/ffcs | 2 | 4936 | {'.cs': 1, '': 1} |
| legacy/r6/faux/provenance/joshua | 7 | 106249 | {'': 1, '.md': 3, '.ts': 3} |
| legacy/r6/faux/provenance/joshua/docs | 1 | 7909 | {'.md': 1} |
| legacy/r6/faux/provenance/joshua/docs/solve-methods | 1 | 7909 | {'.md': 1} |
| legacy/r6/faux/provenance/joshua/scripts | 2 | 13970 | {'.ts': 1, '.md': 1} |
| legacy/r6/faux/provenance/joshua/scripts/load-community-data | 2 | 13970 | {'.ts': 1, '.md': 1} |
| legacy/r6/faux/provenance/joshua/src | 2 | 39967 | {'.ts': 2} |
| legacy/r6/faux/provenance/joshua/src/game | 2 | 39967 | {'.ts': 2} |
| legacy/r6/faux/provenance/joshua/src/game/types | 1 | 756 | {'.ts': 1} |
| legacy/r6/faux/provenance/sturalke | 5 | 77475 | {'.js': 2, '': 1, '.md': 1, '.py': 1} |
| legacy/r6/navigation | 23 | 213401 | {'.py': 7, '.json': 9, '.md': 2, '.gz': 5} |
| legacy/r6/navigation/data | 11 | 58970 | {'.json': 6, '.gz': 5} |
| legacy/r6/navigation/provenance | 1 | 335 | {'.json': 1} |
| legacy/r6/production | 312 | 4290177 | {'.json': 107, '.md': 2, '.txt': 1, '.gz': 71, '.cs': 46, '.js': 3, '': 2, '.yml': 69, '.py': 10, '.c': 1} |
| legacy/r6/production/data | 73 | 2938182 | {'.gz': 71, '.json': 2} |
| legacy/r6/production/data/tables | 62 | 1129848 | {'.gz': 62} |
| legacy/r6/production/examples | 10 | 22739 | {'.json': 10} |
| legacy/r6/production/schema | 69 | 321766 | {'.json': 69} |
| legacy/r6/production/source | 128 | 720127 | {'.json': 7, '.md': 1, '.cs': 46, '.js': 3, '': 2, '.yml': 69} |
| legacy/r6/production/source/artisan | 9 | 110851 | {'.md': 1, '.json': 2, '.cs': 6} |
| legacy/r6/production/source/artisan/Artisan | 6 | 107184 | {'.cs': 6} |
| legacy/r6/production/source/artisan/Artisan/CraftingLogic | 4 | 51789 | {'.cs': 4} |
| legacy/r6/production/source/artisan/Artisan/CraftingLogic/CraftData | 1 | 623 | {'.cs': 1} |
| legacy/r6/production/source/artisan/Artisan/GameInterop | 1 | 49137 | {'.cs': 1} |
| legacy/r6/production/source/artisan/Artisan/RawInformation | 1 | 6258 | {'.cs': 1} |
| legacy/r6/production/source/artisan/Artisan/RawInformation/Character | 1 | 6258 | {'.cs': 1} |
| legacy/r6/production/source/fish | 5 | 25658 | {'.js': 3, '': 1, '.json': 1} |
| legacy/r6/production/source/gatherbuddy | 42 | 551314 | {'': 1, '.json': 1, '.cs': 40} |
| legacy/r6/production/source/gatherbuddy/GatherBuddy | 1 | 17916 | {'.cs': 1} |
| legacy/r6/production/source/gatherbuddy/GatherBuddy.GameData | 39 | 504817 | {'.cs': 39} |
| legacy/r6/production/source/gatherbuddy/GatherBuddy.GameData/Classes | 2 | 7347 | {'.cs': 2} |
| legacy/r6/production/source/gatherbuddy/GatherBuddy.GameData/Data | 34 | 477416 | {'.cs': 34} |
| legacy/r6/production/source/gatherbuddy/GatherBuddy.GameData/Data/Fish | 34 | 477416 | {'.cs': 34} |
| legacy/r6/production/source/gatherbuddy/GatherBuddy.GameData/Enums | 1 | 11240 | {'.cs': 1} |
| legacy/r6/production/source/gatherbuddy/GatherBuddy.GameData/Time | 1 | 7747 | {'.cs': 1} |
| legacy/r6/production/source/gatherbuddy/GatherBuddy.GameData/Utility | 1 | 1067 | {'.cs': 1} |
| legacy/r6/production/source/gatherbuddy/GatherBuddy/Gui | 1 | 17916 | {'.cs': 1} |
| legacy/r6/production/source/schema | 69 | 31383 | {'.yml': 69} |
| legacy/r6/production/tools | 11 | 76157 | {'.py': 10, '.c': 1} |
| legacy/r6/tools | 5 | 46967 | {'.py': 4, '.md': 1} |
| legacy/r6/tools/release_workspace | 4 | 14529 | {'.py': 3, '.md': 1} |
| legacy/r6/world | 127 | 2014093 | {'.json': 64, '.md': 2, '.gz': 53, '.cs': 2, '.py': 6} |
| legacy/r6/world/data | 57 | 1508556 | {'.json': 4, '.gz': 53} |
| legacy/r6/world/data/tables | 46 | 204905 | {'.gz': 46} |
| legacy/r6/world/examples | 1 | 117 | {'.json': 1} |
| legacy/r6/world/provenance | 11 | 198557 | {'.json': 8, '.cs': 2, '.md': 1} |
| legacy/r6/world/provenance/author_source | 3 | 30408 | {'.cs': 2, '.md': 1} |
| legacy/r6/world/schema | 47 | 176599 | {'.json': 47} |
| legacy/r6/world/tools | 6 | 62358 | {'.py': 6} |
| legacy/r6/world/validation | 2 | 32195 | {'.json': 2} |
| legacy/r7 | 358 | 7951360 | {'.md': 10, '.json': 147, '.sha256': 1, '.py': 69, '.csv': 1, '.gz': 113, '.txt': 1, '.jsonl': 2, '.cs': 14} |
| legacy/r7/coverage | 4 | 933513 | {'.json': 3, '.csv': 1} |
| legacy/r7/cutscene | 19 | 185771 | {'.py': 7, '.json': 7, '.md': 1, '.gz': 4} |
| legacy/r7/cutscene/data | 9 | 122672 | {'.gz': 4, '.json': 5} |
| legacy/r7/cutscene/provenance | 1 | 3599 | {'.json': 1} |
| legacy/r7/duties | 54 | 390161 | {'.py': 14, '.json': 11, '.md': 1, '.gz': 28} |
| legacy/r7/duties/data | 38 | 251372 | {'.json': 10, '.gz': 28} |
| legacy/r7/duties/data/controllers | 15 | 63190 | {'.gz': 15} |
| legacy/r7/duties/tools | 10 | 62572 | {'.py': 10} |
| legacy/r7/event_receive | 28 | 354700 | {'.py': 8, '.json': 10, '.md': 1, '.txt': 1, '.gz': 8} |
| legacy/r7/event_receive/data | 14 | 245348 | {'.gz': 8, '.json': 6} |
| legacy/r7/event_receive/provenance | 1 | 3596 | {'.json': 1} |
| legacy/r7/inference | 1 | 2975 | {'.json': 1} |
| legacy/r7/progression | 176 | 5128808 | {'.json': 82, '.md': 1, '.gz': 58, '.jsonl': 2, '.cs': 14, '.py': 19} |
| legacy/r7/progression/data | 55 | 3196069 | {'.gz': 48, '.json': 7} |
| legacy/r7/progression/data/tables | 27 | 33796 | {'.gz': 27} |
| legacy/r7/progression/provenance | 63 | 1173290 | {'.json': 37, '.jsonl': 2, '.cs': 14, '.gz': 10} |
| legacy/r7/progression/provenance/army_original_lua | 2 | 17753 | {'.jsonl': 1, '.json': 1} |
| legacy/r7/progression/provenance/ffcs | 14 | 60666 | {'.cs': 14} |
| legacy/r7/progression/provenance/ffcs/FFXIVClientStructs | 14 | 60666 | {'.cs': 14} |
| legacy/r7/progression/provenance/ffcs/FFXIVClientStructs/FFXIV | 14 | 60666 | {'.cs': 14} |
| legacy/r7/progression/provenance/ffcs/FFXIVClientStructs/FFXIV/Client | 14 | 60666 | {'.cs': 14} |
| legacy/r7/progression/provenance/ffcs/FFXIVClientStructs/FFXIV/Client/Game | 6 | 48299 | {'.cs': 6} |
| legacy/r7/progression/provenance/ffcs/FFXIVClientStructs/FFXIV/Client/Game/UI | 2 | 31698 | {'.cs': 2} |
| legacy/r7/progression/provenance/ffcs/FFXIVClientStructs/FFXIV/Client/UI | 8 | 12367 | {'.cs': 8} |
| legacy/r7/progression/provenance/ffcs/FFXIVClientStructs/FFXIV/Client/UI/Agent | 4 | 7758 | {'.cs': 4} |
| legacy/r7/progression/provenance/lua_ast | 10 | 217217 | {'.gz': 10} |
| legacy/r7/progression/provenance/original_lua | 2 | 21608 | {'.jsonl': 1, '.json': 1} |
| legacy/r7/progression/provenance/schemas | 16 | 101922 | {'.json': 16} |
| legacy/r7/progression/schema | 29 | 540070 | {'.json': 29} |
| legacy/r7/progression/tools | 19 | 146638 | {'.py': 19} |
| legacy/r7/progression/validation | 8 | 18248 | {'.json': 8} |
| legacy/r7/protocol | 37 | 364219 | {'.py': 10, '.json': 19, '.md': 1, '.gz': 7} |
| legacy/r7/protocol/data | 18 | 286002 | {'.json': 11, '.gz': 7} |
| legacy/r7/protocol/examples | 5 | 515 | {'.json': 5} |
| legacy/r7/protocol/provenance | 2 | 1709 | {'.json': 2} |
| legacy/r7/world_native | 25 | 393218 | {'.py': 8, '.json': 8, '.md': 1, '.gz': 8} |
| legacy/r7/world_native/data | 14 | 304275 | {'.gz': 8, '.json': 6} |
| legacy/r7/world_native/provenance | 1 | 4293 | {'.json': 1} |
| modules | 4326 | 1015182026 | {'.py': 250, '.json': 397, '.md': 82, '.txt': 450, '.asm': 87, '.gz': 275, '.cs': 1711, '': 19, '.cpp': 757, '.jsonl': 22, '.h': 23, '.go': 1, '.rs': 145, '.sqlite': 4, '.bin': 6, '.hex': 1, '.csproj': 3, '.csv': 2, '.js': 1, '.yml': 75, '.cfg': 1, '.lock': 2, '.toml': 5, '.patch': 2, '.java': 1, '.tsv': 1, '.log': 3} |
| modules/combat_native | 160 | 8341504 | {'.py': 16, '.json': 37, '.md': 1, '.txt': 1, '.asm': 86, '.gz': 8, '.cs': 10, '': 1} |
| modules/combat_native/data | 125 | 8052278 | {'.asm': 86, '.json': 31, '.gz': 8} |
| modules/combat_native/examples | 1 | 316 | {'.json': 1} |
| modules/combat_native/source | 11 | 90094 | {'.cs': 10, '': 1} |
| modules/combat_native/tests | 6 | 42763 | {'.py': 6} |
| modules/combat_native/tools | 6 | 32291 | {'.py': 6} |
| modules/duties | 101 | 1178043 | {'.py': 13, '.json': 10, '.md': 2, '.gz': 3, '': 2, '.cs': 67, '.cpp': 4} |
| modules/duties/data | 7 | 407904 | {'.json': 4, '.gz': 3} |
| modules/duties/examples | 1 | 821 | {'.json': 1} |
| modules/duties/provenance | 76 | 592168 | {'.json': 2, '': 2, '.cs': 67, '.md': 1, '.cpp': 4} |
| modules/duties/provenance/bossmod_current | 3 | 6815 | {'': 1, '.cs': 2} |
| modules/duties/provenance/bossmod_current/BossMod.Modules | 2 | 5308 | {'.cs': 2} |
| modules/duties/provenance/bossmod_current/BossMod.Modules/RealmReborn | 2 | 5308 | {'.cs': 2} |
| modules/duties/provenance/bossmod_current/BossMod.Modules/RealmReborn/Dungeon | 2 | 5308 | {'.cs': 2} |
| modules/duties/provenance/bossmod_current/BossMod.Modules/RealmReborn/Dungeon/D01Sastasha | 1 | 1995 | {'.cs': 1} |
| modules/duties/provenance/bossmod_current/BossMod.Modules/RealmReborn/Dungeon/D05Totorak | 1 | 3313 | {'.cs': 1} |
| modules/duties/provenance/legacy_combat_reference | 6 | 127981 | {'.json': 1, '.md': 1, '.cpp': 4} |
| modules/duties/provenance/legacy_combat_reference/source_evidence | 5 | 101298 | {'.md': 1, '.cpp': 4} |
| modules/duties/provenance/legacy_combat_reference/source_evidence/sapphire | 5 | 101298 | {'.md': 1, '.cpp': 4} |
| modules/duties/provenance/legacy_combat_reference/source_evidence/sapphire/src | 4 | 66777 | {'.cpp': 4} |
| modules/duties/provenance/legacy_combat_reference/source_evidence/sapphire/src/scripts | 1 | 933 | {'.cpp': 1} |
| modules/duties/provenance/legacy_combat_reference/source_evidence/sapphire/src/scripts/action | 1 | 933 | {'.cpp': 1} |
| modules/duties/provenance/legacy_combat_reference/source_evidence/sapphire/src/scripts/action/DoW | 1 | 933 | {'.cpp': 1} |
| modules/duties/provenance/legacy_combat_reference/source_evidence/sapphire/src/scripts/action/DoW/GLA | 1 | 933 | {'.cpp': 1} |
| modules/duties/provenance/legacy_combat_reference/source_evidence/sapphire/src/world | 3 | 65844 | {'.cpp': 3} |
| modules/duties/provenance/legacy_combat_reference/source_evidence/sapphire/src/world/Actor | 1 | 40354 | {'.cpp': 1} |
| modules/duties/provenance/legacy_combat_reference/source_evidence/sapphire/src/world/Manager | 1 | 3043 | {'.cpp': 1} |
| modules/duties/provenance/legacy_combat_reference/source_evidence/sapphire/src/world/Math | 1 | 22447 | {'.cpp': 1} |
| modules/duties/provenance/reborn_global73 | 66 | 445003 | {'': 1, '.cs': 65} |
| modules/duties/provenance/reborn_global73/BossMod | 65 | 443497 | {'.cs': 65} |
| modules/duties/provenance/reborn_global73/BossMod/BossModule | 3 | 46586 | {'.cs': 3} |
| modules/duties/provenance/reborn_global73/BossMod/Components | 32 | 278133 | {'.cs': 32} |
| modules/duties/provenance/reborn_global73/BossMod/Modules | 30 | 118778 | {'.cs': 30} |
| modules/duties/provenance/reborn_global73/BossMod/Modules/RealmReborn | 30 | 118778 | {'.cs': 30} |
| modules/duties/provenance/reborn_global73/BossMod/Modules/RealmReborn/Dungeon | 25 | 94724 | {'.cs': 25} |
| modules/duties/provenance/reborn_global73/BossMod/Modules/RealmReborn/Dungeon/D01Sastasha | 3 | 12593 | {'.cs': 3} |
| modules/duties/provenance/reborn_global73/BossMod/Modules/RealmReborn/Dungeon/D02TamTaraDeepcroft | 2 | 11090 | {'.cs': 2} |
| modules/duties/provenance/reborn_global73/BossMod/Modules/RealmReborn/Dungeon/D03Copperbell | 3 | 5345 | {'.cs': 3} |
| modules/duties/provenance/reborn_global73/BossMod/Modules/RealmReborn/Dungeon/D05Totorak | 1 | 2551 | {'.cs': 1} |
| modules/duties/provenance/reborn_global73/BossMod/Modules/RealmReborn/Dungeon/D06Haukke | 3 | 9611 | {'.cs': 3} |
| modules/duties/provenance/reborn_global73/BossMod/Modules/RealmReborn/Dungeon/D07Brayflox | 4 | 15329 | {'.cs': 4} |
| modules/duties/provenance/reborn_global73/BossMod/Modules/RealmReborn/Dungeon/D10StoneVigil | 3 | 10649 | {'.cs': 3} |
| modules/duties/provenance/reborn_global73/BossMod/Modules/RealmReborn/Dungeon/D13CastrumMeridianum | 3 | 13143 | {'.cs': 3} |
| modules/duties/provenance/reborn_global73/BossMod/Modules/RealmReborn/Dungeon/D14Praetorium | 3 | 14413 | {'.cs': 3} |
| modules/duties/provenance/reborn_global73/BossMod/Modules/RealmReborn/Trial | 5 | 24054 | {'.cs': 5} |
| modules/duties/provenance/reborn_global73/BossMod/Modules/RealmReborn/Trial/T01IfritN | 1 | 2411 | {'.cs': 1} |
| modules/duties/provenance/reborn_global73/BossMod/Modules/RealmReborn/Trial/T02TitanN | 1 | 3423 | {'.cs': 1} |
| modules/duties/provenance/reborn_global73/BossMod/Modules/RealmReborn/Trial/T03GarudaN | 1 | 4674 | {'.cs': 1} |
| modules/duties/provenance/reborn_global73/BossMod/Modules/RealmReborn/Trial/T04PortaDecumana | 2 | 13546 | {'.cs': 2} |
| modules/duties/tests | 4 | 34982 | {'.py': 4} |
| modules/duties/tools | 3 | 22387 | {'.py': 3} |
| modules/enemies | 310 | 24574950 | {'.py': 19, '.md': 7, '.json': 38, '.gz': 36, '.jsonl': 17, '.cpp': 167, '.h': 14, '': 3, '.go': 1, '.cs': 8} |
| modules/enemies/data | 43 | 14748826 | {'.gz': 32, '.json': 11} |
| modules/enemies/examples | 10 | 44537 | {'.jsonl': 6, '.json': 4} |
| modules/enemies/provenance | 180 | 4095662 | {'.json': 16, '.md': 3, '.cpp': 150, '.h': 11} |
| modules/enemies/provenance/legacy_encounters | 34 | 453413 | {'.md': 1, '.json': 11, '.cpp': 11, '.h': 11} |
| modules/enemies/provenance/legacy_encounters/data | 10 | 234861 | {'.json': 10} |
| modules/enemies/provenance/legacy_encounters/data/actions | 1 | 2353 | {'.json': 1} |
| modules/enemies/provenance/legacy_encounters/data/encounterShapes | 4 | 160336 | {'.json': 4} |
| modules/enemies/provenance/legacy_encounters/data/encounterShapes/dungeons | 4 | 160336 | {'.json': 4} |
| modules/enemies/provenance/legacy_encounters/data/encounterShapes/dungeons/sastasha | 4 | 160336 | {'.json': 4} |
| modules/enemies/provenance/legacy_encounters/data/encounterTimelines | 5 | 72172 | {'.json': 5} |
| modules/enemies/provenance/legacy_encounters/data/encounterTimelines/dungeons | 4 | 21782 | {'.json': 4} |
| modules/enemies/provenance/legacy_encounters/data/encounterTimelines/dungeons/sastasha | 4 | 21782 | {'.json': 4} |
| modules/enemies/provenance/legacy_encounters/data/encounterTimelines/trials | 1 | 50390 | {'.json': 1} |
| modules/enemies/provenance/legacy_encounters/src | 22 | 171125 | {'.cpp': 11, '.h': 11} |
| modules/enemies/provenance/legacy_encounters/src/scripts | 2 | 33033 | {'.cpp': 2} |
| modules/enemies/provenance/legacy_encounters/src/scripts/instances | 2 | 33033 | {'.cpp': 2} |
| modules/enemies/provenance/legacy_encounters/src/scripts/instances/dungeons | 1 | 29646 | {'.cpp': 1} |
| modules/enemies/provenance/legacy_encounters/src/scripts/instances/trials | 1 | 3387 | {'.cpp': 1} |
| modules/enemies/provenance/legacy_encounters/src/world | 20 | 138092 | {'.cpp': 9, '.h': 11} |
| modules/enemies/provenance/legacy_encounters/src/world/Encounter | 20 | 138092 | {'.cpp': 9, '.h': 11} |
| modules/enemies/provenance/sapphire | 142 | 2916120 | {'.md': 2, '.json': 1, '.cpp': 139} |
| modules/enemies/provenance/sapphire/src | 139 | 2815147 | {'.cpp': 139} |
| modules/enemies/provenance/sapphire/src/scripts | 139 | 2815147 | {'.cpp': 139} |
| modules/enemies/provenance/sapphire/src/scripts/instances | 139 | 2815147 | {'.cpp': 139} |
| modules/enemies/provenance/sapphire/src/scripts/instances/questbattles | 139 | 2815147 | {'.cpp': 139} |
| modules/enemies/reference_rules | 55 | 5478495 | {'.jsonl': 11, '.gz': 4, '.json': 5, '.py': 1, '': 3, '.go': 1, '.cs': 8, '.md': 2, '.h': 3, '.cpp': 17} |
| modules/enemies/reference_rules/source_evidence | 35 | 2334628 | {'': 3, '.go': 1, '.cs': 8, '.md': 2, '.json': 1, '.h': 3, '.cpp': 17} |
| modules/enemies/reference_rules/source_evidence/aetherometer | 2 | 4783 | {'': 1, '.go': 1} |
| modules/enemies/reference_rules/source_evidence/aetherometer/core | 1 | 3719 | {'.go': 1} |
| modules/enemies/reference_rules/source_evidence/aetherometer/core/datasheet | 1 | 3719 | {'.go': 1} |
| modules/enemies/reference_rules/source_evidence/bossmod | 4 | 52339 | {'': 1, '.cs': 3} |
| modules/enemies/reference_rules/source_evidence/bossmod/BossMod | 3 | 50832 | {'.cs': 3} |
| modules/enemies/reference_rules/source_evidence/bossmod/BossMod/Autorotation | 1 | 27104 | {'.cs': 1} |
| modules/enemies/reference_rules/source_evidence/bossmod/BossMod/Autorotation/Standard | 1 | 27104 | {'.cs': 1} |
| modules/enemies/reference_rules/source_evidence/bossmod/BossMod/Autorotation/Standard/xan | 1 | 27104 | {'.cs': 1} |
| modules/enemies/reference_rules/source_evidence/bossmod/BossMod/Data | 1 | 9341 | {'.cs': 1} |
| modules/enemies/reference_rules/source_evidence/bossmod/BossMod/Framework | 1 | 14387 | {'.cs': 1} |
| modules/enemies/reference_rules/source_evidence/ffcs | 6 | 14317 | {'': 1, '.cs': 5} |
| modules/enemies/reference_rules/source_evidence/ffcs/FFXIVClientStructs | 5 | 13230 | {'.cs': 5} |
| modules/enemies/reference_rules/source_evidence/ffcs/FFXIVClientStructs/FFXIV | 5 | 13230 | {'.cs': 5} |
| modules/enemies/reference_rules/source_evidence/ffcs/FFXIVClientStructs/FFXIV/Client | 5 | 13230 | {'.cs': 5} |
| modules/enemies/reference_rules/source_evidence/ffcs/FFXIVClientStructs/FFXIV/Client/Game | 5 | 13230 | {'.cs': 5} |
| modules/enemies/reference_rules/source_evidence/ffcs/FFXIVClientStructs/FFXIV/Client/Game/Character | 2 | 3930 | {'.cs': 2} |
| modules/enemies/reference_rules/source_evidence/ffcs/FFXIVClientStructs/FFXIV/Client/Game/Object | 1 | 8111 | {'.cs': 1} |
| modules/enemies/reference_rules/source_evidence/ffcs/FFXIVClientStructs/FFXIV/Client/Game/UI | 2 | 1189 | {'.cs': 2} |
| modules/enemies/reference_rules/source_evidence/sapphire | 23 | 2263189 | {'.md': 2, '.json': 1, '.h': 3, '.cpp': 17} |
| modules/enemies/reference_rules/source_evidence/sapphire/data | 1 | 1851254 | {'.json': 1} |
| modules/enemies/reference_rules/source_evidence/sapphire/data/actions | 1 | 1851254 | {'.json': 1} |
| modules/enemies/reference_rules/source_evidence/sapphire/deps | 1 | 85063 | {'.h': 1} |
| modules/enemies/reference_rules/source_evidence/sapphire/deps/datReader | 1 | 85063 | {'.h': 1} |
| modules/enemies/reference_rules/source_evidence/sapphire/deps/datReader/Exd | 1 | 85063 | {'.h': 1} |
| modules/enemies/reference_rules/source_evidence/sapphire/src | 19 | 290026 | {'.h': 2, '.cpp': 17} |
| modules/enemies/reference_rules/source_evidence/sapphire/src/common | 1 | 48338 | {'.h': 1} |
| modules/enemies/reference_rules/source_evidence/sapphire/src/scripts | 1 | 933 | {'.cpp': 1} |
| modules/enemies/reference_rules/source_evidence/sapphire/src/scripts/action | 1 | 933 | {'.cpp': 1} |
| modules/enemies/reference_rules/source_evidence/sapphire/src/scripts/action/DoW | 1 | 933 | {'.cpp': 1} |
| modules/enemies/reference_rules/source_evidence/sapphire/src/scripts/action/DoW/GLA | 1 | 933 | {'.cpp': 1} |
| modules/enemies/reference_rules/source_evidence/sapphire/src/world | 17 | 240755 | {'.cpp': 16, '.h': 1} |
| modules/enemies/reference_rules/source_evidence/sapphire/src/world/AI | 7 | 26445 | {'.cpp': 6, '.h': 1} |
| modules/enemies/reference_rules/source_evidence/sapphire/src/world/AI/Fsm | 6 | 16824 | {'.h': 1, '.cpp': 5} |
| modules/enemies/reference_rules/source_evidence/sapphire/src/world/Action | 3 | 58284 | {'.cpp': 3} |
| modules/enemies/reference_rules/source_evidence/sapphire/src/world/Actor | 2 | 69687 | {'.cpp': 2} |
| modules/enemies/reference_rules/source_evidence/sapphire/src/world/Manager | 3 | 28562 | {'.cpp': 3} |
| modules/enemies/reference_rules/source_evidence/sapphire/src/world/Math | 1 | 22447 | {'.cpp': 1} |
| modules/enemies/reference_rules/source_evidence/sapphire/src/world/Territory | 1 | 35330 | {'.cpp': 1} |
| modules/equipment | 21 | 216509 | {'.py': 3, '.json': 10, '.md': 1, '.gz': 1, '.cs': 1, '': 2, '.rs': 3} |
| modules/equipment/data | 8 | 73343 | {'.json': 7, '.gz': 1} |
| modules/equipment/source | 8 | 90067 | {'.cs': 1, '': 2, '.json': 2, '.rs': 3} |
| modules/equipment/source/ffcs_tw | 3 | 10811 | {'.cs': 1, '': 1, '.json': 1} |
| modules/equipment/source/kawari | 5 | 79256 | {'': 1, '.json': 1, '.rs': 3} |
| modules/equipment/source/kawari/servers | 3 | 43984 | {'.rs': 3} |
| modules/equipment/source/kawari/servers/world | 3 | 43984 | {'.rs': 3} |
| modules/equipment/source/kawari/servers/world/src | 3 | 43984 | {'.rs': 3} |
| modules/equipment/source/kawari/servers/world/src/inventory | 3 | 43984 | {'.rs': 3} |
| modules/equipment/tests | 1 | 12589 | {'.py': 1} |
| modules/host_integration | 20 | 494909 | {'.py': 6, '.md': 1, '.json': 8, '.sqlite': 1, '.jsonl': 1, '.bin': 3} |
| modules/host_integration/tests | 2 | 21554 | {'.py': 2} |
| modules/host_integration/validation | 12 | 440518 | {'.json': 7, '.sqlite': 1, '.jsonl': 1, '.bin': 3} |
| modules/host_integration/validation/native_demo | 9 | 420015 | {'.sqlite': 1, '.json': 4, '.jsonl': 1, '.bin': 3} |
| modules/jobs | 563 | 346296968 | {'.py': 33, '.json': 71, '.md': 46, '.gz': 80, '.hex': 1, '.cs': 328, '.txt': 2, '': 2} |
| modules/jobs/data | 82 | 343609879 | {'.gz': 80, '.json': 2} |
| modules/jobs/examples | 6 | 1213 | {'.json': 5, '.hex': 1} |
| modules/jobs/jobs | 42 | 419580 | {'.md': 42} |
| modules/jobs/provenance | 394 | 1796659 | {'.cs': 328, '.json': 62, '.txt': 2, '': 2} |
| modules/jobs/provenance/table_schemas | 23 | 507776 | {'.json': 23} |
| modules/jobs/provenance/vfxeditor | 332 | 943192 | {'.cs': 325, '.json': 6, '': 1} |
| modules/jobs/provenance/vfxeditor/full | 238 | 588513 | {'.cs': 238} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor | 238 | 588513 | {'.cs': 238} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats | 225 | 575225 | {'.cs': 225} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat | 161 | 456031 | {'.cs': 161} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Assign | 2 | 2539 | {'.cs': 2} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Base | 7 | 23195 | {'.cs': 7} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Binder | 9 | 16562 | {'.cs': 9} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Binder/Data | 5 | 3004 | {'.cs': 5} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Components | 15 | 15741 | {'.cs': 15} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Components/Bool | 1 | 480 | {'.cs': 1} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Components/Enums | 2 | 1302 | {'.cs': 2} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Components/Flag | 1 | 642 | {'.cs': 1} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Components/Float | 2 | 887 | {'.cs': 2} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Components/Int | 1 | 469 | {'.cs': 1} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Components/IntList | 2 | 3179 | {'.cs': 2} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Components/String | 1 | 1837 | {'.cs': 1} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Components/UiComponents | 4 | 5793 | {'.cs': 4} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Curve | 14 | 66090 | {'.cs': 14} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Curve/Lines | 3 | 24627 | {'.cs': 3} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Dialogs | 2 | 6104 | {'.cs': 2} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Effector | 9 | 17448 | {'.cs': 9} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Effector/Data | 7 | 12378 | {'.cs': 7} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Emitter | 10 | 38840 | {'.cs': 10} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Emitter/Data | 5 | 13431 | {'.cs': 5} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Items | 4 | 1292 | {'.cs': 4} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Model | 11 | 25498 | {'.cs': 11} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Model/Emit | 4 | 4151 | {'.cs': 4} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Nodes | 12 | 36982 | {'.cs': 12} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Nodes/Select | 2 | 8286 | {'.cs': 2} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Nodes/SelectList | 4 | 10744 | {'.cs': 4} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Particle | 29 | 81518 | {'.cs': 29} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Particle/Data | 14 | 26833 | {'.cs': 14} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Particle/Simple | 3 | 14953 | {'.cs': 3} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Particle/Texture | 7 | 19955 | {'.cs': 7} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Particle/UvSet | 2 | 2719 | {'.cs': 2} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Scheduler | 4 | 8327 | {'.cs': 4} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Texture | 3 | 5609 | {'.cs': 3} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Timeline | 10 | 22242 | {'.cs': 10} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Timeline/Clips | 2 | 4673 | {'.cs': 2} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Timeline/Items | 2 | 6230 | {'.cs': 2} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Timeline/Sequencer | 4 | 5391 | {'.cs': 4} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Views | 11 | 42950 | {'.cs': 11} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Views/Items | 3 | 4136 | {'.cs': 3} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Views/Nodes | 6 | 12930 | {'.cs': 6} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Views/Sequencer | 1 | 24560 | {'.cs': 1} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/AvfxFormat/Workspace | 2 | 1837 | {'.cs': 2} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/PapFormat | 2 | 13515 | {'.cs': 2} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/ScdFormat | 57 | 95722 | {'.cs': 57} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/ScdFormat/Attribute | 3 | 8352 | {'.cs': 3} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/ScdFormat/Layout | 15 | 26023 | {'.cs': 15} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/ScdFormat/Layout/Data | 13 | 20719 | {'.cs': 13} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/ScdFormat/Sound | 10 | 29761 | {'.cs': 10} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/ScdFormat/Sound/Data | 7 | 16500 | {'.cs': 7} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/ScdFormat/Track | 29 | 31586 | {'.cs': 29} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/ScdFormat/Track/Data | 26 | 24434 | {'.cs': 26} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/TmbFormat | 5 | 9957 | {'.cs': 5} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/TmbFormat/Components | 4 | 3453 | {'.cs': 4} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Formats/TmbFormat/Utils | 1 | 6504 | {'.cs': 1} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Parsing | 13 | 13288 | {'.cs': 13} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Parsing/Bool | 2 | 1675 | {'.cs': 2} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Parsing/Enums | 2 | 2475 | {'.cs': 2} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Parsing/Enums/Data | 1 | 913 | {'.cs': 1} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Parsing/Flag | 1 | 2661 | {'.cs': 1} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Parsing/Float | 4 | 4138 | {'.cs': 4} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Parsing/Int | 3 | 1721 | {'.cs': 3} |
| modules/jobs/provenance/vfxeditor/full/VFXEditor/Parsing/Reserve | 1 | 618 | {'.cs': 1} |
| modules/native_index | 1382 | 276481650 | {'.py': 30, '.md': 5, '.txt': 2, '.json': 9, '.gz': 2, '.sqlite': 2, '': 2, '.csproj': 3, '.cs': 1247, '.csv': 2, '.js': 1, '.yml': 74, '.cfg': 1, '.lock': 1, '.toml': 1} |
| modules/native_index/data | 11 | 239003534 | {'.json': 7, '.gz': 2, '.sqlite': 2} |
| modules/native_index/source | 1361 | 37079999 | {'': 2, '.md': 4, '.csproj': 3, '.cs': 1247, '.csv': 2, '.js': 1, '.yml': 74, '.py': 23, '.cfg': 1, '.lock': 1, '.toml': 1, '.txt': 1, '.json': 1} |
| modules/native_index/source/ffcs | 1361 | 37079999 | {'': 2, '.md': 4, '.csproj': 3, '.cs': 1247, '.csv': 2, '.js': 1, '.yml': 74, '.py': 23, '.cfg': 1, '.lock': 1, '.toml': 1, '.txt': 1, '.json': 1} |
| modules/native_index/source/ffcs/FFXIVClientStructs | 1191 | 2725303 | {'.csproj': 1, '.cs': 1190} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Attributes | 9 | 4871 | {'.cs': 9} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV | 1085 | 2310760 | {'.cs': 1085} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Application | 13 | 10355 | {'.cs': 13} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Application/Network | 13 | 10355 | {'.cs': 13} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Application/Network/WorkDefinitions | 7 | 5451 | {'.cs': 7} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client | 856 | 1875239 | {'.cs': 856} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/Enums | 2 | 3861 | {'.cs': 2} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/Game | 223 | 565761 | {'.cs': 223} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/Game/Character | 22 | 46913 | {'.cs': 22} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/Game/Control | 11 | 16392 | {'.cs': 11} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/Game/Event | 30 | 58021 | {'.cs': 30} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/Game/Fate | 3 | 6609 | {'.cs': 3} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/Game/Gauge | 2 | 11789 | {'.cs': 2} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/Game/GoldSaucer | 2 | 3034 | {'.cs': 2} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/Game/Group | 2 | 5407 | {'.cs': 2} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/Game/Housing | 4 | 17410 | {'.cs': 4} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/Game/InstanceContent | 9 | 30900 | {'.cs': 9} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/Game/MJI | 6 | 38879 | {'.cs': 6} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/Game/MassivePcContent | 1 | 602 | {'.cs': 1} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/Game/Network | 2 | 2070 | {'.cs': 2} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/Game/Object | 15 | 31348 | {'.cs': 15} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/Game/UI | 59 | 135315 | {'.cs': 59} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/Game/WKS | 11 | 11389 | {'.cs': 11} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/Graphics | 73 | 111379 | {'.cs': 73} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/Graphics/Animation | 1 | 142 | {'.cs': 1} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/Graphics/Environment | 4 | 1844 | {'.cs': 4} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/Graphics/Kernel | 19 | 25673 | {'.cs': 19} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/Graphics/Physics | 3 | 3988 | {'.cs': 3} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/Graphics/Render | 20 | 37527 | {'.cs': 20} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/Graphics/Scene | 19 | 39517 | {'.cs': 19} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/Graphics/Vfx | 2 | 864 | {'.cs': 2} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/LayoutEngine | 13 | 41591 | {'.cs': 13} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/LayoutEngine/Group | 1 | 1943 | {'.cs': 1} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/LayoutEngine/Housing | 1 | 298 | {'.cs': 1} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/LayoutEngine/Layer | 4 | 3938 | {'.cs': 4} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/LayoutEngine/Terrain | 1 | 721 | {'.cs': 1} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/Network | 3 | 3833 | {'.cs': 3} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/Sound | 1 | 5533 | {'.cs': 1} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/SupportDesk | 4 | 1769 | {'.cs': 4} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/System | 63 | 109439 | {'.cs': 63} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/System/Configuration | 3 | 4355 | {'.cs': 3} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/System/File | 5 | 2477 | {'.cs': 5} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/System/Framework | 5 | 17435 | {'.cs': 5} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/System/Input | 18 | 37447 | {'.cs': 18} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/System/Input/SoftKeyboards | 1 | 633 | {'.cs': 1} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/System/Memory | 4 | 5584 | {'.cs': 4} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/System/Memory/Regular | 2 | 1187 | {'.cs': 2} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/System/Photo | 2 | 2896 | {'.cs': 2} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/System/Resource | 13 | 19221 | {'.cs': 13} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/System/Resource/Handle | 10 | 16058 | {'.cs': 10} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/System/Scheduler | 9 | 6507 | {'.cs': 9} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/System/Scheduler/Base | 5 | 2989 | {'.cs': 5} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/System/Scheduler/Resource | 2 | 1958 | {'.cs': 2} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/System/String | 1 | 11401 | {'.cs': 1} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/System/Threading | 2 | 1673 | {'.cs': 2} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/System/Timer | 1 | 443 | {'.cs': 1} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/UI | 474 | 1032073 | {'.cs': 474} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/UI/Agent | 140 | 310426 | {'.cs': 140} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/UI/Arrays | 39 | 63997 | {'.cs': 39} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/UI/Arrays/Common | 2 | 1650 | {'.cs': 2} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/UI/Info | 38 | 50486 | {'.cs': 38} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/UI/Misc | 78 | 235595 | {'.cs': 78} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/UI/Shell | 1 | 4529 | {'.cs': 1} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Common | 39 | 122825 | {'.cs': 39} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Common/Component | 17 | 46703 | {'.cs': 17} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Common/Component/BGCollision | 10 | 42054 | {'.cs': 10} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Common/Component/BGCollision/Math | 2 | 2693 | {'.cs': 2} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Common/Component/Excel | 7 | 4649 | {'.cs': 7} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Common/Configuration | 3 | 4995 | {'.cs': 3} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Common/Lua | 7 | 20012 | {'.cs': 7} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Common/Math | 11 | 50832 | {'.cs': 11} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Component | 171 | 298112 | {'.cs': 171} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Component/Completion | 3 | 4588 | {'.cs': 3} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Component/Excel | 5 | 3060 | {'.cs': 5} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Component/Exd | 1 | 2973 | {'.cs': 1} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Component/GUI | 139 | 253345 | {'.cs': 139} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Component/Log | 1 | 493 | {'.cs': 1} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Component/Shell | 4 | 3140 | {'.cs': 4} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Component/SteamApi | 10 | 13339 | {'.cs': 10} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Component/SteamApi/Callbacks | 3 | 707 | {'.cs': 3} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Component/SteamApi/Interface | 4 | 3287 | {'.cs': 4} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Component/Text | 8 | 17174 | {'.cs': 8} |
| modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Shader | 6 | 4229 | {'.cs': 6} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok | 52 | 68103 | {'.cs': 52} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Animation | 19 | 34007 | {'.cs': 19} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Animation/Animation | 3 | 3243 | {'.cs': 3} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Animation/Deform | 1 | 1126 | {'.cs': 1} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Animation/Deform/Skinning | 1 | 1126 | {'.cs': 1} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Animation/Mapper | 2 | 2486 | {'.cs': 2} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Animation/Motion | 1 | 457 | {'.cs': 1} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Animation/Playback | 6 | 11476 | {'.cs': 6} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Animation/Playback/Control | 3 | 3498 | {'.cs': 3} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Animation/Playback/Control/Default | 1 | 2145 | {'.cs': 1} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Animation/Playback/Multithreaded | 1 | 263 | {'.cs': 1} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Animation/Playback/SampleAndBlend | 1 | 2972 | {'.cs': 1} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Animation/Rig | 5 | 14188 | {'.cs': 5} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Common | 33 | 34096 | {'.cs': 33} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Common/Base | 27 | 16553 | {'.cs': 27} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Common/Base/Container | 2 | 1204 | {'.cs': 2} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Common/Base/Container/Array | 1 | 898 | {'.cs': 1} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Common/Base/Container/String | 1 | 306 | {'.cs': 1} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Common/Base/Math | 8 | 6924 | {'.cs': 8} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Common/Base/Math/Matrix | 4 | 2614 | {'.cs': 4} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Common/Base/Math/QsTransform | 1 | 2394 | {'.cs': 1} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Common/Base/Math/Quaternion | 1 | 1348 | {'.cs': 1} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Common/Base/Math/Vector | 2 | 568 | {'.cs': 2} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Common/Base/Object | 2 | 707 | {'.cs': 2} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Common/Base/Reflection | 3 | 1299 | {'.cs': 3} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Common/Base/Reflection/Registry | 2 | 1166 | {'.cs': 2} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Common/Base/System | 4 | 3137 | {'.cs': 4} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Common/Base/System/IO | 4 | 3137 | {'.cs': 4} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Common/Base/System/IO/IStream | 1 | 1868 | {'.cs': 1} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Common/Base/System/IO/OStream | 1 | 861 | {'.cs': 1} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Common/Base/System/IO/Reader | 1 | 146 | {'.cs': 1} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Common/Base/System/IO/Writer | 1 | 262 | {'.cs': 1} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Common/Base/Thread | 1 | 1084 | {'.cs': 1} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Common/Base/Thread/JobQueue | 1 | 1084 | {'.cs': 1} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Common/Base/Types | 7 | 2198 | {'.cs': 7} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Common/Base/Types/Geometry | 2 | 567 | {'.cs': 2} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Common/Base/Types/Geometry/LocalFrame | 1 | 269 | {'.cs': 1} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Common/SceneData | 1 | 378 | {'.cs': 1} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Common/SceneData/Mesh | 1 | 378 | {'.cs': 1} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Common/Serialize | 5 | 17165 | {'.cs': 5} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Common/Serialize/Resource | 1 | 492 | {'.cs': 1} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Havok/Common/Serialize/Util | 4 | 16673 | {'.cs': 4} |
| modules/native_index/source/ffcs/FFXIVClientStructs/Interop | 2 | 4114 | {'.cs': 2} |
| modules/native_index/source/ffcs/FFXIVClientStructs/STD | 40 | 334490 | {'.cs': 40} |
| modules/native_index/source/ffcs/FFXIVClientStructs/STD/ContainerInterface | 11 | 55125 | {'.cs': 11} |
| modules/native_index/source/ffcs/FFXIVClientStructs/STD/Helper | 12 | 61660 | {'.cs': 12} |
| modules/native_index/source/ffcs/InteropGenerator | 47 | 213377 | {'': 1, '.md': 2, '.csproj': 1, '.cs': 41, '.txt': 1, '.json': 1} |
| modules/native_index/source/ffcs/InteropGenerator.Runtime | 17 | 29011 | {'.cs': 16, '.csproj': 1} |
| modules/native_index/source/ffcs/InteropGenerator.Runtime/Attributes | 9 | 7806 | {'.cs': 9} |
| modules/native_index/source/ffcs/InteropGenerator/Diagnostics | 10 | 40290 | {'.cs': 10} |
| modules/native_index/source/ffcs/InteropGenerator/Diagnostics/Analyzers | 9 | 27598 | {'.cs': 9} |
| modules/native_index/source/ffcs/InteropGenerator/Extensions | 7 | 15455 | {'.cs': 7} |
| modules/native_index/source/ffcs/InteropGenerator/Generator | 4 | 76275 | {'.cs': 4} |
| modules/native_index/source/ffcs/InteropGenerator/Helpers | 5 | 63606 | {'.cs': 5} |
| modules/native_index/source/ffcs/InteropGenerator/Models | 14 | 7960 | {'.cs': 14} |
| modules/native_index/source/ffcs/InteropGenerator/Properties | 1 | 181 | {'.json': 1} |
| modules/native_index/source/ffcs/ida | 104 | 34087003 | {'.csv': 2, '.js': 1, '.yml': 74, '.py': 23, '.cfg': 1, '.lock': 1, '.toml': 1, '.md': 1} |
| modules/native_index/source/ffcs/ida/luminapie | 9 | 37017 | {'.py': 9} |
| modules/native_index/source/ffcs/ida/old | 75 | 27257953 | {'.yml': 72, '.py': 3} |
| modules/protocol_predispatch | 28 | 973301 | {'.py': 9, '.md': 1, '.txt': 1, '.json': 9, '.gz': 5, '.asm': 1, '.jsonl': 2} |
| modules/protocol_predispatch/data | 12 | 916770 | {'.gz': 5, '.json': 6, '.asm': 1} |
| modules/protocol_predispatch/examples | 4 | 3987 | {'.json': 2, '.jsonl': 2} |
| modules/quest_dispatch | 1200 | 261835010 | {'.md': 5, '.py': 38, '.json': 54, '.gz': 65, '.patch': 1, '.h': 9, '.cpp': 586, '.java': 1, '.txt': 441} |
| modules/quest_dispatch/data | 69 | 217543459 | {'.gz': 65, '.json': 4} |
| modules/quest_dispatch/patches | 1 | 6704 | {'.patch': 1} |
| modules/quest_dispatch/source | 598 | 6701796 | {'.json': 1, '.md': 2, '.h': 9, '.cpp': 586} |
| modules/quest_dispatch/source/sapphire | 597 | 6454779 | {'.md': 2, '.h': 9, '.cpp': 586} |
| modules/quest_dispatch/source/sapphire/src | 595 | 6417933 | {'.h': 9, '.cpp': 586} |
| modules/quest_dispatch/source/sapphire/src/common | 1 | 48338 | {'.h': 1} |
| modules/quest_dispatch/source/sapphire/src/scripts | 578 | 6204499 | {'.cpp': 578} |
| modules/quest_dispatch/source/sapphire/src/scripts/instances | 139 | 2815147 | {'.cpp': 139} |
| modules/quest_dispatch/source/sapphire/src/scripts/instances/questbattles | 139 | 2815147 | {'.cpp': 139} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest | 439 | 3389352 | {'.cpp': 439} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/classquest | 108 | 785819 | {'.cpp': 108} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/classquest/DoH | 24 | 73891 | {'.cpp': 24} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/classquest/DoH/ALC | 3 | 9209 | {'.cpp': 3} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/classquest/DoH/ARM | 3 | 8946 | {'.cpp': 3} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/classquest/DoH/BSM | 3 | 9041 | {'.cpp': 3} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/classquest/DoH/CUL | 3 | 9033 | {'.cpp': 3} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/classquest/DoH/GLD | 3 | 9053 | {'.cpp': 3} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/classquest/DoH/TAN | 3 | 9605 | {'.cpp': 3} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/classquest/DoH/WDK | 3 | 9755 | {'.cpp': 3} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/classquest/DoH/WVR | 3 | 9249 | {'.cpp': 3} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/classquest/DoL | 36 | 239977 | {'.cpp': 36} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/classquest/DoL/BTN | 18 | 109379 | {'.cpp': 18} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/classquest/DoL/MIN | 18 | 130598 | {'.cpp': 18} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/classquest/DoM | 27 | 262617 | {'.cpp': 27} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/classquest/DoM/ACN | 5 | 30339 | {'.cpp': 5} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/classquest/DoM/CNJ | 9 | 102106 | {'.cpp': 9} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/classquest/DoM/THM | 6 | 43761 | {'.cpp': 6} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/classquest/DoM/WHM | 7 | 86411 | {'.cpp': 7} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/classquest/DoW | 21 | 209334 | {'.cpp': 21} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/classquest/DoW/ARC | 11 | 128685 | {'.cpp': 11} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/classquest/DoW/GLA | 7 | 67897 | {'.cpp': 7} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/classquest/DoW/ROG | 3 | 12752 | {'.cpp': 3} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/festivalquest | 17 | 119444 | {'.cpp': 17} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/mainquest | 40 | 392579 | {'.cpp': 40} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/mainquest/gridania | 31 | 317660 | {'.cpp': 31} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/mainquest/limsa | 4 | 30344 | {'.cpp': 4} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/mainquest/uldah | 5 | 44575 | {'.cpp': 5} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/subquest | 274 | 2091510 | {'.cpp': 274} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/subquest/blackshroud_central | 30 | 242061 | {'.cpp': 30} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/subquest/blackshroud_east | 27 | 231426 | {'.cpp': 27} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/subquest/blackshroud_north | 12 | 70271 | {'.cpp': 12} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/subquest/blackshroud_south | 15 | 90328 | {'.cpp': 15} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/subquest/coerthas_central | 25 | 242503 | {'.cpp': 25} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/subquest/goldsaucer | 2 | 19606 | {'.cpp': 2} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/subquest/gridania | 32 | 216448 | {'.cpp': 32} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/subquest/lanoscea_east | 15 | 146819 | {'.cpp': 15} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/subquest/lanoscea_lower | 3 | 25037 | {'.cpp': 3} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/subquest/lanoscea_outer | 2 | 23355 | {'.cpp': 2} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/subquest/lanoscea_upper | 1 | 6007 | {'.cpp': 1} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/subquest/lanoscea_west | 6 | 41174 | {'.cpp': 6} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/subquest/limsa | 19 | 106063 | {'.cpp': 19} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/subquest/mordhona | 7 | 88274 | {'.cpp': 7} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/subquest/thanalan_central | 9 | 61110 | {'.cpp': 9} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/subquest/thanalan_east | 21 | 190808 | {'.cpp': 21} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/subquest/thanalan_north | 8 | 66290 | {'.cpp': 8} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/subquest/thanalan_south | 10 | 63828 | {'.cpp': 10} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/subquest/thanalan_west | 12 | 59768 | {'.cpp': 12} |
| modules/quest_dispatch/source/sapphire/src/scripts/quest/subquest/uldah | 18 | 100334 | {'.cpp': 18} |
| modules/quest_dispatch/source/sapphire/src/world | 16 | 165096 | {'.cpp': 8, '.h': 8} |
| modules/quest_dispatch/source/sapphire/src/world/Actor | 2 | 76572 | {'.cpp': 1, '.h': 1} |
| modules/quest_dispatch/source/sapphire/src/world/Event | 7 | 18892 | {'.cpp': 4, '.h': 3} |
| modules/quest_dispatch/source/sapphire/src/world/Manager | 4 | 42468 | {'.cpp': 2, '.h': 2} |
| modules/quest_dispatch/source/sapphire/src/world/Quest | 2 | 10719 | {'.cpp': 1, '.h': 1} |
| modules/quest_dispatch/source/sapphire/src/world/Script | 1 | 16445 | {'.h': 1} |
| modules/quest_dispatch/tests | 2 | 7780 | {'.py': 2} |
| modules/quest_dispatch/tools | 31 | 160101 | {'.py': 30, '.java': 1} |
| modules/quest_dispatch/validation | 487 | 37075638 | {'.json': 46, '.txt': 441} |
| modules/quest_dispatch/validation/compiler | 439 | 388626 | {'.txt': 439} |
| modules/quest_execution | 65 | 11682959 | {'.md': 2, '.json': 32, '.py': 12, '.gz': 7, '.tsv': 1, '.cs': 10, '': 1} |
| modules/quest_execution/data | 27 | 11403237 | {'.json': 19, '.gz': 7, '.tsv': 1} |
| modules/quest_execution/provenance | 12 | 120043 | {'.cs': 10, '': 1, '.json': 1} |
| modules/quest_execution/tests | 2 | 17639 | {'.py': 2} |
| modules/quest_execution/tools | 7 | 45276 | {'.py': 7} |
| modules/quest_execution/validation | 9 | 10236 | {'.json': 9} |
| modules/quests | 69 | 60169460 | {'.py': 12, '.json': 29, '.md': 3, '.gz': 19, '.cs': 5, '': 1} |
| modules/quests/data | 26 | 58346956 | {'.json': 7, '.gz': 19} |
| modules/quests/examples | 6 | 725 | {'.json': 6} |
| modules/quests/provenance | 11 | 1596935 | {'.json': 5, '.cs': 5, '': 1} |
| modules/quests/tools | 5 | 29483 | {'.py': 5} |
| modules/quests/validation | 10 | 89871 | {'.json': 10} |
| modules/rotation | 39 | 6194431 | {'.py': 11, '.json': 11, '.md': 1, '.gz': 15, '.txt': 1} |
| modules/rotation/data | 16 | 5903643 | {'.gz': 15, '.json': 1} |
| modules/rotation/examples | 2 | 1174 | {'.json': 2} |
| modules/rotation/provenance | 8 | 179407 | {'.json': 4, '.py': 3, '.txt': 1} |
| modules/rotation/tests | 1 | 15788 | {'.py': 1} |
| modules/tw_protocol | 199 | 1572054 | {'.py': 9, '.json': 25, '.md': 3, '.txt': 1, '.gz': 4, '.patch': 1, '.rs': 141, '': 3, '.cs': 6, '.lock': 1, '.toml': 4, '.yml': 1} |
| modules/tw_protocol/data | 26 | 438637 | {'.json': 22, '.gz': 4} |
| modules/tw_protocol/patches | 3 | 14661 | {'.patch': 1, '.md': 1, '.rs': 1} |
| modules/tw_protocol/source | 158 | 973410 | {'': 3, '.json': 2, '.cs': 6, '.lock': 1, '.toml': 4, '.md': 1, '.rs': 140, '.yml': 1} |
| modules/tw_protocol/source/ffcs | 7 | 65965 | {'': 1, '.json': 1, '.cs': 5} |
| modules/tw_protocol/source/ffcs/FFXIVClientStructs | 5 | 62534 | {'.cs': 5} |
| modules/tw_protocol/source/ffcs/FFXIVClientStructs/FFXIV | 5 | 62534 | {'.cs': 5} |
| modules/tw_protocol/source/ffcs/FFXIVClientStructs/FFXIV/Client | 3 | 60506 | {'.cs': 3} |
| modules/tw_protocol/source/ffcs/FFXIVClientStructs/FFXIV/Client/Game | 3 | 60506 | {'.cs': 3} |
| modules/tw_protocol/source/ffcs/FFXIVClientStructs/FFXIV/Client/Game/Event | 2 | 26562 | {'.cs': 2} |
| modules/tw_protocol/source/ffcs/FFXIVClientStructs/FFXIV/Client/Game/UI | 1 | 33944 | {'.cs': 1} |
| modules/tw_protocol/source/ffcs/FFXIVClientStructs/FFXIV/Common | 2 | 2028 | {'.cs': 2} |
| modules/tw_protocol/source/ffcs/FFXIVClientStructs/FFXIV/Common/Component | 2 | 2028 | {'.cs': 2} |
| modules/tw_protocol/source/ffcs/FFXIVClientStructs/FFXIV/Common/Component/Excel | 2 | 2028 | {'.cs': 2} |
| modules/tw_protocol/source/ffcs_tw | 3 | 33172 | {'': 1, '.cs': 1, '.json': 1} |
| modules/tw_protocol/source/kawari | 148 | 874273 | {'.lock': 1, '.toml': 4, '': 1, '.md': 1, '.rs': 140, '.yml': 1} |
| modules/tw_protocol/source/kawari/core | 120 | 444758 | {'.rs': 118, '.toml': 2} |
| modules/tw_protocol/source/kawari/core/macro | 1 | 235 | {'.toml': 1} |
| modules/tw_protocol/source/kawari/core/src | 117 | 432149 | {'.rs': 117} |
| modules/tw_protocol/source/kawari/core/src/ipc | 109 | 387964 | {'.rs': 109} |
| modules/tw_protocol/source/kawari/core/src/ipc/chat | 14 | 11840 | {'.rs': 14} |
| modules/tw_protocol/source/kawari/core/src/ipc/chat/client | 6 | 3994 | {'.rs': 6} |
| modules/tw_protocol/source/kawari/core/src/ipc/chat/server | 6 | 6650 | {'.rs': 6} |
| modules/tw_protocol/source/kawari/core/src/ipc/kawari | 1 | 3234 | {'.rs': 1} |
| modules/tw_protocol/source/kawari/core/src/ipc/lobby | 9 | 15374 | {'.rs': 9} |
| modules/tw_protocol/source/kawari/core/src/ipc/lobby/client | 1 | 2441 | {'.rs': 1} |
| modules/tw_protocol/source/kawari/core/src/ipc/lobby/server | 6 | 11093 | {'.rs': 6} |
| modules/tw_protocol/source/kawari/core/src/ipc/zone | 84 | 357320 | {'.rs': 84} |
| modules/tw_protocol/source/kawari/core/src/ipc/zone/client | 10 | 62275 | {'.rs': 10} |
| modules/tw_protocol/source/kawari/core/src/ipc/zone/server | 65 | 259140 | {'.rs': 65} |
| modules/tw_protocol/source/kawari/core/src/packet | 8 | 44185 | {'.rs': 8} |
| modules/tw_protocol/source/kawari/resources | 1 | 1905 | {'.yml': 1} |
| modules/tw_protocol/source/kawari/resources/data | 1 | 1905 | {'.yml': 1} |
| modules/tw_protocol/source/kawari/servers | 23 | 333087 | {'.toml': 1, '.rs': 22} |
| modules/tw_protocol/source/kawari/servers/lobby | 4 | 45528 | {'.toml': 1, '.rs': 3} |
| modules/tw_protocol/source/kawari/servers/lobby/src | 3 | 45108 | {'.rs': 3} |
| modules/tw_protocol/source/kawari/servers/world | 19 | 287559 | {'.rs': 19} |
| modules/tw_protocol/source/kawari/servers/world/src | 19 | 287559 | {'.rs': 19} |
| modules/tw_protocol/source/kawari/servers/world/src/zone_connection | 17 | 261455 | {'.rs': 17} |
| modules/tw_protocol/tests | 1 | 17943 | {'.py': 1} |
| modules/world_native | 89 | 3540281 | {'.md': 2, '.py': 20, '.json': 27, '.gz': 16, '': 1, '.cs': 23} |
| modules/world_native/data | 39 | 3128523 | {'.json': 23, '.gz': 16} |
| modules/world_native/source | 25 | 138500 | {'': 1, '.json': 1, '.cs': 23} |
| modules/world_native/source/ffcs | 25 | 138500 | {'': 1, '.json': 1, '.cs': 23} |
| modules/world_native/source/ffcs/FFXIVClientStructs | 23 | 128350 | {'.cs': 23} |
| modules/world_native/source/ffcs/FFXIVClientStructs/FFXIV | 23 | 128350 | {'.cs': 23} |
| modules/world_native/source/ffcs/FFXIVClientStructs/FFXIV/Client | 22 | 120721 | {'.cs': 22} |
| modules/world_native/source/ffcs/FFXIVClientStructs/FFXIV/Client/Game | 16 | 94462 | {'.cs': 16} |
| modules/world_native/source/ffcs/FFXIVClientStructs/FFXIV/Client/Game/Character | 4 | 13693 | {'.cs': 4} |
| modules/world_native/source/ffcs/FFXIVClientStructs/FFXIV/Client/Game/Control | 1 | 1748 | {'.cs': 1} |
| modules/world_native/source/ffcs/FFXIVClientStructs/FFXIV/Client/Game/Event | 1 | 377 | {'.cs': 1} |
| modules/world_native/source/ffcs/FFXIVClientStructs/FFXIV/Client/Game/GoldSaucer | 2 | 2932 | {'.cs': 2} |
| modules/world_native/source/ffcs/FFXIVClientStructs/FFXIV/Client/Game/Object | 1 | 13812 | {'.cs': 1} |
| modules/world_native/source/ffcs/FFXIVClientStructs/FFXIV/Client/Game/UI | 4 | 47668 | {'.cs': 4} |
| modules/world_native/source/ffcs/FFXIVClientStructs/FFXIV/Client/UI | 6 | 26259 | {'.cs': 6} |
| modules/world_native/source/ffcs/FFXIVClientStructs/FFXIV/Client/UI/Agent | 4 | 17703 | {'.cs': 4} |
| modules/world_native/source/ffcs/FFXIVClientStructs/FFXIV/Client/UI/Misc | 1 | 2250 | {'.cs': 1} |
| modules/world_native/source/ffcs/FFXIVClientStructs/FFXIV/Common | 1 | 7629 | {'.cs': 1} |
| modules/world_native/source/ffcs/FFXIVClientStructs/FFXIV/Common/Component | 1 | 7629 | {'.cs': 1} |
| modules/world_native/source/ffcs/FFXIVClientStructs/FFXIV/Common/Component/BGCollision | 1 | 7629 | {'.cs': 1} |
| modules/world_native/tests | 2 | 19958 | {'.py': 2} |
| modules/world_native/tools | 6 | 42635 | {'.py': 6} |
| modules/world_rules | 47 | 2060076 | {'.py': 11, '.json': 18, '.md': 1, '.txt': 1, '.gz': 9, '': 1, '.cs': 6} |
| modules/world_rules/data | 16 | 1929078 | {'.gz': 9, '.json': 7} |
| modules/world_rules/data/tables | 3 | 17114 | {'.gz': 3} |
| modules/world_rules/examples | 1 | 427 | {'.json': 1} |
| modules/world_rules/provenance | 11 | 41260 | {'.json': 4, '': 1, '.cs': 6} |
| modules/world_rules/provenance/ffcs | 7 | 29294 | {'': 1, '.cs': 6} |
| modules/world_rules/provenance/ffcs/FFXIVClientStructs | 6 | 28228 | {'.cs': 6} |
| modules/world_rules/provenance/ffcs/FFXIVClientStructs/FFXIV | 6 | 28228 | {'.cs': 6} |
| modules/world_rules/provenance/ffcs/FFXIVClientStructs/FFXIV/Client | 6 | 28228 | {'.cs': 6} |
| modules/world_rules/provenance/ffcs/FFXIVClientStructs/FFXIV/Client/Game | 5 | 26038 | {'.cs': 5} |
| modules/world_rules/provenance/ffcs/FFXIVClientStructs/FFXIV/Client/Game/Event | 4 | 23064 | {'.cs': 4} |
| modules/world_rules/provenance/ffcs/FFXIVClientStructs/FFXIV/Client/Game/UI | 1 | 2974 | {'.cs': 1} |
| modules/world_rules/provenance/ffcs/FFXIVClientStructs/FFXIV/Client/UI | 1 | 2190 | {'.cs': 1} |
| modules/world_rules/provenance/ffcs/FFXIVClientStructs/FFXIV/Client/UI/Agent | 1 | 2190 | {'.cs': 1} |
| modules/world_rules/schema | 3 | 16984 | {'.json': 3} |
| modules/world_server | 33 | 9569921 | {'.py': 8, '.md': 1, '.gz': 5, '.jsonl': 2, '.json': 9, '.sqlite': 1, '.bin': 3, '.rs': 1, '.log': 3} |
| modules/world_server/data | 7 | 9005196 | {'.gz': 5, '.jsonl': 1, '.json': 1} |
| modules/world_server/examples | 9 | 410068 | {'.sqlite': 1, '.json': 4, '.jsonl': 1, '.bin': 3} |
| modules/world_server/examples/transaction_demo | 9 | 410068 | {'.sqlite': 1, '.json': 4, '.jsonl': 1, '.bin': 3} |
| modules/world_server/source | 2 | 25855 | {'.rs': 1, '.json': 1} |
| modules/world_server/tools | 1 | 10149 | {'.py': 1} |
| modules/world_server/validation | 6 | 6602 | {'.log': 3, '.json': 3} |
| previous | 20 | 3341759 | {'.md': 8, '.json': 10, '.sha256': 2} |
| previous/r8 | 10 | 1586140 | {'.md': 4, '.json': 5, '.sha256': 1} |
| previous/r9 | 10 | 1755619 | {'.md': 4, '.json': 5, '.sha256': 1} |
| release_tools | 12 | 76929 | {'.py': 6, '.md': 2, '.json': 4} |
| release_tools/r9 | 2 | 10867 | {'.py': 2} |
| release_tools/r9_download | 7 | 53493 | {'.py': 2, '.json': 4, '.md': 1} |
| reviews | 124 | 8511690 | {'.json': 110, '.py': 6, '.md': 5, '.csv': 2, '.gz': 1} |
| reviews/r10_functional_audit | 5 | 1753057 | {'.json': 3, '.csv': 1, '.md': 1} |
| reviews/r10_release | 4 | 15051 | {'.json': 4} |
| reviews/r9_functional_audit | 83 | 2841006 | {'.py': 2, '.json': 79, '.csv': 1, '.md': 1} |
| reviews/r9_functional_audit/receipt_snapshots | 72 | 439171 | {'.json': 72} |
| reviews/r9_functional_audit/receipt_snapshots/legacy | 32 | 314119 | {'.json': 32} |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r4 | 1 | 111098 | {'.json': 1} |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r4/action_native | 1 | 111098 | {'.json': 1} |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r5 | 3 | 50297 | {'.json': 3} |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r5/combat | 1 | 33064 | {'.json': 1} |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r5/loot | 2 | 17233 | {'.json': 2} |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r6 | 13 | 88166 | {'.json': 13} |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r6/catalog | 1 | 1220 | {'.json': 1} |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r6/catalog/data | 1 | 1220 | {'.json': 1} |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r6/encounters | 2 | 4912 | {'.json': 2} |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r6/encounters/data | 1 | 1610 | {'.json': 1} |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r6/faux | 1 | 1434 | {'.json': 1} |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r6/navigation | 3 | 4820 | {'.json': 3} |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r6/navigation/data | 3 | 4820 | {'.json': 3} |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r6/production | 4 | 43890 | {'.json': 4} |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r6/world | 2 | 31890 | {'.json': 2} |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r6/world/data | 1 | 949 | {'.json': 1} |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r6/world/validation | 1 | 30941 | {'.json': 1} |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r7 | 15 | 64558 | {'.json': 15} |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r7/cutscene | 2 | 3735 | {'.json': 2} |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r7/cutscene/data | 2 | 3735 | {'.json': 2} |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r7/duties | 3 | 12984 | {'.json': 3} |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r7/duties/data | 3 | 12984 | {'.json': 3} |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r7/event_receive | 1 | 643 | {'.json': 1} |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r7/progression | 6 | 16105 | {'.json': 6} |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r7/progression/validation | 6 | 16105 | {'.json': 6} |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r7/protocol | 1 | 358 | {'.json': 1} |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r7/protocol/data | 1 | 358 | {'.json': 1} |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r7/world_native | 2 | 30733 | {'.json': 2} |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r7/world_native/data | 2 | 30733 | {'.json': 2} |
| reviews/r9_functional_audit/receipt_snapshots/modules | 38 | 107088 | {'.json': 38} |
| reviews/r9_functional_audit/receipt_snapshots/modules/duties | 3 | 31503 | {'.json': 3} |
| reviews/r9_functional_audit/receipt_snapshots/modules/duties/data | 2 | 23052 | {'.json': 2} |
| reviews/r9_functional_audit/receipt_snapshots/modules/enemies | 4 | 8698 | {'.json': 4} |
| reviews/r9_functional_audit/receipt_snapshots/modules/enemies/data | 4 | 8698 | {'.json': 4} |
| reviews/r9_functional_audit/receipt_snapshots/modules/equipment | 2 | 901 | {'.json': 2} |
| reviews/r9_functional_audit/receipt_snapshots/modules/equipment/data | 2 | 901 | {'.json': 2} |
| reviews/r9_functional_audit/receipt_snapshots/modules/jobs | 4 | 25146 | {'.json': 4} |
| reviews/r9_functional_audit/receipt_snapshots/modules/jobs/provenance | 4 | 25146 | {'.json': 4} |
| reviews/r9_functional_audit/receipt_snapshots/modules/quest_execution | 8 | 9881 | {'.json': 8} |
| reviews/r9_functional_audit/receipt_snapshots/modules/quest_execution/validation | 8 | 9881 | {'.json': 8} |
| reviews/r9_functional_audit/receipt_snapshots/modules/quests | 2 | 1015 | {'.json': 2} |
| reviews/r9_functional_audit/receipt_snapshots/modules/quests/validation | 2 | 1015 | {'.json': 2} |
| reviews/r9_functional_audit/receipt_snapshots/modules/rotation | 3 | 11209 | {'.json': 3} |
| reviews/r9_functional_audit/receipt_snapshots/modules/rotation/data | 1 | 2650 | {'.json': 1} |
| reviews/r9_functional_audit/receipt_snapshots/modules/tw_protocol | 3 | 2137 | {'.json': 3} |
| reviews/r9_functional_audit/receipt_snapshots/modules/tw_protocol/data | 3 | 2137 | {'.json': 3} |
| reviews/r9_functional_audit/receipt_snapshots/modules/world_rules | 4 | 7365 | {'.json': 4} |
| reviews/r9_functional_audit/receipt_snapshots/modules/world_rules/data | 4 | 7365 | {'.json': 4} |
| reviews/r9_functional_audit/receipt_snapshots/modules/world_server | 5 | 9233 | {'.json': 5} |
| reviews/r9_functional_audit/receipt_snapshots/modules/world_server/data | 1 | 6022 | {'.json': 1} |
| reviews/r9_functional_audit/receipt_snapshots/modules/world_server/examples | 1 | 1946 | {'.json': 1} |
| reviews/r9_functional_audit/receipt_snapshots/modules/world_server/examples/transaction_demo | 1 | 1946 | {'.json': 1} |
| reviews/r9_functional_audit/receipt_snapshots/modules/world_server/validation | 3 | 1265 | {'.json': 3} |
| reviews/r9_functional_audit/receipt_snapshots/world_views | 2 | 17964 | {'.json': 2} |
| reviews/r9_release | 6 | 98676 | {'.json': 6} |
| reviews/world_native | 5 | 92016 | {'.gz': 1, '.json': 4} |
| world_views | 38 | 6721793 | {'.gz': 33, '.json': 5} |

## 每份文字文件清單

| 檔名 | bytes | 主題／種類 | 自述版本 | 有無來源 | 有操作指示 |
| --- | ---: | --- | --- | --- | --- |
| AGENTS.md | 2116 | FFXIV TW7.3 R10 implementation context；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| CODEX_CLAUDE_HANDOFF.zh-TW.md | 28856 | FFXIV 台服 7.3 R9：Codex／Claude 本機實作交接；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| COMPLETION_POLICY.json | 1562 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| EVIDENCE_VALIDATION.json | 2884 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| HANDOFF_CODEX_CLAUDE.zh-TW.md | 11542 | Codex／Claude：台服 7.3 R10 實作交接；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| INDEX_RECEIPT.json | 1747 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| MODULE_ASSEMBLY.json | 610941 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| PACKAGE_MANIFEST.json | 1617417 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| R9_SOURCE_REGISTRY.json | 1815 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| README.zh-TW.md | 5785 | FF14 台服 7.3：R10 累積資料、原碼解析與本機核心；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| RELEASE_METRICS.json | 58943 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| REPORT.zh-TW.md | 23219 | FF14 台服 7.3：R10 累積解析、實作與驗證報告；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| SOURCE_REGISTRY.json | 2902 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| SUPERSESSION.json | 1879 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| adapters/PACKAGING_FILES.json | 2494 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| adapters/PORTABLE_RECEIPT.json | 1425 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| adapters/README.zh-TW.md | 5112 | 敵方 encounter 明示修復覆蓋；文字線索 | OPEN | 未見明確來源 | True |
| adapters/REPAIR_POLICY.json | 2416 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| adapters/VALIDATION_RECEIPT.json | 3883 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| coverage/FUNCTIONAL_COVERAGE.csv | 577071 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| coverage/FUNCTIONAL_COVERAGE.json | 934471 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| coverage/FUNCTIONAL_SUMMARY.csv | 21134 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| evidence/BUILD_RECEIPT.json | 7105 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| evidence/EXCLUDED_REPRESENTATIONS.json | 15087 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| evidence/R3_SUPPORT_RECEIPT.json | 516 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| evidence/r4_0.receipt.json | 832103 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| evidence/r4_1.receipt.json | 848980 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| evidence/r4_2.receipt.json | 771111 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| evidence/r4_3.receipt.json | 830493 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| evidence/r4_4.receipt.json | 831769 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| evidence/r4_5.receipt.json | 809527 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| evidence/r4_6.receipt.json | 802082 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| evidence/r4_7.receipt.json | 842986 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| evidence/r4_8.receipt.json | 782488 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| evidence/r4_9.receipt.json | 862904 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| evidence/r4_a.receipt.json | 802897 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| evidence/r4_b.receipt.json | 822435 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| evidence/R4_BUILD_RECEIPT.json | 6499 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| evidence/r4_c.receipt.json | 777373 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| evidence/r4_d.receipt.json | 817339 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| evidence/R4_DEEP_VALIDATION.json | 2597 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| evidence/r4_e.receipt.json | 836399 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| evidence/r4_f.receipt.json | 841911 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r4/action_native/ACTOR_CONTROL_DECODER_VALIDATION.json | 176 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/action_native/PACKAGING_FILES.json | 6265 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/action_native/README.zh-TW.md | 7037 | 台服 7.3：技能效果、ActorControl 與 EventPlay 原生協議補充；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| legacy/r4/action_native/SCENE_PLAY_DECODER_VALIDATION.json | 276 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/action_native/VALIDATION.json | 111098 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/action_native/data/action_effect_dispatch_discovery.json | 10657 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/action_native/data/ACTION_PROBE_RECEIPT.json | 973 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r4/action_native/data/actor_control_branch_trace.json | 7965 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/action_native/data/ACTOR_CONTROL_PROBE_RECEIPT.json | 1857 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r4/action_native/data/coordinate_conversion.json | 3116 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/action_native/data/FORWARD_STATIC_RECEIPT.json | 1028 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r4/action_native/data/receive_discovery.json | 98094 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/action_native/data/receive_native_trace.json | 66142 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/action_native/data/scene_play_native_trace.json | 10247 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/action_native/data/SCENE_PLAY_PROBE_RECEIPT.json | 1251 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r4/lua_native/PACKAGING_FILES.json | 2868 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/lua_native/README.zh-TW.md | 2750 | 原版 Lua 數值常數註冊：補開場與物品篩選缺口；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| legacy/r4/lua_native/data/CONSTANT_PROBE_RECEIPT.json | 587 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r4/lua_native/data/CONSTANT_STATIC_RECEIPT.json | 417 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r4/lua_native/data/FADE_DEFAULT_xrefs.json | 45 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/lua_native/data/FADE_LAYER_BACK_xrefs.json | 48 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/lua_native/data/NUM_OF_ITEMS_FILTER_NQ_AND_HQ_xrefs.json | 340747 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/lua_native/data/OPENING_SEQ_1_xrefs.json | 10232 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/lua_native/data/registration_0x1405bb900.json | 1811 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/lua_native/data/registration_0x1418d9340.json | 16661 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/lua_native/data/registration_helper_contract.json | 3071 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/native/OFFICIAL_EXE_RECEIPT.json | 839 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r4/native/README.zh-TW.md | 4662 | R4：指定台服原程式的量表與解鎖驗證；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| legacy/r4/native/data/actor_gauge_payload_contract.json | 1309 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r4/native/data/DECODER_VALIDATION.json | 12311 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r4/native/data/GAUGE_FIELD_RECEIPT.json | 266 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/native/data/NATIVE_ADDITIONS_RECEIPT.json | 1654 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r4/native/data/selected_native_traces.json | 25768 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/native/data/unlock_link_native_contract.json | 1031 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r4/runtime_protocol/dispatcher_table.json | 52926 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/runtime_protocol/dispatcher_vtable.json | 181 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/runtime_protocol/human_skeleton_key_static.json | 2193 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/runtime_protocol/object_radius_vtables.json | 263 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/runtime_protocol/official_executable_receipt.json | 629 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r4/runtime_protocol/radius_and_hp_static_trace.json | 4923 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r4/runtime_protocol/README.zh-TW.md | 9892 | 台服 7.3 原始執行檔：怪物出生、事件回傳與模型半徑 R3；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| legacy/r4/runtime_protocol/requirements-audit.txt | 31 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/runtime_protocol/signature_scan_current.json | 9836 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/runtime_protocol/source_pins.json | 14897 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r4/runtime_protocol/evidence/c2s_scene_return_variants.json | 6337 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/runtime_protocol/evidence/radius_and_hp_static_trace.json | 5395 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r4/runtime_protocol/evidence/RUNTIME_STATIC_AUDIT.json | 668 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r4/runtime_protocol/evidence/s2c_dispatch_slots.csv | 64313 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/runtime_protocol/evidence/s2c_named_handler_groups.json | 1126 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/runtime_protocol/evidence/selected_instruction_traces.json | 41270 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/runtime_protocol/evidence/selected_packet_fields.csv | 7411 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/runtime_protocol/evidence/signature_matches.json | 9886 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/runtime_protocol/source/cactbot_LogGuide_active.md | 164829 | Log Lines and Triggers；文字線索 | OPEN | 有來源欄位/URL（未驗證） | True |
| legacy/r4/runtime_protocol/source/Unscrambler_README.md | 27598 | Unscrambler；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r4/runtime_protocol/validation/independent_review.json | 4551 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/runtime_protocol/validation/independent_test_results.txt | 2255 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/runtime_protocol/validation/original_function_validation.json | 1183 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/world_native/PACKAGING_FILES.json | 6461 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/world_native/README.zh-TW.md | 14833 | 台服 7.3 原生商店成本與貨幣狀態驗證補充；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| legacy/r4/world_native/requirements-rebuild.txt | 31 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/world_native/data/ACTORCONTROL_CATEGORY_INDEX_RECEIPT.json | 2371 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r4/world_native/data/actorcontrol_shared_fallback_routing.json | 12096 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r4/world_native/data/currency_actorcontrol_payload_join.json | 4278 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r4/world_native/data/currency_assignment_candidates.json | 4275 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r4/world_native/data/currency_lookup_synthetic_states.json | 370 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/world_native/data/currency_state_native_functions.json | 152668 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r4/world_native/data/CURRENCY_STATE_RECEIPT.json | 3166 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r4/world_native/data/currency_tree_native_sequences.json | 44895 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/world_native/data/ffcs_currency_source_excerpts.json | 9258 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r4/world_native/data/NATIVE_WORLD_RECEIPT.json | 4646 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r4/world_native/data/selected_native_functions.json | 56953 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r4/world_native/data/source_headers.json | 254968 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r4/world_native/data/SPECIALSHOP_NATIVE_CONTRACT.json | 14363 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r4/world_native/data/VALIDATION_REPORT.json | 7749 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r5/BASELINE_DOWNLOADS.zh-TW.md | 2285 | 先前 R4 與原始來源下載索引；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r5/COVERAGE_DELTA.json | 7406 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r5/EVIDENCE_POLICY.json | 1620 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r5/HANDOFF_CODEX_CLAUDE.zh-TW.md | 9914 | 交接給本機 Codex／Claude：FF14 台服 7.3 R4＋R5；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r5/INTEGRATION_VALIDATION.json | 10270 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r5/MANIFEST.json | 27837 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r5/R4_REFERENCE_INDEX.json | 4520 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r5/README.zh-TW.md | 3549 | FF14 台服 7.3：R5 補充資料與可檢查推算；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| legacy/r5/REPORT.zh-TW.md | 15758 | FF14 台服 7.3 R5：補齊結果、推算依據與可用範圍；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r5/RUN_STATUS.json | 2589 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r5/combat/FORMULA_REGISTRY.json | 11715 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r5/combat/PACKAGING_FILES.json | 6004 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r5/combat/README.zh-TW.md | 12051 | R5：台服 7.3 數值、裝備同步與戰鬥公式補充；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| legacy/r5/combat/VALIDATION_RECEIPT.json | 33064 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| legacy/r5/combat/data/AUTHOR_REPLAY_CURRENT.json | 661 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r5/combat/data/AUTHOR_REPLAY_PRE74.json | 636 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r5/combat/data/blu_rules.json | 1532 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r5/combat/data/blu_weapon_damage.json | 3877 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r5/combat/data/COUNTEREXAMPLES.json | 1506 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r5/combat/data/enmity_rules.json | 12132 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r5/combat/data/INPUT_VALIDATION.json | 25657 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r5/combat/data/level_anchors.json | 1940 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r5/combat/data/level_inputs.json | 44954 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r5/combat/data/level_modifier_candidates.json | 10726 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r5/combat/data/tw_numeric_tables.json | 2131098 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r5/combat/data/VALIDATION.json | 13760 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r5/combat/examples/blu_sync50.json | 10704 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r5/combat/examples/creation.json | 4909 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r5/combat/examples/sch100.json | 9924 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r5/combat/provenance/SOURCES.json | 10797 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r5/combat/provenance/TW_TABLE_SOURCES.json | 68600 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r5/event_reply/PACKAGING_FILES.json | 2556 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r5/event_reply/README.zh-TW.md | 6631 | 台服 7.3 R5：事件回覆的原生狀態檢查與可重跑解碼器；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| legacy/r5/event_reply/data/EVENT_REPLY_DECODER_VALIDATION.json | 20883 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r5/event_reply/data/EVENT_REPLY_NATIVE_VALIDATION.json | 1593 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r5/event_reply/data/native_event_reply_instructions.json | 31058 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r5/event_reply/data/native_event_reply_sequence_cases.json | 5437 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r5/event_reply/data/OFFICIAL_EXE_REACQUISITION.json | 840 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r5/event_reply/sources/SOURCE_PINS.json | 1836 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r5/loot/BUILD_RECEIPT.json | 2383 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r5/loot/compendium_source_receipts.json | 8858 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r5/loot/FOLLOWUP_LEADS.json | 1144 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r5/loot/MODULE_VALIDATION.json | 8763 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r5/loot/NUMERICAL_VALIDATION.json | 8470 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r5/loot/official_fetch_receipts.json | 3220 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r5/loot/PACKAGING_FILES.json | 8474 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r5/loot/README.md | 14021 | R5：掉落資料、條件機率與可校正的單機模型；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| legacy/r5/loot/source_receipts.json | 5485 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r5/loot/data/DEEP_DUNGEON_SUMMARY.json | 568 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r5/loot/data/official_rules.json | 13783 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r5/loot/data/POOL_AUDIT_SUMMARY.json | 1662 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r5/loot/examples/estimate_model.json | 429 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r5/loot/examples/slot_bundle_simulation.synthetic.json | 1404 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r5/loot/schema/estimate_model.schema.json | 1733 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r5/loot/schema/opportunity.schema.json | 2188 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r5/loot/schema/simulation_model.schema.json | 2434 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r5/monsters/PACKAGING_FILES.json | 8950 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r5/monsters/README.md | 13953 | R5 怪物資料補充：261 身分還原、HP 情境表、保留樣本推估與施法／目標序列；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| legacy/r5/monsters/data/ESTIMATION_RECEIPT.json | 1900 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r5/monsters/data/MEMORY261_RECEIPT.json | 31022 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r5/monsters/data/TARGET_OBSERVATION_RECEIPT.json | 544 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r5/monsters/data/VALIDATION_RECEIPT.json | 2986 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r5/monsters/provenance/cactbot_logguide.md | 164829 | Log Lines and Triggers；文字線索 | OPEN | 有來源欄位/URL（未驗證） | True |
| legacy/r5/monsters/provenance/format_source_receipts.json | 1808 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r5/monsters/provenance/LICENSE_BossMod.txt | 1507 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r5/monsters/provenance/LICENSE_cactbot.txt | 12190 | 文字說明；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r5/monsters/provenance/LICENSE_OverlayPlugin_LICENSE.txt | 2317 | 文字說明；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r5/monsters/provenance/mappy_source_receipts.json | 2006 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r5/monsters/provenance/quest_source_deduplication.json | 1871 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r5/monsters/provenance/SOURCE_DISCOVERY_AUDIT.json | 2943 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r5/monsters/provenance/source_receipts.json | 1708 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r5/monsters/provenance/mappy/README.md | 687 | DEPRECATED；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r5/reviews/r5_protocol_review.json | 22944 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r5/reviews/REVIEW_RESOLUTIONS.json | 1348 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/ALL_DOWNLOADS.md | 2860 | R4／R5先前資料下載索引；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/COMPONENT_ASSEMBLY_RECEIPT.json | 1236 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/HANDOFF_CODEX_CLAUDE.zh-TW.md | 8348 | R6：交給本機 Codex／Claude 的實作交接；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| legacy/r6/INTEGRATION_VALIDATION.json | 7732 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r6/PACKAGE_MANIFEST.json | 503569 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/PREVIOUS_DELIVERABLES.json | 5018 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/R6_COVERAGE_DELTA.json | 31810 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r6/README.zh-TW.md | 2643 | FF14 台服7.3 R6補充包；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| legacy/r6/REPORT.zh-TW.md | 16691 | FF14 台服 7.3 R6：全內容缺口稽核與深挖補充；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/PACKAGING_FILES.json | 382249 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/README.zh-TW.md | 4608 | R6 台服全根表語義目錄；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| legacy/r6/catalog/data/CATALOG_VALIDATION.json | 1220 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r6/catalog/data/CONSTANTS_RECEIPT.json | 7343 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/catalog/data/DOMAIN_RULES.json | 2111 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/catalog/data/QUERY_VALIDATION.json | 82753 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/catalog/data/SCHEMA_COMPARISON_RECEIPT.json | 517 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/catalog/provenance/GLOBAL_LATER_SCHEMA_RECEIPT.json | 314 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/provenance/GLOBAL_SCHEMA_RECEIPT.json | 303 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/provenance/SOURCE_PINS.json | 644 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Achievement.json | 11143 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AchievementCategory.json | 2290 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AchievementHideCondition.json | 1856 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AchievementKind.json | 1592 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AchievementTarget.json | 1595 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Action.json | 17636 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ActionCastTimeline.json | 1730 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ActionCastVFX.json | 1446 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ActionCategory.json | 1393 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ActionComboRoute.json | 3616 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ActionComboRouteTransient.json | 1439 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ActionCostType.json | 1397 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ActionIndirection.json | 1994 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ActionInit.json | 1371 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ActionParam.json | 1565 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ActionProcStatus.json | 1467 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ActionSetting.json | 2559 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ActionTimeline.json | 5620 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ActionTimelineMove.json | 2391 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ActionTimelineReplace.json | 1777 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ActionTransient.json | 1417 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ActivityFeedButtons.json | 2184 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ActivityFeedCaptions.json | 1966 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ActivityFeedGroupCaptions.json | 1986 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ActivityFeedImages.json | 2206 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Addon.json | 1361 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AddonHudSize.json | 1949 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AddonLayout.json | 1947 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AddonParam.json | 1570 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AddonTalkParam.json | 2527 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AddonTransient.json | 1395 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AdvancedVibration.json | 2356 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Adventure.json | 4169 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AdventureExPhase.json | 2543 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AetherCurrent.json | 1454 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AetherCurrentCompFlgSet.json | 5636 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AetherialWheel.json | 2102 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Aetheryte.json | 6671 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AetheryteSystemDefine.json | 1613 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AetheryteTransient.json | 1415 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AirshipExplorationLevel.json | 1614 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AirshipExplorationLog.json | 1418 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AirshipExplorationParamType.json | 1440 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AirshipExplorationPart.json | 3136 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AirshipExplorationPoint.json | 3953 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AirshipSkyIsland.json | 2340 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AkatsukiNote.json | 3317 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AkatsukiNoteString.json | 1412 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AnimationLOD.json | 3385 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AnimaWeapon5.json | 3203 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AnimaWeapon5Param.json | 1676 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AnimaWeapon5PatternGroup.json | 1438 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AnimaWeapon5SpiritTalk.json | 1519 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AnimaWeapon5SpiritTalkParam.json | 1651 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AnimaWeapon5SpiritTalkType.json | 1440 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AnimaWeapon5TradeItem.json | 7308 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AnimaWeaponFUITalk.json | 1499 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AnimaWeaponFUITalkParam.json | 1635 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AnimaWeaponIcon.json | 2278 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AnimaWeaponItem.json | 4809 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AozAction.json | 1650 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AozActionTransient.json | 5648 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AOZArrangement.json | 1678 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AOZBoss.json | 1633 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AOZContent.json | 5795 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AOZContentBriefingBNpc.json | 6276 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AOZContentBriefingObject.json | 1636 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AOZReport.json | 1820 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AOZReportReward.json | 2348 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AOZScore.json | 1953 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AOZWeeklyReward.json | 1773 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AquariumFish.json | 2094 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AquariumWater.json | 1579 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ArchiveItem.json | 1829 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ArrayEventHandler.json | 7718 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/AttackType.json | 1376 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Attract.json | 2168 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Attributive.json | 9913 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BacklightColor.json | 1412 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Ballista.json | 3600 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Balloon.json | 1584 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BankaCraftWorks.json | 1853 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BankaCraftWorksSupply.json | 9973 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BannerBg.json | 3124 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BannerCondition.json | 6253 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BannerDecoration.json | 3156 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BannerDesignPreset.json | 2404 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BannerFacial.json | 2498 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BannerFrame.json | 3136 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BannerObtainHintType.json | 1425 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BannerPreset.json | 6591 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BannerTimeline.json | 3791 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BaseParam.json | 9338 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Battalion.json | 4029 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BattleLeve.json | 41907 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BattleLeveRule.json | 1388 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BeastRankBonus.json | 4597 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BeastReputationRank.json | 2068 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BeastTribe.json | 5471 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Behavior.json | 4553 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BehaviorMove.json | 1970 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BehaviorPath.json | 2390 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BenchmarkCutSceneTable.json | 2580 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BenchmarkOverrideEquipment.json | 7866 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BgcArmyAction.json | 2178 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BgcArmyActionTransient.json | 1423 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BGM.json | 2567 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BGMFade.json | 1824 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BGMFadeType.json | 1985 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BGMScene.json | 2206 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BGMSituation.json | 2482 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BGMSwitch.json | 2180 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BGMSystemDefine.json | 1403 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BNpcAnnounceIcon.json | 1416 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BNpcBase.json | 6843 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BNpcBasePopVfx.json | 1388 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BNpcCustomize.json | 6365 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BNpcName.json | 2728 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BNpcParts.json | 14422 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BNpcState.json | 4080 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Booster.json | 2133 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Buddy.json | 2861 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BuddyAction.json | 2384 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BuddyEquip.json | 4610 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BuddyItem.json | 2222 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BuddyRank.json | 1373 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/BuddySkill.json | 2401 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Cabinet.json | 2156 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CabinetCategory.json | 2058 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CabinetSubCategory.json | 1604 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Calendar.json | 14447 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Carry.json | 1924 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Channeling.json | 2362 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CharaCardBase.json | 3702 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CharaCardDecoration.json | 3534 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CharaCardDesignCategory.json | 1627 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CharaCardDesignPreset.json | 3804 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CharaCardDesignType.json | 3186 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CharaCardHeader.json | 3932 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CharaCardPlayStyle.json | 1816 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CharaMakeClassEquip.json | 2819 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CharaMakeCustomize.json | 2730 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CharaMakeName.json | 11484 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CharaMakeType.json | 760636 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ChatBubbleSampeTextList.json | 1439 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ChatBubbleType.json | 2542 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ChocoboRace.json | 1742 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ChocoboRaceAbility.json | 2291 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ChocoboRaceAbilityType.json | 1434 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ChocoboRaceCalculateParam.json | 1431 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ChocoboRaceChallenge.json | 1990 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ChocoboRaceItem.json | 1801 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ChocoboRaceRank.json | 2252 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ChocoboRaceRanking.json | 1402 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ChocoboRaceStatus.json | 1659 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ChocoboRaceTerritory.json | 1697 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ChocoboRaceTutorial.json | 3694 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ChocoboRaceWeather.json | 1737 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ChocoboTaxi.json | 2268 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ChocoboTaxiStand.json | 3610 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CircleActivity.json | 1793 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ClassJob.json | 12042 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ClassJobActionUI.json | 3019 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ClassJobActionUICategory.json | 1625 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ClassJobCategory.json | 10001 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ClassJobResident.json | 1397 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CollectablesRefine.json | 1814 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CollectablesShop.json | 4929 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CollectablesShopItem.json | 3404 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CollectablesShopItemGroup.json | 1455 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CollectablesShopRefine.json | 1851 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CollectablesShopRewardItem.json | 3261 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CollectablesShopRewardScrip.json | 2633 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CollisionIdPallet.json | 1783 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ColorFilter.json | 4302 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Colosseum.json | 1567 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ColosseumMatchRank.json | 1410 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Companion.json | 9232 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CompanionMove.json | 1394 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CompanionTransient.json | 4117 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CompanyAction.json | 2634 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CompanyCraftDraft.json | 3293 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CompanyCraftDraftCategory.json | 4246 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CompanyCraftManufactoryState.json | 1449 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CompanyCraftPart.json | 2722 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CompanyCraftProcess.json | 9407 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CompanyCraftSequence.json | 4973 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CompanyCraftSupplyItem.json | 1486 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CompanyCraftType.json | 1402 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CompanyLeve.json | 42179 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CompanyLeveRule.json | 1914 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CompleteJournal.json | 8766 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CompleteJournalCategory.json | 1970 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Completion.json | 2147 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Condition.json | 2338 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ConfigKey.json | 2798 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ContentAttributeRect.json | 26126 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ContentCloseCycle.json | 3699 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ContentDirectorBattleTalk.json | 2285 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ContentDirectorManagedSG.json | 1634 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ContentEffectiveTime.json | 1425 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ContentEntry.json | 1393 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ContentEventItem.json | 1473 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ContentExAction.json | 2109 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ContentFinderCondition.json | 21748 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ContentFinderConditionTransient.json | 1485 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ContentGauge.json | 3578 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ContentGaugeColor.json | 1874 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ContentMemberType.json | 6042 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ContentNpc.json | 1386 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ContentNpcTalk.json | 3557 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ContentRandomSelect.json | 1496 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ContentRewardCondition.json | 1424 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ContentRoulette.json | 11024 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ContentRouletteOpenRule.json | 1637 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ContentRouletteRoleBonus.json | 3621 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ContentsNote.json | 4139 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ContentsNoteCategory.json | 1612 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ContentsNoteLevel.json | 1404 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ContentsNoteRewardEurekaEXP.json | 1446 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ContentsTutorial.json | 3987 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ContentsTutorialPage.json | 1656 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ContentTalk.json | 1666 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ContentTalkParam.json | 2435 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ContentTodo.json | 2233 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ContentTourismConstruct.json | 3935 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ContentType.json | 2199 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ContentUICategory.json | 1411 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CraftAction.json | 6073 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CraftActionIndirection.json | 1794 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CraftLeve.json | 3704 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CraftLeveTalk.json | 9330 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CraftType.json | 1758 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Credit.json | 4021 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CreditBackImage.json | 2587 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CreditCast.json | 1380 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CreditDataSet.json | 2351 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CreditFont.json | 2891 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CreditList.json | 2489 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CreditListText.json | 1396 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CreditVersion.json | 1385 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CSBonusContent.json | 4158 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CSBonusContentIdentifier.json | 3951 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CSBonusContentType.json | 3952 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CSBonusMission.json | 1733 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CSBonusMissionType.json | 1403 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CSBonusSeason.json | 3910 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CSBonusTextData.json | 1397 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CurrencyScripConvert.json | 1992 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CustomTalk.json | 17780 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CustomTalkDefineClient.json | 1612 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CustomTalkNestHandlers.json | 1564 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CustomTalkResident.json | 1405 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CutActionTimeline.json | 2161 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Cutscene.json | 3110 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CutsceneActorSize.json | 2360 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CutsceneEventMotion.json | 3931 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CutSceneIncompQuest.json | 1483 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CutsceneMotion.json | 3428 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CutsceneName.json | 1396 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CutsceneWorkIndex.json | 1412 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CutScreenImage.json | 1764 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CuttingGrass.json | 2530 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/CycleTime.json | 1560 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DailySupplyItem.json | 6406 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DawnContent.json | 5184 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DawnContentParticipable.json | 1430 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DawnGrowMember.json | 3246 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DawnMember.json | 1568 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DawnMemberUIParam.json | 2009 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DawnQuestMember.json | 2559 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DeepDungeon.json | 11150 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DeepDungeon4GimmickEffect.json | 1654 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DeepDungeon4GimmickEffectTransient.json | 1674 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DeepDungeonBan.json | 2016 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DeepDungeonDanger.json | 2028 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DeepDungeonDemiclone.json | 3363 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DeepDungeonEquipment.json | 3373 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DeepDungeonFloorEffectUI.json | 1844 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DeepDungeonGrowData.json | 1414 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DeepDungeonHardModeItem.json | 1813 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DeepDungeonItem.json | 3610 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DeepDungeonLayer.json | 3051 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DeepDungeonMagicStone.json | 3373 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DeepDungeonMap5X.json | 2602 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DeepDungeonResident.json | 1412 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DeepDungeonRoom.json | 2501 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DeepDungeonStatus.json | 2028 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DefaultTalk.json | 6273 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DefaultTalkLipSyncType.json | 1513 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DeliveryQuest.json | 1451 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Description.json | 2699 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DescriptionPage.json | 7385 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DescriptionSection.json | 1751 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DescriptionStandAlone.json | 1416 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DescriptionStandAloneTransient.json | 1841 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DescriptionString.json | 1410 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DirectorSystemDefine.json | 1603 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DirectorType.json | 2363 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DisposalShop.json | 4673 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DisposalShopFilterType.json | 1433 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DisposalShopItem.json | 2529 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DomaStoryProgress.json | 1400 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DpsChallenge.json | 2834 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DpsChallengeOfficer.json | 8356 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DpsChallengeTransient.json | 1502 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DynamicEvent.json | 5072 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DynamicEventEnemyType.json | 1425 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DynamicEventManager.json | 1793 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DynamicEventSet.json | 1397 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DynamicEventSingleBattle.json | 1905 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DynamicEventType.json | 1649 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/DynamicEventUIType.json | 4890 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EmjAddon.json | 1370 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EmjCharaViewCamera.json | 2367 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EmjCostume.json | 2685 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EmjCostumeData.json | 1392 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EmjDani.json | 3492 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EmjVoiceNpc.json | 6877 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Emote.json | 7068 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EmoteCategory.json | 1395 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EmoteMode.json | 2904 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EmoteTransient.json | 1402 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ENpcBase.json | 45129 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ENpcDressUp.json | 1653 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ENpcDressUpDress.json | 17129 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ENpcResident.json | 3324 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EObj.json | 5132 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EObjName.json | 2728 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EquipRaceCategory.json | 3109 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EquipSlotCategory.json | 3847 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Error.json | 1358 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Eureka.json | 2130 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EurekaAetherItem.json | 2951 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EurekaAethernet.json | 1474 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EurekaDungeonPortal.json | 1413 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EurekaGrowData.json | 1412 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EurekaLogosMixerProbability.json | 1454 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EurekaMagiaAction.json | 1661 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EurekaMagiciteItem.json | 2035 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EurekaMagiciteItemType.json | 1429 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EurekaSphereElementAdjust.json | 1453 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EurekaStoryProgress.json | 1412 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EventAction.json | 2602 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EventCustomIconType.json | 13153 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EventExtraConditionSet.json | 1611 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EventGimmickPathMove.json | 2429 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EventIconPriority.json | 7463 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EventIconPriorityPair.json | 1443 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EventIconType.json | 2279 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EventItem.json | 4981 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EventItemCastTimeline.json | 1510 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EventItemCategory.json | 1788 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EventItemHelp.json | 1606 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EventItemTimeline.json | 1494 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EventMountGimmickPathMove.json | 2989 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EventPathMove.json | 3513 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EventSituationIconTooltip.json | 1637 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EventSystemDefine.json | 1596 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EventTutorial.json | 3952 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EventTutorialPage.json | 1806 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/EventVfx.json | 2324 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ExHotbarCrossbarIndexType.json | 4301 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ExportedGatheringPoint.json | 2267 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ExportedSG.json | 1380 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ExtraCommand.json | 1977 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ExVersion.json | 2460 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FashionCheckThemeCategory.json | 1439 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FashionCheckWeeklyTheme.json | 1431 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Fate.json | 25411 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FateEvent.json | 14657 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FateMode.json | 2258 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FateProgressUI.json | 2451 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FateRuleEx.json | 1376 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FateShop.json | 4429 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FateTokenType.json | 1460 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FCActivity.json | 2432 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FCActivityCategory.json | 1607 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FCAuthority.json | 1860 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FCAuthorityCategory.json | 1420 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FCChestName.json | 1571 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FCCrestSymbol.json | 1767 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FccShop.json | 8825 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FCDefine.json | 1364 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FCHierarchy.json | 1382 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FCProfile.json | 1565 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FCRank.json | 2739 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FCReputation.json | 2233 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FCRights.json | 2038 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Festival.json | 1744 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FGSAddon.json | 1371 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FGSStageUI.json | 2709 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FieldMarker.json | 2062 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FishingBaitParameter.json | 1481 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FishingNoteInfo.json | 2736 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FishingRecordType.json | 2675 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FishingRecordTypeTransient.json | 1464 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FishingSpot.json | 6996 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FishParameter.json | 4378 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FishParameterReverse.json | 1428 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FittingShop.json | 7370 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FittingShopCategory.json | 1605 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FittingShopCategoryItem.json | 1806 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FittingShopItemSet.json | 2943 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FollowMount.json | 4657 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Frontline.json | 5610 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Frontline01.json | 8150 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Frontline02.json | 6975 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Frontline03.json | 5799 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FurnitureCatalogCategory.json | 1818 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/FurnitureCatalogItemList.json | 1955 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GameConditionValueArray.json | 2768 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GameRewardObtainType.json | 1686 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GardeningSeed.json | 2437 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GathererCrafterLvAdjustTable.json | 2537 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GathererCrafterTool.json | 1620 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GathererReductionReward.json | 1631 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GatheringCondition.json | 1416 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GatheringExp.json | 1382 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GatheringItem.json | 3416 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GatheringItemLevelConvertTable.json | 1657 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GatheringItemPoint.json | 1506 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GatheringLeve.json | 5725 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GatheringLeveBNpcEntry.json | 3537 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GatheringLeveRoute.json | 7680 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GatheringLeveRule.json | 1404 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GatheringNotebookItem.json | 1423 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GatheringNotebookList.json | 29080 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GatheringPoint.json | 3647 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GatheringPointBase.json | 4032 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GatheringPointBonus.json | 2940 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GatheringPointBonusType.json | 1436 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GatheringPointName.json | 2771 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GatheringPointTransient.json | 1937 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GatheringRarePopTimeTable.json | 2422 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GatheringSubCategory.json | 2863 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GatheringType.json | 1819 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GcArmyCandidateCategory.json | 1435 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GcArmyCapture.json | 2729 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GcArmyCaptureTactics.json | 2527 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GcArmyEquipPreset.json | 2992 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GcArmyExpedition.json | 15559 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GcArmyExpeditionMemberBonus.json | 1767 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GcArmyExpeditionTrait.json | 3337 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GcArmyExpeditionTraitCond.json | 1444 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GcArmyExpeditionType.json | 1422 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GcArmyMember.json | 1576 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GcArmyMemberGrow.json | 57971 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GcArmyMemberGrowExp.json | 1414 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GcArmyProgress.json | 1775 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GcArmyTraining.json | 2373 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GCRankGridaniaFemaleText.json | 3177 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GCRankGridaniaMaleText.json | 3169 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GCRankLimsaFemaleText.json | 3165 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GCRankLimsaMaleText.json | 3157 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GCRankUldahFemaleText.json | 3165 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GCRankUldahMaleText.json | 3157 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GCScripShopCategory.json | 1864 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GCScripShopItem.json | 2127 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GCShop.json | 1432 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GCShopItemCategory.json | 1409 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GCSupplyDefine.json | 1388 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GCSupplyDuty.json | 17120 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GCSupplyDutyReward.json | 2222 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GeneralAction.json | 3220 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GFATE.json | 20855 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GFateClimbing.json | 1583 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GFateClimbing2.json | 1467 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GFateClimbing2Content.json | 1513 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GFateClimbing2TotemType.json | 1520 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GFateDance.json | 1562 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GFateHiddenObject.json | 1400 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GFateRideShooting.json | 1478 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GFateRoulette.json | 1384 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GFateStelth.json | 1573 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GFateType.json | 1368 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GilShop.json | 2956 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GilShopInfo.json | 1380 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GilShopItem.json | 3415 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GimmickAccessor.json | 3340 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GimmickBill.json | 1384 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GimmickJump.json | 2896 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GimmickRect.json | 3402 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GimmickTalk.json | 1778 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GimmickYesNo.json | 1779 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Glasses.json | 3978 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GlassesStyle.json | 6700 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GoldSaucerArcadeMachine.json | 9624 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GoldSaucerContent.json | 2070 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GoldSaucerTalk.json | 7721 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GoldSaucerTextData.json | 1410 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GrandCompany.json | 3173 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GrandCompanyRank.json | 3604 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GroupPoseCharacterShowPreset.json | 4050 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GroupPoseCharaStatus.json | 1413 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GroupPoseFrame.json | 2752 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GroupPoseStamp.json | 3442 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GroupPoseStampCategory.json | 1616 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GroupPoseStampFontColor.json | 2003 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GuardianDeity.json | 1795 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Guide.json | 1688 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GuidePage.json | 2158 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GuidePageString.json | 1401 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GuideTitle.json | 1567 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GuildleveAssignment.json | 3595 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GuildleveAssignmentCategory.json | 3438 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GuildleveAssignmentTalk.json | 8594 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GuildOrder.json | 4571 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GuildOrderGuide.json | 2350 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/GuildOrderOfficer.json | 2358 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HairMakeType.json | 250906 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HalloweenNpcSelect.json | 2744 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HouseRetainerPose.json | 1489 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HousingAethernet.json | 2177 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HousingAppeal.json | 1781 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HousingEmploymentNpcList.json | 2038 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HousingEmploymentNpcRace.json | 1429 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HousingExterior.json | 2224 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HousingFurniture.json | 4537 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HousingIndoorTerritory.json | 1415 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HousingInterior.json | 1959 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HousingLandSet.json | 64580 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HousingMapMarkerInfo.json | 2221 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HousingMateAuthority.json | 1413 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HousingMerchantPose.json | 1681 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HousingPileLimit.json | 2719 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HousingPlacement.json | 1397 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HousingPreset.json | 6898 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HousingRenovation.json | 2177 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HousingTrainingDoll.json | 1403 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HousingUnitedExterior.json | 3564 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HousingUnplacement.json | 1407 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HousingYardObject.json | 4292 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HowTo.json | 4731 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HowToCategory.json | 1395 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HowToPage.json | 2544 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Hud.json | 1734 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HudTransient.json | 1947 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HugeCraftworksNpc.json | 23448 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HugeCraftworksRank.json | 1798 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HWDAnnounce.json | 2026 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HWDCrafterSupply.json | 90647 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HWDCrafterSupplyReward.json | 1812 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HWDCrafterSupplyTerm.json | 1413 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HWDDevLayerControl.json | 1595 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HWDDevLevelUI.json | 1576 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HWDDevLevelWebText.json | 1603 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HWDDevLively.json | 1832 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HWDDevProgress.json | 1407 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HWDGathereInspectTerm.json | 1426 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HWDGathererInspection.json | 164668 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HWDGathererInspectionReward.json | 1640 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HWDInfoBoardArticle.json | 2266 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HWDInfoBoardArticleTransient.json | 1853 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HWDInfoBoardArticleType.json | 1429 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HWDInfoBoardBackNumber.json | 1806 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HWDLevelChangeDeception.json | 1498 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HWDSharedGroup.json | 1684 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/HWDSharedGroupControlParam.json | 1630 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/IconLanguage.json | 3082 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/IKDContentBonus.json | 2200 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/IKDFishParam.json | 1924 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/IKDPlayerMissionCondition.json | 1634 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/IKDRoute.json | 4015 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/IKDRouteTable.json | 1652 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/IKDSpot.json | 1971 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/IKDTimeDefine.json | 1388 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/InclusionShop.json | 10155 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/InclusionShopCategory.json | 1981 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/InclusionShopSeries.json | 1495 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/InclusionShopWelcom.json | 1787 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/InclusionShopWelcomText.json | 1431 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/IndividualWeather.json | 8498 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/InstanceContent.json | 17629 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/InstanceContentBuff.json | 1609 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/InstanceContentGuide.json | 1687 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/InstanceContentQICData.json | 1624 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/InstanceContentRewardItem.json | 1626 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/InstanceContentTextData.json | 1441 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/InstanceContentType.json | 3097 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Item.json | 23436 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ItemAction.json | 5722 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ItemActionTelepo.json | 1766 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ItemBarterCheck.json | 2007 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ItemBarterWarning.json | 1478 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ItemFood.json | 5063 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ItemLevel.json | 15860 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ItemOnceHqMasterpiece.json | 1627 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ItemRepairPrice.json | 1394 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ItemRepairResource.json | 1468 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ItemRetainerLevelUp.json | 1617 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ItemSearchCategory.json | 2459 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ItemSeries.json | 1379 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ItemSortCategory.json | 1398 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ItemSpecialBonus.json | 1402 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ItemStainCondition.json | 1477 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ItemUICategory.json | 1990 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/JigsawScore.json | 1945 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/JigsawTimeBonus.json | 5445 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Jingle.json | 1357 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/JobHudManual.json | 2663 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/JobHudManualPriority.json | 3390 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/JournalCategory.json | 2331 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/JournalGenre.json | 2075 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/JournalSection.json | 1798 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/KineDriverOffGroup.json | 2159 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Knockback.json | 2540 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/LegacyQuest.json | 2150 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Leve.json | 8497 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/LeveAssignmentType.json | 1625 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/LeveClient.json | 1385 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Level.json | 3729 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/LeveRewardItem.json | 5143 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/LeveRewardItemGroup.json | 6983 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/LeveString.json | 1395 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/LeveSystemDefine.json | 1593 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/LeveVfx.json | 1577 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/LFGExtensionContent.json | 1979 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/LinkRace.json | 1929 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/LivelyActorGroup.json | 2360 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/LiveMinigames.json | 1958 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/LiveMinigamesTerritoryType.json | 1436 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/LoadingImage.json | 1382 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/LoadingTips.json | 1770 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/LoadingTipsSub.json | 1394 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Lobby.json | 2318 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Lockon.json | 1557 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/LogFilter.json | 2714 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/LogKind.json | 1944 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/LogMessage.json | 2413 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/LootModeType.json | 1409 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/LotteryExchangeShop.json | 33101 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MacroIcon.json | 1578 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MacroIconRedirectOld.json | 1645 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MainCommand.json | 2641 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MainCommandCategory.json | 1603 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MandervilleWeaponEnhance.json | 4818 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Maneuvers.json | 1942 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ManeuversArmor.json | 3795 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Map.json | 5787 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MapCondition.json | 1920 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MapExclusive.json | 1572 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MapMarker.json | 3775 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MapMarkerRegion.json | 3502 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MapReplace.json | 3114 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MapSymbol.json | 1854 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MapTransientPvPMap.json | 1611 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MapType.json | 1436 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Marker.json | 1761 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MassivePcContent.json | 3516 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MassivePcContentBattleTalk.json | 2585 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MassivePcContentTextData.json | 1437 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MassivePcContentTodo.json | 2378 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MateAuthorityCategory.json | 1422 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Materia.json | 8636 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MateriaGrade.json | 3200 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MateriaJoinRate.json | 2880 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MateriaJoinRateGatherCraft.json | 2924 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MateriaParam.json | 4247 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/McGuffin.json | 1443 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/McGuffinUIData.json | 1796 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MiniGameRA.json | 5550 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MiniGameRANotes.json | 2538 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MiniGameTurnBreakAction.json | 3150 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MiniGameTurnBreakConst.json | 1419 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MiniGameTurnBreakEnemy.json | 8041 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MiniGameTurnBreakPop.json | 1983 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MiniGameTurnBreakPopOffset.json | 2756 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MiniGameTurnBreakStage.json | 3132 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MiniGameTurnBreakStatus.json | 2392 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MinionRace.json | 1377 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MinionRules.json | 1577 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MinionSkillType.json | 1398 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MinionStage.json | 1773 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MirageStoreSetItem.json | 4029 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MirageStoreSetItemLookup.json | 2522 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJIAnimals.json | 2743 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJIBuilding.json | 8165 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJIBuildingPlace.json | 2488 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJICraftworksObject.json | 4659 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJICraftworksObjectTheme.json | 1438 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJICraftworksPopularity.json | 27327 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJICraftworksPopularityType.json | 1445 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJICraftworksRankRatio.json | 1422 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJICraftworksSupplyDefine.json | 1623 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJICraftworksTension.json | 1415 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJICropSeed.json | 1960 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJIDisposalShopItem.json | 2259 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJIDisposalShopUICategory.json | 1448 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJIFarmPastureRank.json | 12161 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJIFunction.json | 2139 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJIGardenscaping.json | 2988 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJIGathering.json | 1485 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJIGatheringItem.json | 2591 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJIGatheringObject.json | 2332 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJIGatheringTool.json | 1400 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJIHudMode.json | 1972 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJIItemCategory.json | 1600 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJIItemPouch.json | 2166 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJIKeyItem.json | 1630 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJILandmark.json | 8507 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJILandmarkPlace.json | 2753 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJILivelyActor.json | 2474 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJIMinionPopAreas.json | 2307 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJIName.json | 2725 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJINekomimiRequest.json | 1977 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJIProgress.json | 5627 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJIRank.json | 2363 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJIRecipe.json | 4688 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJIRecipeMaterial.json | 1676 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJIStockyardManagementArea.json | 1965 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJIStockyardManagementTable.json | 1524 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJIText.json | 1371 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJIVillageAppearanceSG.json | 3757 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJIVillageAppearanceUI.json | 1826 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MJIVillageDevelopment.json | 4320 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MKDBNpcData.json | 1378 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MKDChain.json | 1553 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MKDData.json | 3691 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MKDGrowData.json | 1377 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MKDGrowDataSJob.json | 1393 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MKDLore.json | 2539 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MKDSupportJob.json | 4854 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MKDTrait.json | 2134 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MobHuntOrder.json | 2298 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MobHuntOrderType.json | 2378 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MobHuntReward.json | 2044 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MobHuntRewardCap.json | 1401 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MobHuntTarget.json | 2446 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ModelAttribute.json | 1395 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ModelChara.json | 5679 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ModelScale.json | 1381 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ModelSkeleton.json | 4498 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ModelState.json | 1647 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MonsterNote.json | 3473 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MonsterNoteTarget.json | 3576 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MotionTimeline.json | 2785 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MotionTimelineAdvanceBlend.json | 1637 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MotionTimelineBlendTable.json | 2429 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Mount.json | 12239 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MountAction.json | 2767 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MountCustomize.json | 9958 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MountFlyingCondition.json | 1480 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MountSpeed.json | 1822 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MountTransient.json | 1797 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MoveControl.json | 3109 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MoveTimeline.json | 3873 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MoveVfx.json | 1693 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MovieStaffList.json | 1985 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MovieSubtitle.json | 1586 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MovieSubtitle500.json | 1598 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MovieSubtitleVoyage.json | 1610 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MultipleHelp.json | 1768 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MultipleHelpPage.json | 1397 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MultipleHelpString.json | 1603 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MYCTemporaryItem.json | 2496 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MYCTemporaryItemUICategory.json | 1633 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/MYCWarResultNotebook.json | 3432 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/NotebookDivision.json | 4994 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/NotebookDivisionCategory.json | 1622 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/NotebookList.json | 1571 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/NotoriousMonster.json | 2111 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/NotoriousMonsterTerritory.json | 4062 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/NpcEquip.json | 10562 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/NpcYell.json | 4126 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Omen.json | 2327 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Omikuji.json | 2511 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/OmikujiGuidance.json | 1790 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/OnlineStatus.json | 2575 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/OpenContent.json | 10761 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/OpenContentCandidateName.json | 1434 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Opening.json | 18009 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/OpeningSystemDefine.json | 1604 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/OpenLuaUI.json | 1369 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Orchestrion.json | 1582 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/OrchestrionCategory.json | 2210 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/OrchestrionPath.json | 1397 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/OrchestrionUiparam.json | 1692 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Ornament.json | 4370 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/OrnamentAction.json | 2770 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/OrnamentCustomize.json | 2550 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/OrnamentCustomizeGroup.json | 7056 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/OrnamentTransient.json | 1410 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ParamGrow.json | 4144 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PartyContent.json | 8722 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PartyContentCutscene.json | 1685 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PartyContentTextData.json | 1424 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PartyContentTransient.json | 1427 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PatchMark.json | 3096 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Perform.json | 4274 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PerformGroup.json | 2500 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PerformGuideScore.json | 1794 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PerformTransient.json | 1409 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Permission.json | 21137 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Pet.json | 5239 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PetAction.json | 2897 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PetMirage.json | 13451 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PhysicsGroup.json | 5078 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PhysicsOffGroup.json | 4300 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PhysicsParameter.json | 1974 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PhysicsWind.json | 2364 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Picture.json | 1576 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PlaceName.json | 3561 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PlaceNameReplace.json | 1397 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PlantPotFlowerSeed.json | 3173 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Platform.json | 1368 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PlayerSearchLocation.json | 1608 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PlayerSearchSubLocation.json | 2590 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PointMenu.json | 1566 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PointMenuChoice.json | 3703 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PointMenuString.json | 1399 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PreHandler.json | 3133 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PreHandlerMovement.json | 1594 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PresetCamera.json | 4851 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PresetCameraAdjust.json | 4318 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PreviewableItems.json | 1398 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PublicContent.json | 5371 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PublicContentCutscene.json | 1754 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PublicContentTextData.json | 1438 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PublicContentType.json | 1405 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PvPAction.json | 2977 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PvPActionSort.json | 2385 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PvPBaseParamValue.json | 1774 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PvPInitialSelectActionTrait.json | 2198 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PvPRank.json | 1357 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PvPRankTransient.json | 2353 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PvPSelectAction.json | 1384 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PvPSelectTrait.json | 1783 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PvPSelectTraitTransient.json | 1422 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PvPSeries.json | 40628 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PvPSeriesLevel.json | 1382 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/PvPTrait.json | 1933 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QTE.json | 4075 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Quest.json | 361565 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestAcceptAdditionCondition.json | 2375 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestAdditionalToolIcon.json | 1430 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestAroundPlayerHide.json | 1804 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestAroundPlayerHideExt.json | 1433 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestBattle.json | 100915 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestBattleResident.json | 1416 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestBattleSystemDefine.json | 1621 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestChapter.json | 1721 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestClassJobReward.json | 8287 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestClassJobSupply.json | 3775 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestCustomTodo.json | 2930 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestDefineClient.json | 1737 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestDerivedClass.json | 1483 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestEffect.json | 4295 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestEffectDefine.json | 1484 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestEffectType.json | 1399 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestEquipModel.json | 1589 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestEventAreaEntranceInfo.json | 1955 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestHideReward.json | 1406 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestLinkMarker.json | 2369 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestLinkMarkerIcon.json | 1434 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestLinkMarkerSet.json | 2572 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestRecomplete.json | 1398 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestRedo.json | 17834 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestRedoChapter.json | 2357 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestRedoChapterUI.json | 3740 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestRedoChapterUICategory.json | 1640 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestRedoChapterUITab.json | 2040 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestRedoIncompChapter.json | 1510 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestRedoValidCustomTalk.json | 1435 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestRepeatFlag.json | 1494 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestRewardOther.json | 1618 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestSceneAbortCondition.json | 1435 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestSceneAbortConditionFlag.json | 1450 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestSceneAbortConditionType.json | 1637 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestSelectTitle.json | 1403 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestSetDefine.json | 1396 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestStatusParam.json | 1783 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestSubCommand.json | 5829 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuestSystemDefine.json | 1597 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuickChat.json | 2321 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/QuickChatTransient.json | 1423 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Race.json | 4070 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/RacingChocoboGrade.json | 1402 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/RacingChocoboItem.json | 2034 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/RacingChocoboName.json | 1406 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/RacingChocoboNameCategory.json | 1626 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/RacingChocoboNameInfo.json | 3277 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/RacingChocoboParam.json | 1407 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/RaidFinderParam.json | 1518 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ReactionEventObject.json | 1601 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ReactionEventObjectInfo.json | 1424 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/RecastNavimesh.json | 8114 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Recipe.json | 12256 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/RecipeLevelTable.json | 3371 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/RecipeLookup.json | 3224 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/RecipeNotebookList.json | 43557 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/RecipeSubCategory.json | 1592 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/RecommendContents.json | 2107 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Relic.json | 5330 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Relic3.json | 2549 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Relic3Materia.json | 2914 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Relic3Rate.json | 2887 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Relic3RatePattern.json | 1780 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Relic6Magicite.json | 1972 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/RelicItem.json | 5220 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/RelicMateria.json | 1383 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/RelicNote.json | 9756 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/RelicNoteCategory.json | 1598 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ReplaceAction.json | 6095 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Resident.json | 2289 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ResidentMotionType.json | 2747 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ResistanceWeaponAdjust.json | 3085 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/RetainerFortuneRewardRange.json | 1442 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/RetainerTask.json | 4222 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/RetainerTaskLvRange.json | 1587 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/RetainerTaskNormal.json | 3003 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/RetainerTaskParameter.json | 3618 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/RetainerTaskParameterLvDiff.json | 1628 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/RetainerTaskRandom.json | 1602 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/RideShooting.json | 27200 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/RideShootingScheduler.json | 2181 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/RideShootingTarget.json | 2360 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/RideShootingTargetScheduler.json | 2781 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/RideShootingTargetType.json | 2431 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/RideShootingTextData.json | 1421 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Role.json | 1394 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/RPParameter.json | 1899 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SatisfactionArbitration.json | 2152 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SatisfactionBonusGuarantee.json | 2412 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SatisfactionNpc.json | 22973 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SatisfactionSupply.json | 3337 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SatisfactionSupplyReward.json | 4687 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SatisfactionSupplyRewardExp.json | 1848 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ScenarioTree.json | 2748 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ScenarioTreeTips.json | 2045 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ScenarioTreeTipsClassQuest.json | 2642 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ScenarioType.json | 1580 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ScreenImage.json | 2044 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SE.json | 1342 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SEBattle.json | 1364 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SecretRecipeBook.json | 1651 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SecretRecipeBookGroup.json | 3465 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SequentialEvent.json | 69775 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SequentialEventMultipleRange.json | 1645 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SharlayanCraftWorks.json | 1869 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SharlayanCraftWorksSupply.json | 10533 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ShellFixedFromCommand.json | 5502 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Skirmish.json | 1363 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SkyIsland.json | 1367 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SkyIsland2.json | 1561 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SkyIsland2Mission.json | 6737 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SkyIsland2MissionDetail.json | 3580 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SkyIsland2MissionType.json | 1424 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SkyIsland2RangeType.json | 1406 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SkyIslandMapMarker.json | 4472 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SkyIslandSubject.json | 4666 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Snipe.json | 22708 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SnipeCollision.json | 2151 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SnipeElementId.json | 1387 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SnipeHitEvent.json | 2148 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SnipePerformanceCamera.json | 3140 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SnipeTalk.json | 2400 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SnipeTalkName.json | 1390 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SpearfishingComboTarget.json | 1819 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SpearfishingEcology.json | 1994 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SpearfishingItem.json | 3297 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SpearfishingItemReverse.json | 1439 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SpearfishingNotebook.json | 3780 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SpearfishingRecordPage.json | 2662 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SpearfishingSilhouette.json | 1425 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SpecialShop.json | 467906 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SpecialShopItemCategory.json | 1429 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Spectator.json | 9166 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Stain.json | 2568 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/StainTransient.json | 1717 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/StanceChange.json | 2285 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Status.json | 8628 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/StatusHitEffect.json | 1463 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/StatusLoopVFX.json | 3575 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Story.json | 464688 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/StorySystemDefine.json | 1597 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SubmarineExploration.json | 3817 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SubmarineExplorationLog.json | 1427 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SubmarineMap.json | 1591 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SubmarinePart.json | 3102 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SubmarineRank.json | 2552 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SubmarineSpecCategory.json | 1417 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SwitchTalk.json | 1574 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SwitchTalkVariation.json | 2194 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/SystemGraphicPreset.json | 8888 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TelepoRelay.json | 8268 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TerritoryAethernet.json | 1405 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TerritoryAetheryteList.json | 2376 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TerritoryChatRule.json | 2735 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TerritoryIntendedUse.json | 10662 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TerritoryType.json | 11341 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TerritoryTypeTelepo.json | 2045 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TerritoryTypeTransient.json | 1428 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TextCommand.json | 3578 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TextCommandParam.json | 1402 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TiltParam.json | 2329 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Title.json | 1956 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TofuBg.json | 1944 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TofuEditParam.json | 2161 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TofuObject.json | 5059 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TofuObjectCategory.json | 1990 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TofuPreset.json | 3880 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TofuPresetCategory.json | 1799 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TofuPresetObject.json | 2940 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TomestoneConvert.json | 2173 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Tomestones.json | 1377 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TomestonesItem.json | 1919 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TopicSelect.json | 5018 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Town.json | 1564 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TradeScreenImage.json | 2857 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Trait.json | 3323 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TraitRecast.json | 1890 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TraitTransient.json | 1410 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Transformation.json | 10164 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Treasure.json | 3563 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TreasureHuntRank.json | 3212 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TreasureHuntTexture.json | 1412 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TreasureModel.json | 1388 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TreasureSpot.json | 1849 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Tribe.json | 3076 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TriggerEffect.json | 2719 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TripleTriad.json | 9059 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TripleTriadCard.json | 2933 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TripleTriadCardObtain.json | 1688 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TripleTriadCardRarity.json | 1414 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TripleTriadCardResident.json | 5669 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TripleTriadCardType.json | 1411 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TripleTriadCompetition.json | 1424 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TripleTriadDefine.json | 1396 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TripleTriadResident.json | 1406 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TripleTriadRule.json | 2554 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TripleTriadTournament.json | 1984 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Tutorial.json | 3762 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TutorialDPS.json | 1632 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TutorialGimmick.json | 1648 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TutorialHealer.json | 1644 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/TutorialTank.json | 1636 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/UDS_Event.json | 10188 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/UDS_Object.json | 1373 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/UDS_Property.json | 1569 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/UDS_Stats.json | 1561 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/UIColor.json | 2889 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/UIColorPickerTable.json | 1785 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/UIConst.json | 1360 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/UILevelLookup.json | 1384 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ValentionSweetsMaterial.json | 1431 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ValentionSweetsRecipe.json | 4489 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Vase.json | 1553 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/VaseFlower.json | 2008 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/VFX.json | 1361 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/VVDData.json | 2702 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/VVDNotebookContents.json | 2030 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/VVDNotebookSeries.json | 4709 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/VVDRouteData.json | 1467 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/VVDVariantAction.json | 1467 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Warp.json | 4178 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WarpCondition.json | 3028 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WarpLogic.json | 7513 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WeaponTimeline.json | 1986 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/Weather.json | 2540 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WeatherGroup.json | 1656 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WeatherRate.json | 4816 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WeatherReportReplace.json | 1758 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WebGuidance.json | 2232 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WebURL.json | 1360 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WeddingBGM.json | 1640 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WeddingFlowerColor.json | 1789 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WeddingPlan.json | 5023 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WeeklyBingoMultipleOrder.json | 5493 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WeeklyBingoOrderData.json | 2882 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WeeklyBingoRewardData.json | 4221 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WeeklyBingoText.json | 1412 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WeeklyLotBonus.json | 25141 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WeeklyLotBonusThreshold.json | 2573 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSAchievement.json | 2375 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSAchievementDailyDefine.json | 3943 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSAchievementRewardItem.json | 1893 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSCosmoToolClass.json | 16123 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSCosmoToolCommonLevel.json | 1456 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSCosmoToolDataAmount.json | 30878 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSCosmoToolName.json | 2754 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSCosmoToolPassiveBuff.json | 1825 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSDevGrade.json | 4297 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSDevGradeBGSet.json | 9076 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSEmergencyInfo.json | 2527 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSEmergencyInfoText.json | 1441 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSEmergencyMission.json | 1595 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSEmergencyMissionGroup.json | 1533 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSEmergencyProblem.json | 2508 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSFateControl.json | 1808 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSFortunePatternUIColorSet.json | 1651 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSFortunePatternUIPlace.json | 9014 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSFortunePrizeGrade.json | 2003 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSFortuneSPPatternUIPlace.json | 9021 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSFunction.json | 6324 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSItemInfo.json | 2323 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSItemSubCategory.json | 1622 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSMechaEventData.json | 10542 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSMechaEventObject.json | 2386 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSMechaEventObjectGroup.json | 1452 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSMechaEventRewardUI.json | 2226 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSMechaFieldSearcher.json | 1630 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSMechaLivelyActorGroup.json | 2599 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSMissionInfo.json | 1984 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSMissionLotteryCond.json | 1438 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSMissionLotterySpecialCond.json | 1933 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSMissionMapMarker.json | 2005 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSMissionPromotionCondition.json | 1656 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSMissionRecipe.json | 2531 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSMissionReward.json | 4502 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSMissionSupplyItem.json | 2623 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSMissionText.json | 1418 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSMissionToDo.json | 5447 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSMissionToDoEvalutionItem.json | 1534 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSMissionToDoEvalutionRefin.json | 1850 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSMissionToDoSuccessType.json | 1462 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSMissionUnit.json | 6608 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSNextPlanetGuidance.json | 1635 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSParam.json | 1387 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSPioneeringTrail.json | 2000 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSPioneeringTrailString.json | 1880 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSPlanetSelect.json | 2185 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSPraiseHologram.json | 1996 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSPraiseUI.json | 1594 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSScoreList.json | 2164 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSSharedGroup.json | 2377 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSTerritoryInfo.json | 3864 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSText.json | 1387 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WKSZoneFloorCollision.json | 1438 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/World.json | 2395 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/WorldDCGroupType.json | 2166 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/XBMPet.json | 1355 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/XPVPGroupActivity.json | 1979 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/YardCatalogCategory.json | 1797 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/YardCatalogItemList.json | 1929 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/YKW.json | 3489 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ZoneSharedGroup.json | 7933 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/catalog/schema/ZoneTimeline.json | 1950 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/coverage/COMPLETION_POLICY.json | 2478 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r6/coverage/FUNCTIONAL_COVERAGE.csv | 37691 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/coverage/FUNCTIONAL_COVERAGE.json | 896521 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/coverage/functional_review.json | 47445 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r6/coverage/PRIOR_R4_COVERAGE_REFERENCE.json | 20908 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r6/coverage/REVIEWED_86_TASK_BASELINE.json | 853733 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r6/coverage/REVIEW_INTEGRATION.json | 314 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/coverage/RUNTIME_ACCEPTANCE_TEMPLATE.json | 574 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/encounters/PACKAGING_FILES.json | 13745 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r6/encounters/README.zh-TW.md | 16363 | R6：副本證據分母、NPC 隊伍組成與機制分配；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| legacy/r6/encounters/requirements-rebuild.txt | 197 | Regular query.py and tools/verify.py need only Python standard library.；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/encounters/VALIDATION_RECEIPT.json | 3302 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r6/encounters/data/census_validation.json | 659 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/encounters/data/cfc_coverage.csv | 77905 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/encounters/data/coverage_metrics.json | 15651 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r6/encounters/data/dawn_native_instructions.json | 16754 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/encounters/data/dawn_native_validation.json | 1610 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r6/encounters/data/module_namespace_rules.json | 9162 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r6/encounters/data/offline_validation.json | 11635 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/encounters/data/schema_column_bindings.json | 512321 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/encounters/examples/assignment_counterexample.json | 883 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/encounters/examples/party_blocked_tank.json | 230 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/encounters/provenance/audit_input_sources.json | 2498 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/encounters/provenance/mechanics_snapshot_pins.json | 4101 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/encounters/provenance/official_references.json | 699 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/encounters/provenance/SOURCES.json | 4489 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/encounters/provenance/table_sources.json | 10057 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/encounters/provenance/bossmod/bossmod_current_LICENSE.txt | 1507 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/encounters/provenance/bossmod/bossmod_global73_LICENSE.txt | 1507 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/encounters/provenance/bossmod/reborn_current_LICENSE.txt | 1506 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/encounters/provenance/bossmod/reborn_global73_LICENSE.txt | 1506 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/encounters/provenance/bossmod/receipts.json | 1553 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r6/encounters/provenance/schema/ActionTimeline.yml | 535 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/encounters/provenance/schema/ContentFinderCondition.yml | 2851 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/encounters/provenance/schema/ContentMemberType.yml | 1120 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/encounters/provenance/schema/ContentNpc.yml | 44 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/encounters/provenance/schema/ContentNpcTalk.yml | 157 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/encounters/provenance/schema/ContentTalk.yml | 134 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/encounters/provenance/schema/ContentTalkParam.yml | 189 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/encounters/provenance/schema/ContentType.yml | 168 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/encounters/provenance/schema/DawnContent.yml | 502 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/encounters/provenance/schema/DawnContentParticipable.yml | 57 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/encounters/provenance/schema/DawnGrowMember.yml | 279 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/encounters/provenance/schema/DawnMember.yml | 63 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/encounters/provenance/schema/DawnMemberUIParam.yml | 145 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/encounters/provenance/schema/DawnQuestMember.yml | 287 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/encounters/provenance/schema/ENpcResident.yml | 264 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/encounters/provenance/schema/Quest.yml | 5660 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/encounters/provenance/schema/QuestBattle.yml | 293 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/faux/PACKAGING_FILES.json | 5855 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r6/faux/README.md | 5518 | R6：幻巧拼圖／Faux Hollows 的 UI 與盤面資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| legacy/r6/faux/VALIDATION_RECEIPT.json | 1434 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r6/faux/data/CATALOG_RELATION.json | 576 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/faux/data/PATTERN_METRICS.json | 1443 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r6/faux/data/RULES_AND_GAPS.json | 2753 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r6/faux/data/TW_UI_CONTRACT.json | 1468 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/faux/provenance/FFCS_SOURCE_PIN.json | 544 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/faux/provenance/SELECTED_FILES.json | 3144 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r6/faux/provenance/SOLVER_SOURCE_PINS.json | 1230 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r6/faux/provenance/WEB_SOURCES.json | 652 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r6/faux/provenance/joshua/README.md | 9880 | Faux Hollows Solver；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r6/faux/provenance/joshua/docs/solve-methods/solve_approaches.md | 7909 | Statistical Data Collection；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/faux/provenance/joshua/scripts/load-community-data/README.md | 713 | Usage；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r6/faux/provenance/sturalke/README.md | 384 | Faux Hollows Solver；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r6/navigation/native_semantic_review.json | 104921 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/navigation/native_semantic_review.md | 9488 | ZoneSharedGroup：台服原生條件語義獨立覆核；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r6/navigation/PACKAGING_FILES.json | 3715 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r6/navigation/README.zh-TW.md | 5110 | R6 導航、碰撞與任務進度地形補充；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| legacy/r6/navigation/data/CONTRACT_VALIDATION.json | 1124 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/navigation/data/NAVIGATION_CONTRACTS.json | 3349 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r6/navigation/data/NAVIGATION_RECEIPT.json | 586 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/navigation/data/zone_aether_native_validation.json | 3110 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/navigation/data/zone_selector_native_instructions.json | 21340 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/navigation/data/zone_selector_native_validation.json | 765 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/navigation/provenance/SOURCE_PIN.json | 335 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/production/BUILD_RECEIPT.json | 2577 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/CRAFTING_EVENT_CONTRACT.json | 2831 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/CRAFT_CONDITION_MODELS.json | 4141 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/CRAFT_STATE_FIELDS.json | 5195 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/EVIDENCE.json | 1859 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r6/production/FISH_BUILD_RECEIPT.json | 899 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r6/production/FISH_CROSS_SOURCE_CONFLICTS.json | 11276 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r6/production/FISH_EXCLUSIONS.json | 3177 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r6/production/FISH_INTERNAL_SOURCE_CONFLICTS.json | 1973 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/FISH_SINGLE_SOURCE_FIELDS.json | 1782 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/GAPS.json | 4375 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r6/production/GATHERBUDDY_BUILD_RECEIPT.json | 3277 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/GATHERBUDDY_EXCLUSIONS.json | 3 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/METRICS.json | 8311 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r6/production/PACKAGING_FILES.json | 53235 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r6/production/QUERY_COMPLETENESS_VALIDATION.json | 4278 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/README.md | 17042 | R6：台服 7.3 生產、採集與釣魚補充；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| legacy/r6/production/requirements-build.txt | 14 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/selected_sheets.json | 1281 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/SOURCE_TABLES.json | 48244 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r6/production/VALIDATION.json | 35436 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r6/production/data/fish_source_refs.json | 222090 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r6/production/data/production_classes.json | 13685 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/examples/actions.json | 633 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/examples/calc.json | 613 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/examples/CLI_RECEIPT.json | 2069 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/examples/collectable.json | 1898 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/examples/fish.json | 6081 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/production/examples/gather.json | 5371 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r6/production/examples/quest_fish_EventItem.json | 1996 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r6/production/examples/recipe.json | 3029 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r6/production/examples/table.json | 448 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/examples/weather.json | 601 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/Action.json | 13241 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/ClassJob.json | 8701 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/ClassJobCategory.json | 6786 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/CollectablesRefine.json | 934 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/CollectablesShop.json | 3444 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/CollectablesShopItem.json | 2176 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/CollectablesShopItemGroup.json | 631 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/CollectablesShopRefine.json | 938 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/CollectablesShopRewardItem.json | 1968 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/CollectablesShopRewardScrip.json | 1487 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/CraftAction.json | 4301 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/CraftActionIndirection.json | 906 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/CraftLeve.json | 2422 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/CraftLeveTalk.json | 6424 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/CraftType.json | 898 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/EventItem.json | 3316 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/ExportedGatheringPoint.json | 1263 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/FishingBaitParameter.json | 691 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/FishingNoteInfo.json | 1640 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/FishingRecordType.json | 1574 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/FishingRecordTypeTransient.json | 654 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/FishingSpot.json | 4948 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/FishParameter.json | 2914 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/FishParameterReverse.json | 638 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/GathererCrafterLvAdjustTable.json | 1496 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/GatheringCondition.json | 624 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/GatheringExp.json | 616 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/GatheringItem.json | 2171 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/GatheringItemLevelConvertTable.json | 784 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/GatheringItemPoint.json | 709 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/GatheringLeve.json | 4001 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/GatheringLeveBNpcEntry.json | 2170 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/GatheringLeveRoute.json | 5676 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/GatheringLeveRule.json | 623 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/GatheringNotebookItem.json | 630 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/GatheringNotebookList.json | 22986 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/GatheringPoint.json | 2398 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/GatheringPointBase.json | 2769 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/GatheringPointBonus.json | 1786 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/GatheringPointBonusType.json | 629 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/GatheringPointName.json | 1606 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/GatheringPointTransient.json | 1031 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/GatheringRarePopTimeTable.json | 1352 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/GatheringSubCategory.json | 1740 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/GatheringType.json | 938 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/GCSupplyDuty.json | 12913 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/GCSupplyDutyReward.json | 1231 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/HWDCrafterSupply.json | 72887 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/Item.json | 17919 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/Map.json | 3985 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/PlaceName.json | 2223 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/Recipe.json | 9069 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/RecipeLevelTable.json | 2071 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/RecipeLookup.json | 2094 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/RecipeNotebookList.json | 34300 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/RecipeSubCategory.json | 765 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/SatisfactionSupply.json | 2082 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/SecretRecipeBook.json | 821 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/SharlayanCraftWorksSupply.json | 7459 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/SpearfishingComboTarget.json | 913 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/SpearfishingEcology.json | 1047 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/SpearfishingItem.json | 2090 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/SpearfishingItemReverse.json | 641 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/SpearfishingNotebook.json | 2404 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/SpearfishingRecordPage.json | 1554 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/SpearfishingSilhouette.json | 632 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/TerritoryType.json | 8304 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/Weather.json | 1471 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/schema/WeatherRate.json | 3261 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/artisan_archive_receipt.json | 327 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/production/source/fish_archive_receipt.json | 324 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r6/production/source/gatherbuddy_archive_receipt.json | 270 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r6/production/source/artisan/LICENCE.md | 1494 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/artisan/PINS.json | 1822 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r6/production/source/artisan/STATE_PIN.json | 351 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r6/production/source/fish/PINS.json | 2343 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r6/production/source/gatherbuddy/PINS.json | 17224 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/production/source/schema/Action.yml | 3321 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/ClassJob.yml | 1759 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/ClassJobCategory.yml | 724 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/CollectablesRefine.yml | 118 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/CollectablesShop.yml | 259 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/CollectablesShopItem.yml | 506 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/CollectablesShopItemGroup.yml | 74 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/CollectablesShopRefine.yml | 122 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/CollectablesShopRewardItem.yml | 285 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/CollectablesShopRewardScrip.yml | 212 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/CraftAction.yml | 1015 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/CraftActionIndirection.yml | 94 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/CraftLeve.yml | 327 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/CraftLeveTalk.yml | 782 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/CraftType.yml | 103 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/EventItem.yml | 582 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/ExportedGatheringPoint.yml | 175 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/FishingBaitParameter.yml | 85 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/FishingNoteInfo.yml | 300 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/FishingRecordType.yml | 267 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/FishingRecordTypeTransient.yml | 92 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/FishingSpot.yml | 626 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/FishParameter.yml | 609 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/FishParameterReverse.yml | 54 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/GathererCrafterLvAdjustTable.yml | 319 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/GatheringCondition.yml | 67 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/GatheringExp.yml | 41 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/GatheringItem.yml | 404 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/GatheringItemLevelConvertTable.yml | 90 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/GatheringItemPoint.yml | 132 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/GatheringLeve.yml | 565 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/GatheringLeveBNpcEntry.yml | 267 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/GatheringLeveRoute.yml | 258 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/GatheringLeveRule.yml | 66 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/GatheringNotebookItem.yml | 55 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/GatheringNotebookList.yml | 174 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/GatheringPoint.yml | 514 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/GatheringPointBase.yml | 252 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/GatheringPointBonus.yml | 299 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/GatheringPointBonusType.yml | 72 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/GatheringPointName.yml | 221 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/GatheringPointTransient.yml | 186 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/GatheringRarePopTimeTable.yml | 136 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/GatheringSubCategory.yml | 351 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/GatheringType.yml | 129 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/GCSupplyDuty.yml | 274 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/GCSupplyDutyReward.yml | 173 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/HWDCrafterSupply.yml | 1037 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/Item.yml | 4559 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/Map.yml | 781 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/PlaceName.yml | 319 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/Recipe.yml | 1663 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/RecipeLevelTable.yml | 293 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/RecipeLookup.yml | 435 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/RecipeNotebookList.yml | 154 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/RecipeSubCategory.yml | 70 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/SatisfactionSupply.yml | 374 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/SecretRecipeBook.yml | 115 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/SharlayanCraftWorksSupply.yml | 437 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/SpearfishingComboTarget.yml | 97 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/SpearfishingEcology.yml | 110 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/SpearfishingItem.yml | 433 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/SpearfishingItemReverse.yml | 57 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/SpearfishingNotebook.yml | 430 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/SpearfishingRecordPage.yml | 223 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/SpearfishingSilhouette.yml | 56 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/TerritoryType.yml | 1845 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/Weather.yml | 184 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/production/source/schema/WeatherRate.yml | 175 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/tools/release_workspace/README.md | 240 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/world/PACKAGING_FILES.json | 21288 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/README.md | 13486 | R6：台服 7.3 持久世界、僱員與物品操作補充包；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| legacy/r6/world/selected_sheets.json | 937 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/world/data/BUILD_RECEIPT.json | 949 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r6/world/data/FEATURE_GAPS.json | 10976 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r6/world/data/official_rules.json | 2795 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/data/storage_membership.json | 91058 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/world/examples/outfit_45094_nq.json | 117 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/world/provenance/AUTHOR_SOURCE_FILES.json | 1482 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/provenance/AUTORETAINER_SOURCE.json | 406 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/provenance/CSV_RECEIPTS.json | 14701 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/provenance/LATER_SCHEMA_HOUSING_HINTS.json | 109958 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/provenance/OFFICIAL_SOURCES.json | 6082 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/provenance/PLOT_BINDING_NEGATIVE_RESULT.json | 979 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/provenance/SCHEMA_SOURCE.json | 307 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/provenance/TW_TABLE_RECEIPTS.json | 34234 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/provenance/author_source/LICENCE.md | 1494 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r6/world/schema/BaseParam.json | 7317 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/Cabinet.json | 1560 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/CabinetCategory.json | 1438 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/CabinetSubCategory.json | 1051 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/ClassJob.json | 9715 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/ClassJobCategory.json | 7756 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/FurnitureCatalogCategory.json | 1219 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/FurnitureCatalogItemList.json | 1365 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/HousingAppeal.json | 1207 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/HousingEmploymentNpcList.json | 1448 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/HousingEmploymentNpcRace.json | 868 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/HousingExterior.json | 1585 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/HousingFurniture.json | 3547 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/HousingIndoorTerritory.json | 898 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/HousingInterior.json | 1356 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/HousingLandSet.json | 53662 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/HousingMapMarkerInfo.json | 1571 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/HousingMateAuthority.json | 862 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/HousingMerchantPose.json | 1127 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/HousingPileLimit.json | 1975 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/HousingPlacement.json | 852 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/HousingPreset.json | 5592 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/HousingRenovation.json | 1560 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/HousingTrainingDoll.json | 890 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/HousingUnitedExterior.json | 2769 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/HousingUnplacement.json | 860 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/HousingYardObject.json | 3302 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/Item.json | 19674 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/ItemRepairPrice.json | 762 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/ItemRepairResource.json | 827 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/ItemStainCondition.json | 963 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/Materia.json | 6898 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/MateriaGrade.json | 2257 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/MateriaJoinRate.json | 2125 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/MateriaJoinRateGatherCraft.json | 2147 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/MateriaParam.json | 3233 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/MirageStoreSetItem.json | 3166 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/MirageStoreSetItemLookup.json | 1859 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/RetainerFortuneRewardRange.json | 916 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/RetainerTask.json | 3273 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/RetainerTaskLvRange.json | 1038 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/RetainerTaskNormal.json | 2247 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/RetainerTaskParameter.json | 2717 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/RetainerTaskParameterLvDiff.json | 1067 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/RetainerTaskRandom.json | 1052 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/Stain.json | 1859 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/schema/StainTransient.json | 1167 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r6/world/validation/METRICS.json | 1254 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r6/world/validation/VALIDATION.json | 30941 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r7/ALL_DOWNLOADS.md | 5138 | FF14台服7.3資料包總索引；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/FIX_CANDIDATES.json | 20324 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r7/HANDOFF_CODEX_CLAUDE.zh-TW.md | 10164 | 給本機 Codex／Claude：接續修復現有 FF14 台服單機伺服器；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| legacy/r7/INTEGRATION_VALIDATION.json | 40332 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r7/PACKAGE_MANIFEST.json | 63811 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/PREVIOUS_DELIVERABLES.json | 6733 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/R7_COVERAGE_DELTA.json | 6272 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/README.zh-TW.md | 3102 | FF14 台服 7.3：R7 原件逐項判讀與可攜實作；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| legacy/r7/REPORT.zh-TW.md | 27828 | FF14 台服7.3：R7原檔判讀、事件協定與內容修復資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| legacy/r7/STAGING_RECEIPT.json | 1605 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/coverage/COMPLETION_POLICY.json | 2538 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r7/coverage/FUNCTIONAL_COVERAGE.csv | 23446 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r7/coverage/FUNCTIONAL_COVERAGE.json | 907258 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/coverage/PROGRESS_DELTA.json | 271 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/cutscene/PACKAGING_FILES.json | 3123 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/cutscene/README.zh-TW.md | 11286 | R7：副本過場原 Lua → 原生通知 → 指令與客戶端狀態；文字線索 | OPEN | 有來源欄位/URL（未驗證） | True |
| legacy/r7/cutscene/data/LUA_NATIVE_TRACE_VALIDATION.json | 615 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/cutscene/data/native_instructions.json | 83311 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/cutscene/data/NATIVE_VALIDATION.json | 3120 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r7/cutscene/data/OWNER_PROOF.json | 10312 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/cutscene/data/PORTABLE_VALIDATION.json | 9314 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/cutscene/provenance/SOURCE_PIN.json | 3599 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/duties/PACKAGING_FILES.json | 9204 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/duties/README.zh-TW.md | 23157 | R7：14 行會令、原始 Lua 演出流程與原生結算介面；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| legacy/r7/duties/data/controller_binding_receipt.json | 351 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/duties/data/controller_extraction_receipt.json | 5618 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r7/duties/data/controller_reacquisition_receipt.json | 10413 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/duties/data/controller_resolution_receipt.json | 392 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/duties/data/guildhest_build_receipt.json | 1556 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/duties/data/native_reward_instruction_contracts.json | 5196 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/duties/data/native_reward_probe_receipt.json | 1105 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/duties/data/observed_monster_join_receipt.json | 880 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/duties/data/original_lua_vm_receipt.json | 6845 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/duties/data/validation_receipt.json | 5034 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/event_receive/CORRECTIONS.json | 997 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/event_receive/PACKAGING_FILES.json | 4452 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/event_receive/README.zh-TW.md | 12343 | 台服 7.3：19 種 S2C 事件回覆的接收邊界與修正版 codec；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| legacy/r7/event_receive/requirements-native.txt | 31 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/event_receive/VALIDATION.json | 643 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/event_receive/data/common_consumer_code.json | 101728 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/event_receive/data/COMMON_CONSUMER_NATIVE_VALIDATION.json | 829 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r7/event_receive/data/native_code.json | 90459 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/event_receive/data/native_metadata.json | 30637 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r7/event_receive/data/NATIVE_VALIDATION.json | 1337 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r7/event_receive/data/request_api_companion_receipt.json | 863 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r7/event_receive/provenance/SOURCE_PINS.json | 3596 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/inference/PROVISIONAL_RULES.json | 2975 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/PACKAGING_FILES.json | 30581 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/README.zh-TW.md | 23912 | 台服 FF14 7.3：大國防聯軍、分隊特殊晉升與修理規則補充；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| legacy/r7/progression/data/army_initialized_constants.json | 6558 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/progression/data/army_lua_constants.json | 403033 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r7/progression/data/army_text_facts.json | 3793 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/data/lua_constants.json | 217575 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r7/progression/data/repair_float32_rational_differences.json | 299279 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/progression/data/special_promotion_contracts.json | 19468 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/progression/data/SUPPLY_SLOT_MAPPING.json | 2679 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/progression/provenance/ARMY_DISPATCH_FUNCTIONS.json | 58627 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/progression/provenance/ARMY_INHERITED_EVENTHANDLER_CONSTANTS.json | 9155 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r7/progression/provenance/ARMY_LUA_CONSTANT_PINS.json | 2018 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/progression/provenance/ARMY_LUA_NATIVE_CONSTANT_REGISTRATIONS.json | 29889 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/progression/provenance/ARMY_NATIVE_FUNCTIONS.json | 28945 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/progression/provenance/ARMY_REACQUIRE_SELECTION.json | 10646 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r7/progression/provenance/ARMY_TABLE_PINS.json | 21430 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/provenance/ARMY_TEXT_REACQUISITION.json | 99486 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/provenance/FFCS_PINS.json | 5357 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/provenance/INHERITED_EVENTHANDLER_CONSTANTS.json | 3702 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r7/progression/provenance/LUA_CONSTANT_PINS.json | 2290 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/progression/provenance/LUA_NATIVE_CONSTANT_REGISTRATIONS.json | 17483 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/progression/provenance/LUA_REACQUIRE_SELECTION.json | 14140 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r7/progression/provenance/LUA_SOURCE_RECEIPT.json | 2660 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/progression/provenance/NATIVE_FUNCTIONS.json | 38300 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/progression/provenance/PRIMARY_SOURCES.json | 1049 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/provenance/PROMOTION_NATIVE_FUNCTIONS.json | 23033 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/progression/provenance/REPAIR_STATIC_CONTRACTS.json | 54471 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/progression/provenance/TABLE_PINS.json | 331443 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/provenance/army_original_lua/REACQUISITION_RECEIPT.json | 17162 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/provenance/original_lua/REACQUISITION_RECEIPT.json | 21017 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/provenance/schemas/BgcArmyAction.json | 2178 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/provenance/schemas/BgcArmyActionTransient.json | 1423 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/provenance/schemas/GcArmyCandidateCategory.json | 1435 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/provenance/schemas/GcArmyCapture.json | 2729 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/provenance/schemas/GcArmyCaptureTactics.json | 2527 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/provenance/schemas/GcArmyEquipPreset.json | 2992 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/provenance/schemas/GcArmyExpedition.json | 15559 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/provenance/schemas/GcArmyExpeditionMemberBonus.json | 1767 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/provenance/schemas/GcArmyExpeditionTrait.json | 3337 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/provenance/schemas/GcArmyExpeditionTraitCond.json | 1444 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/provenance/schemas/GcArmyExpeditionType.json | 1422 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/provenance/schemas/GcArmyMember.json | 1576 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/provenance/schemas/GcArmyMemberGrow.json | 57971 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/provenance/schemas/GcArmyMemberGrowExp.json | 1414 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/provenance/schemas/GcArmyProgress.json | 1775 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/provenance/schemas/GcArmyTraining.json | 2373 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/schema/BNpcBase.json | 6843 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/schema/BNpcName.json | 2728 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/schema/ClassJob.json | 12042 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/schema/CompanyLeve.json | 42179 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/schema/CompanyLeveRule.json | 1914 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/schema/EventItem.json | 4981 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/schema/FCDefine.json | 1364 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/schema/GCRankGridaniaFemaleText.json | 3177 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/schema/GCRankGridaniaMaleText.json | 3169 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/schema/GCRankLimsaFemaleText.json | 3165 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/schema/GCRankLimsaMaleText.json | 3157 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/schema/GCRankUldahFemaleText.json | 3165 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/schema/GCRankUldahMaleText.json | 3157 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/schema/GCScripShopCategory.json | 1864 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/schema/GCScripShopItem.json | 2127 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/schema/GCSupplyDefine.json | 1388 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/schema/GCSupplyDuty.json | 17120 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/schema/GCSupplyDutyReward.json | 2222 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/schema/GrandCompany.json | 3173 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/schema/GrandCompanyRank.json | 3604 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/schema/Item.json | 23436 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/schema/ItemRepairPrice.json | 1394 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/schema/ItemRepairResource.json | 1468 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/schema/Leve.json | 8497 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/schema/LeveAssignmentType.json | 1625 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/schema/Level.json | 3729 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/schema/PlaceName.json | 3561 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/schema/Quest.json | 361565 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/schema/Recipe.json | 12256 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/validation/ARMY_DISPATCH_RECEIPT.json | 822 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/progression/validation/ARMY_LUA_RECEIPT.json | 6829 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/progression/validation/ARMY_NATIVE_RECEIPT.json | 777 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/progression/validation/BUILD_METRICS.json | 1173 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r7/progression/validation/NATIVE_RECEIPT.json | 1142 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/progression/validation/ORIGINAL_LUA_RECEIPT.json | 5221 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/progression/validation/PORTABLE_RECEIPT.json | 970 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/progression/validation/PROMOTION_NATIVE_RECEIPT.json | 1314 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/protocol/PACKAGING_FILES.json | 6345 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| legacy/r7/protocol/README.zh-TW.md | 11657 | R7：任務與過場的原生事件請求、Lua 參數選路、共用指令；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| legacy/r7/protocol/data/EVENT_REQUEST_NATIVE_VALIDATION.json | 1377 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r7/protocol/data/FUNCTION_REGISTRATION_NATIVE_VALIDATION.json | 408 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/protocol/data/FUNCTION_REGISTRATION_RECEIPT.json | 2455 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r7/protocol/data/GENERAL_COMMAND_NATIVE_VALIDATION.json | 358 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r7/protocol/data/LUA_REQUEST_SELECTION_VALIDATION.json | 814 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r7/protocol/data/native_event_request_instructions.json | 52744 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/protocol/data/native_general_command_instructions.json | 5386 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/protocol/data/native_lua_request_instructions.json | 44701 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/protocol/data/native_special_script_api_instructions.json | 17190 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r7/protocol/data/PORTABLE_VALIDATION.json | 450 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/protocol/data/SPECIAL_SCRIPT_API_VALIDATION.json | 863 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r7/protocol/examples/blocked_without_send.json | 75 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/protocol/examples/lua_mixed.json | 152 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/protocol/examples/repair_command.json | 73 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/protocol/examples/yield_chocobo_name.json | 99 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/protocol/examples/yield_numbers.json | 116 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/protocol/provenance/OFFICIAL_EXE_REACQUISITION.json | 840 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/protocol/provenance/SOURCE_PIN.json | 869 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/world_native/PACKAGING_FILES.json | 4125 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/world_native/README.zh-TW.md | 14835 | R7：台服原生世界條件、任務來源及場景重算；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| legacy/r7/world_native/data/native_instructions.json | 180277 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/world_native/data/NATIVE_VALIDATION.json | 22552 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| legacy/r7/world_native/data/PORTABLE_VALIDATION.json | 3910 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/world_native/data/REDO_CONDITIONAL_VALIDATION.json | 8181 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/world_native/data/story_progress_orders.json | 5722 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| legacy/r7/world_native/data/TABLE_RECEIPT.json | 3571 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| legacy/r7/world_native/provenance/SOURCE_PIN.json | 4293 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/combat_native/HOST_INTEGRATION.json | 3061 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/combat_native/MANIFEST.json | 26159 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/combat_native/PACKAGING_FILES.json | 6076 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/combat_native/README.zh-TW.md | 18552 | R10：台服 7.3 戰鬥成本、技能條件、冷卻與量表消費端；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| modules/combat_native/requirements-audit.txt | 183 | Runtime portable APIs use only the Python standard library (Python >= 3.10).；文字線索 | OPEN | 未見明確來源 | False |
| modules/combat_native/SOURCE_PINS.json | 6256 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/combat_native/VALIDATION_REPORT.json | 1690 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/combat_native/data/ACTION_EFFECT_BODY_LAYOUTS.json | 16605 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/combat_native/data/ACTION_MANAGER_FUNCTIONS.json | 785367 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/combat_native/data/AdditionalRecast_BRANCHES.json | 532 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/combat_native/data/CAST_AND_EFFECT_CODE_SPANS.json | 1554 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/combat_native/data/CAST_NATIVE_MISMATCHES.json | 3 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/combat_native/data/CAST_NATIVE_RESULT.json | 1334 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/combat_native/data/CAST_PROC_REASONS.json | 7154 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/combat_native/data/CHARGE_RULES_SOURCE_PIN.json | 257 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/combat_native/data/DncPvERecast_BRANCHES.json | 5203 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/combat_native/data/DncPvPRecast_BRANCHES.json | 1641 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/combat_native/data/EFFECT_BODY_NATIVE_MISMATCHES.json | 3 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/combat_native/data/EFFECT_BODY_NATIVE_RESULT.json | 808 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/combat_native/data/GaugeCallbackWatchlists.json | 10443 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/combat_native/data/GAUGE_CALLER_CHAIN.json | 745 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/combat_native/data/gauge_contracts.json | 19483 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/combat_native/data/GAUGE_NATIVE_MISMATCHES.json | 3 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/combat_native/data/GAUGE_NATIVE_RESULT.json | 915 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/combat_native/data/GAUGE_PREDICATE_VTABLES.json | 8218 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/combat_native/data/GAUGE_SOURCE_PINS.json | 666 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/combat_native/data/NATIVE_MISMATCHES.json | 3 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/combat_native/data/NATIVE_RESULT.json | 1475 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/combat_native/data/PctCast_BRANCHES.json | 924 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/combat_native/data/PctPvERecast_BRANCHES.json | 731 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/combat_native/data/PrimaryCost_BRANCHES.json | 2437 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/combat_native/data/PrimaryGate_BRANCHES.json | 2439 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/combat_native/data/R9_INTEGRATION_RESULT.json | 1134 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/combat_native/data/RESOURCE_CLASSIFICATION.json | 55920 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/combat_native/data/SecondaryCost_BRANCHES.json | 3567 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/combat_native/data/TABLE_PINS.json | 1440 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/combat_native/data/TIMING_NATIVE_MISMATCHES.json | 3 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/combat_native/data/TIMING_NATIVE_RESULT.json | 1046 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/combat_native/examples/warrior_native_request.json | 316 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/duties/INTEGRATION_CONTRACT.json | 3751 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/duties/PACKAGING_FILES.json | 19874 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/duties/README.zh-TW.md | 15998 | R9 ARR 副本機制、隊友決策、仇恨與掉落交易模組；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/duties/VALIDATION_RECEIPT.json | 8451 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/duties/data/arr_route_scope.json | 21924 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/duties/data/later_source_supplements.json | 11993 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/duties/data/mechanic_contracts.json | 269082 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/duties/data/NAMESPACE_RECEIPT.json | 1128 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/duties/examples/configured_local_profiles.json | 821 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/duties/provenance/SOURCE_FILES.json | 12369 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/duties/provenance/legacy_combat_reference/SOURCE_RULES.json | 26683 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/duties/provenance/legacy_combat_reference/source_evidence/sapphire/LICENSE.md | 34521 | 文字說明；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/enemies/LICENSE_NOTICES.md | 1002 | 來源授權與保留資訊；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/enemies/PACKAGING_FILES.json | 61676 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/enemies/README.zh-TW.md | 16906 | R8 怪物、任務戰鬥與可執行候選；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| modules/enemies/SCHEMA.json | 6843 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/enemies/data/BUILD_RECEIPT.json | 1377 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/enemies/data/CORRECTIONS.json | 41671 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/enemies/data/HP_PEER_RECEIPT.json | 925 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/enemies/data/LEGACY_RULE_RECEIPT.json | 476 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/enemies/data/LEGACY_TIMELINE_RECEIPT.json | 774 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/enemies/data/MODEL_CONTEXT_SCOPE.json | 217 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/enemies/data/MODEL_RECEIPT.json | 2811 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/enemies/data/PORTABLE_RECEIPT.json | 2791 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/enemies/data/REFIT_RECEIPT.json | 252 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/enemies/data/TARGET_GEOMETRY_RECEIPT.json | 413 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/enemies/data/VALIDATION_RECEIPT.json | 6071 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/enemies/examples/QB40_EventAction16.json | 495 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/enemies/examples/scheduler_low_level_context.json | 314 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/enemies/examples/scheduler_low_level_expected.json | 1060 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/enemies/examples/scheduler_low_level_state.json | 257 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/enemies/provenance/INPUTS.json | 8794 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/enemies/provenance/REFERENCE_SUPPORT.json | 18754 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/enemies/provenance/sapphire_tree.json | 688578 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/enemies/provenance/TARGET_GEOMETRY_RAW_SOURCES.json | 10003 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/enemies/provenance/legacy_encounters/LICENSE.md | 34521 | 文字說明；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/enemies/provenance/legacy_encounters/SOURCE_RECEIPT.json | 12906 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/enemies/provenance/legacy_encounters/data/actions/IfritNormal.json | 2353 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/enemies/provenance/legacy_encounters/data/encounterShapes/dungeons/sastasha/Chopper.json | 71317 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/enemies/provenance/legacy_encounters/data/encounterShapes/dungeons/sastasha/Denn.json | 71633 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/enemies/provenance/legacy_encounters/data/encounterShapes/dungeons/sastasha/Madison.json | 8017 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/enemies/provenance/legacy_encounters/data/encounterShapes/dungeons/sastasha/Madison2.json | 9369 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/enemies/provenance/legacy_encounters/data/encounterTimelines/dungeons/sastasha/Chopper.json | 1827 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/enemies/provenance/legacy_encounters/data/encounterTimelines/dungeons/sastasha/Denn.json | 7398 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/enemies/provenance/legacy_encounters/data/encounterTimelines/dungeons/sastasha/Madison.json | 4461 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/enemies/provenance/legacy_encounters/data/encounterTimelines/dungeons/sastasha/Madison2.json | 8096 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/enemies/provenance/legacy_encounters/data/encounterTimelines/trials/IfritNormal.json | 50390 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/enemies/provenance/sapphire/LICENSE.md | 34521 | 文字說明；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/enemies/provenance/sapphire/README.md | 2325 | Sapphire - FINAL FANTASY XIV Server Emulator；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/enemies/provenance/sapphire/SOURCE_RECEIPT.json | 64127 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/enemies/reference_rules/human_skeleton_key_static.json | 2193 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/enemies/reference_rules/ordinary_bnpc_radius_input.schema.json | 1280 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/enemies/reference_rules/radius_and_hp_static_trace.json | 4923 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/enemies/reference_rules/SOURCE_SCOPES.json | 1654 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/enemies/reference_rules/source_evidence/sapphire/LICENSE.md | 34521 | 文字說明；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/enemies/reference_rules/source_evidence/sapphire/README.md | 2325 | Sapphire - FINAL FANTASY XIV Server Emulator；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/enemies/reference_rules/source_evidence/sapphire/data/actions/player.json | 1851254 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/equipment/PACKAGING_FILES.json | 3646 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/equipment/README.zh-TW.md | 7701 | R9 裝備交換、職業一致性與數值候選；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| modules/equipment/data/host_review.json | 1623 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/equipment/data/main_hand_job_consistency.json | 2289 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/equipment/data/native_audit_summary.json | 708 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/equipment/data/native_can_equip_instructions.json | 8668 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/equipment/data/native_executed_instructions.json | 6187 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/equipment/data/portable_test_summary.json | 193 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/equipment/data/source_manifest.json | 5828 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/equipment/source/ffcs_tw/source_pin.json | 746 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/equipment/source/kawari/source_pin.json | 749 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/host_integration/README.zh-TW.md | 7884 | R10 持久化主機接合與 log 解析；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| modules/host_integration/SOURCE_PINS.json | 1253 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/host_integration/validation/HOST_TEST_RESULT.json | 882 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/host_integration/validation/INDEPENDENT_REVIEW.json | 19009 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| modules/host_integration/validation/LOG_TEST_RESULT.json | 612 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/host_integration/validation/native_demo/DEMO_RECEIPT.json | 3686 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/host_integration/validation/native_demo/initial_equipment_stats.json | 5694 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/host_integration/validation/native_demo/outbox.json | 48010 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/host_integration/validation/native_demo/world_state.json | 5551 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/jobs/PACKAGING_FILES.json | 106478 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/README.zh-TW.md | 17526 | 台服 7.3 全職業、技能進度與演出解析模組；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| modules/jobs/REPORT.zh-TW.md | 4394 | R8 職業與演出模組實際建置／驗證結果；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| modules/jobs/RULES_REVIEW.zh-TW.md | 3639 | 職業規則：獨立語義審查與可攜重放；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| modules/jobs/SCHEMA.json | 13709 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/SCHEMA.zh-TW.md | 10703 | R8 職業、解鎖與演出資料契約；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/data/metrics.json | 39109 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/data/tmb_opcode_schema.json | 80066 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/jobs/examples/blue_slot_blocked.json | 273 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/jobs/examples/carpenter_level50.json | 145 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/jobs/examples/gauge_context_synthetic.json | 361 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/jobs/examples/warrior_level100.json | 200 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/jobs/examples/warrior_synced50.json | 201 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/jobs/jobs/01_GLA.md | 5988 | 1 劍術士（GLA）；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| modules/jobs/jobs/02_PGL.md | 6116 | 2 格鬥士（PGL）；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| modules/jobs/jobs/03_MRD.md | 5897 | 3 斧術士（MRD）；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| modules/jobs/jobs/04_LNC.md | 5630 | 4 槍術士（LNC）；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| modules/jobs/jobs/05_ARC.md | 6140 | 5 弓術士（ARC）；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| modules/jobs/jobs/06_CNJ.md | 6032 | 6 幻術士（CNJ）；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| modules/jobs/jobs/07_THM.md | 6359 | 7 咒術士（THM）；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| modules/jobs/jobs/08_CRP.md | 7380 | 8 木工師（CRP）；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| modules/jobs/jobs/09_BSM.md | 7389 | 9 鍛造師（BSM）；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| modules/jobs/jobs/10_ARM.md | 7394 | 10 甲冑師（ARM）；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| modules/jobs/jobs/11_GSM.md | 7395 | 11 金工師（GSM）；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| modules/jobs/jobs/12_LTW.md | 7395 | 12 皮革師（LTW）；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| modules/jobs/jobs/13_WVR.md | 7395 | 13 裁縫師（WVR）；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| modules/jobs/jobs/14_ALC.md | 7398 | 14 鍊金術師（ALC）；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| modules/jobs/jobs/15_CUL.md | 7395 | 15 烹調師（CUL）；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| modules/jobs/jobs/16_MIN.md | 8262 | 16 採掘師（MIN）；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| modules/jobs/jobs/17_BTN.md | 8260 | 17 園藝師（BTN）；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| modules/jobs/jobs/18_FSH.md | 9055 | 18 漁師（FSH）；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| modules/jobs/jobs/19_PLD.md | 10425 | 19 騎士（PLD）；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| modules/jobs/jobs/20_MNK.md | 11028 | 20 武僧（MNK）；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| modules/jobs/jobs/21_WAR.md | 9806 | 21 戰士（WAR）；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| modules/jobs/jobs/22_DRG.md | 10144 | 22 龍騎士（DRG）；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| modules/jobs/jobs/23_BRD.md | 11689 | 23 吟遊詩人（BRD）；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| modules/jobs/jobs/24_WHM.md | 10777 | 24 白魔道士（WHM）；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| modules/jobs/jobs/25_BLM.md | 11383 | 25 黑魔道士（BLM）；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| modules/jobs/jobs/26_ACN.md | 6738 | 26 巴術士（ACN）；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| modules/jobs/jobs/27_SMN.md | 11159 | 27 召喚士（SMN）；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| modules/jobs/jobs/28_SCH.md | 11032 | 28 學者（SCH）；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| modules/jobs/jobs/29_ROG.md | 5775 | 29 雙劍士（ROG）；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| modules/jobs/jobs/30_NIN.md | 11135 | 30 忍者（NIN）；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| modules/jobs/jobs/31_MCH.md | 11401 | 31 機工士（MCH）；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| modules/jobs/jobs/32_DRK.md | 9804 | 32 暗黑騎士（DRK）；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| modules/jobs/jobs/33_AST.md | 11061 | 33 占星術師（AST）；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| modules/jobs/jobs/34_SAM.md | 9978 | 34 武士（SAM）；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| modules/jobs/jobs/35_RDM.md | 10890 | 35 赤魔道士（RDM）；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| modules/jobs/jobs/36_BLU.md | 53859 | 36 青魔道士（BLU）；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| modules/jobs/jobs/37_GNB.md | 13025 | 37 絕槍戰士（GNB）；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| modules/jobs/jobs/38_DNC.md | 11595 | 38 舞者（DNC）；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| modules/jobs/jobs/39_RPR.md | 9581 | 39 奪魂者（RPR）；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| modules/jobs/jobs/40_SGE.md | 10978 | 40 賢者（SGE）；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| modules/jobs/jobs/41_VPR.md | 9363 | 41 毒蛇劍士（VPR）；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| modules/jobs/jobs/42_PCT.md | 10074 | 42 繪靈法師（PCT）；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| modules/jobs/provenance/actor_gauge_payload_contract.json | 1309 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/jobs/provenance/ASSET_PATH_REPAIR_RECEIPT.json | 728 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/BUILD_RECEIPT.json | 4222 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/DECODER_VALIDATION.json | 12311 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/jobs/provenance/EFFECT_CLOSURE_RECEIPT.json | 893 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/EFFECT_READAHEAD_262144_RECEIPT.json | 139 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/jobs/provenance/EFFECT_READAHEAD_RECEIPT.json | 139 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/jobs/provenance/ENTITY_BUILD_RECEIPT.json | 5998 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/FFXIVClientStructs_LICENSE.txt | 1087 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/jobs/provenance/FINAL_RULES_REPLAY_RECEIPT.json | 20418 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/GAUGE_FIELD_RECEIPT.json | 266 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/jobs/provenance/LOCAL_READER_FIXTURE_RECEIPT.json | 3207 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/NATIVE_FUNCTIONS.json | 132586 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/NATIVE_RECEIPT.json | 1693 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/PAP_CONTEXT_REFINEMENT_RECEIPT.json | 1300 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/PAP_DEPENDENCY_RECEIPT.json | 2959 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/PAP_DIRECTORY_RECEIPT.json | 55859 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/PAP_EXTENSION_RECEIPT.json | 1211 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/PAP_FOOTER_INITIAL_ACQUISITION_RECEIPT.json | 1975 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/PAP_FOOTER_RECEIPT.json | 2142 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/PAP_LITERAL_ABSENCE_CLASSIFICATION.json | 603 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/QUERY_SMOKE_RECEIPT.json | 5164 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/RULES_INDEPENDENT_REVIEW.json | 10725 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/RULES_PORTABILITY_RECEIPT.json | 2181 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | True |
| modules/jobs/provenance/RULES_REPLAY_RECEIPT.json | 20418 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/SCD_BANK_REFERENCE_RECEIPT.json | 251 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/jobs/provenance/SCD_METADATA_RECEIPT.json | 1024 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/SCD_SELECTOR_CLASSIFICATION_RECEIPT.json | 557 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/TABLE_INPUTS.json | 14227 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/TMB_ACQUISITION_RECEIPT.json | 1488 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/TMB_CLOSURE_RECEIPT.json | 1741 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/TMB_REPARSE_RECEIPT.json | 760 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/jobs/provenance/unlock_link_native_contract.json | 1031 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/jobs/provenance/VALIDATION.json | 6354 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/WrathCombo_LICENSE.txt | 1494 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/jobs/provenance/table_schemas/Action.json | 17636 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/table_schemas/ActionCastTimeline.json | 1730 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/table_schemas/ActionCastVFX.json | 1446 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/table_schemas/ActionProcStatus.json | 1467 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/table_schemas/ActionTimeline.json | 5620 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/table_schemas/ActionTimelineReplace.json | 1777 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/table_schemas/AozAction.json | 1650 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/table_schemas/AozActionTransient.json | 5648 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/table_schemas/ClassJob.json | 12042 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/table_schemas/ClassJobCategory.json | 10001 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/table_schemas/ContentFinderCondition.json | 21748 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/table_schemas/CraftAction.json | 6073 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/table_schemas/GeneralAction.json | 3220 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/table_schemas/Item.json | 23436 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/table_schemas/ItemAction.json | 5722 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/table_schemas/Pet.json | 5239 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/table_schemas/PetAction.json | 2897 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/table_schemas/PlaceName.json | 3561 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/table_schemas/Quest.json | 361565 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/table_schemas/Status.json | 8628 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/table_schemas/Trait.json | 3323 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/table_schemas/VFX.json | 1361 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/table_schemas/WeaponTimeline.json | 1986 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/vfxeditor/EXTENDED_SOURCE_PINS.json | 30437 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/vfxeditor/FULL_SOURCE_PINS.json | 81494 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/vfxeditor/PAP_SOURCE_PINS.json | 763 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/vfxeditor/SCD_METADATA_SOURCE_PINS.json | 14052 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/vfxeditor/SCD_SOURCE_PINS.json | 17900 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/jobs/provenance/vfxeditor/SOURCE_PINS.json | 2424 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/native_index/README.zh-TW.md | 5285 | 台服原生程式、結構與 Lua 綁定索引；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| modules/native_index/requirements-audit.txt | 79 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/SOURCE_PINS.json | 353487 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/native_index/data/agent_constructor_index.json | 995563 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/data/binary_index_report.json | 1282 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/data/INDEX_VALIDATION.json | 7634 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/data/lua_binding_report.json | 471 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/data/source_parse_errors.json | 743 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/data/source_parse_files.json | 233098 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/data/symbol_index_report.json | 604 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/README.md | 24218 | FFXIVClientStructs(台服 fork)；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/native_index/source/ffcs/ida/classinformer.csv | 710250 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/classinformer_lysander.csv | 205177 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/data.yml | 811615 | fail   0x141F0C404: g_ConfigFileName；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/ffxiv_structs.yml | 4854800 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/README.md | 2857 | ffxiv_idarename.py；文字線索 | OPEN | 有來源欄位/URL（未驗證） | True |
| modules/native_index/source/ffcs/ida/old/data_2020.12.29.0000.0000.yml | 47834 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2021.01.28.0000.0000.yml | 53533 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2021.02.10.0000.0000.yml | 64083 | ；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2021.04.07.0000.0000.yml | 66648 | ；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2021.04.21.0000.0000.yml | 85299 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2021.05.18.0000.0000.yml | 85354 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2021.05.29.0000.0000.yml | 85354 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2021.06.16.0000.0000.yml | 85673 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2021.07.15.0000.0000.yml | 96480 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2021.08.17.0000.0000.yml | 106533 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2021.11.28.0000.0000.yml | 111553 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2021.12.16.0000.0000.yml | 133401 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2021.12.24.0000.0000.yml | 137927 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2022.01.25.0000.0000.yml | 146187 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2022.03.01.0000.0000.yml | 148156 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2022.04.07.0000.0000.yml | 151044 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2022.04.20.0000.0000.yml | 168040 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2022.05.19.0000.0000.yml | 170759 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2022.05.27.0000.0000.yml | 173572 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2022.06.21.0000.0000.yml | 174420 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2022.07.08.0000.0000.yml | 175461 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2022.08.17.0000.0000.yml | 176046 | fail       0x14032CB50: PostTick；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2022.08.25.0000.0000.yml | 182362 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2022.09.07.0000.0000.yml | 216094 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2022.10.05.0000.0000.yml | 216916 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2022.10.26.0000.0000.yml | 217719 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2022.11.09.0000.0000.yml | 222043 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2022.12.23.0000.0000.yml | 220415 | fail   0x1412B0410: lua_getallocf；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2023.01.11.0000.0000.yml | 223086 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2023.01.17.0000.0000.yml | 225254 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2023.02.03.0000.0000.yml | 239211 | fail   0x1421057A8: g_Client::Game::UI::Buddy.Pet # not a pointer；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2023.02.28.0000.0000.yml | 242118 | fail   0x1421057A8: g_Client::Game::UI::Buddy.Pet # not a pointer；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2023.03.24.0000.0000.yml | 242658 | fail   0x1421057A8: g_Client::Game::UI::Buddy.Pet # not a pointer；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2023.05.18.0000.0000.yml | 244334 | Client::Game::Object::BKJObject:；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2023.05.31.0000.0000.yml | 245231 | fail   0x142101738: g_Client::Game::UI::Buddy.Pet # not a pointer；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2023.06.14.0000.0000.yml | 247434 | fail   0x142101738: g_Client::Game::UI::Buddy.Pet # not a pointer；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2023.07.06.0000.0000.yml | 252000 | fail   0x142101738: g_Client::Game::UI::Buddy.Pet # not a pointer；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2023.07.26.0000.0000.yml | 296879 | fail   0x142101738: g_Client::Game::UI::Buddy.Pet # not a pointer；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2023.09.28.0000.0000.yml | 305555 | fail       0x14140FFF0: HandleMarketBoardOfferingsPacket；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2023.10.23.0000.0000.yml | 308510 | fail       0x140742DF0: IsMounted；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2023.11.09.0000.0000.yml | 452124 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2024.01.06.0000.0000.yml | 459919 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2024.02.05.0000.0000.yml | 470972 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2024.03.08.0000.0000.yml | 485557 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2024.03.27.0000.0000.yml | 514376 | fail   0x1419B273C: g_PathSeparator；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2024.04.23.0000.0000.yml | 547402 | fail   0x1419B273C: g_PathSeparator；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2024.06.18.0000.0000.yml | 544413 | fail   0x1400581B0: std::string::ctor_FromSubStr #(other, idx, len)；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2024.07.06.0000.0000.yml | 551103 | fail   0x1400581B0: std::string::ctor_FromSubStr #(other, idx, len)；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2024.07.10.0001.0000.yml | 551986 | fail   0x1400581B0: std::string::ctor_FromSubStr #(other, idx, len)；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2024.07.24.0000.0000.yml | 553003 | fail   0x1400581B0: std::string::ctor_FromSubStr #(other, idx, len)；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2024.08.02.0000.0000.yml | 562613 | fail   0x1400581B0: std::string::ctor_FromSubStr #(other, idx, len)；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2024.08.21.0000.0000.yml | 586813 | fail   0x1400581B0: std::string::ctor_FromSubStr #(other, idx, len)；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2024.11.06.0000.0000.yml | 589465 | fail   0x142767DE0: g_Client::Game::UI::PlayerState.ContentId；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2024.11.20.0000.0000.yml | 595582 | fail   0x142767DE0: g_Client::Game::UI::PlayerState.ContentId；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2024.12.07.0000.0000.yml | 607748 | fail   0x142767DE0: g_Client::Game::UI::PlayerState.ContentId；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2025.01.14.0000.0000.yml | 611641 | fail   0x142767DE0: g_Client::Game::UI::PlayerState.ContentId；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2025.01.28.0000.0000.yml | 639350 | fail   0x142767DE0: g_Client::Game::UI::PlayerState.ContentId；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2025.02.19.0000.0000.yml | 640957 | fail   0x142767DE0: g_Client::Game::UI::PlayerState.ContentId；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2025.02.27.0000.0000.yml | 643323 | fail   0x142767DE0: g_Client::Game::UI::PlayerState.ContentId；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2025.03.18.0000.0000.yml | 642702 | fail   0x141F0C404: g_ConfigFileName；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2025.03.27.0000.0000.yml | 647703 | fail   0x141F0C404: g_ConfigFileName；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2025.04.16.0000.0000.yml | 654724 | fail   0x141F0C404: g_ConfigFileName；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2025.05.17.0000.0000.yml | 659662 | fail   0x141F0C404: g_ConfigFileName；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2025.06.10.0000.0000.yml | 661131 | fail   0x141F0C404: g_ConfigFileName；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2025.06.19.0000.0000.yml | 662622 | fail   0x141F0C404: g_ConfigFileName；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2025.06.28.0000.0000.yml | 779613 | fail   0x141F0C404: g_ConfigFileName；文字線索 | OPEN | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2025.07.30.0000.0000.yml | 783100 | fail   0x141F0C404: g_ConfigFileName；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2025.08.07.0000.0000.yml | 792833 | fail   0x141F0C404: g_ConfigFileName；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2025.08.22.0000.0000.yml | 793202 | fail   0x141F0C404: g_ConfigFileName；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2025.09.04.0000.0000.yml | 804046 | fail   0x141F0C404: g_ConfigFileName；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2025.09.30.0000.0000.yml | 806500 | fail   0x141F0C404: g_ConfigFileName；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/native_index/source/ffcs/ida/old/data_2025.10.13.0000.0000.yml | 808643 | fail   0x141F0C404: g_ConfigFileName；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/native_index/source/ffcs/InteropGenerator/AnalyzerReleases.Shipped.md | 4458 | 文字說明；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/native_index/source/ffcs/InteropGenerator/AnalyzerReleases.Unshipped.md | 176 | New Rules；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/native_index/source/ffcs/InteropGenerator/ThirdPartyLicenses.txt | 2558 | 文字說明；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/native_index/source/ffcs/InteropGenerator/Properties/launchSettings.json | 181 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/protocol_predispatch/README.zh-TW.md | 7530 | 台服 S2C 封包前置轉換與全派送索引；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| modules/protocol_predispatch/requirements-audit.txt | 31 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/protocol_predispatch/SOURCE_PINS.json | 1617 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/protocol_predispatch/data/ACTOR_CONTROL_MOVEMENT_CONTRACT.json | 21147 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/protocol_predispatch/data/portable_validation.json | 649 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/protocol_predispatch/data/predispatch_discovery_report.json | 590 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/protocol_predispatch/data/predispatch_profiles.json | 517884 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/protocol_predispatch/data/predispatch_validation_report.json | 698 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/protocol_predispatch/data/s2c_dispatch_graph_report.json | 452 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/protocol_predispatch/examples/decode_context.json | 356 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/protocol_predispatch/examples/encode_context.json | 355 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/quests/PACKAGING_FILES.json | 12414 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/quests/README.zh-TW.md | 11358 | FF14 台服 7.3 任務解析與可執行契約；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| modules/quests/REPORT.zh-TW.md | 4000 | 任務模組交接摘要；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| modules/quests/SCHEMA.md | 7492 | Machine-readable schema and import contract；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/quests/data/ARR_2_0_DEPENDENCY_CLOSURES.json | 595241 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/quests/data/ARR_BYTECODE_ADAPTER_PROOFS.json | 458822 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quests/data/ARR_PREDICATE_SUITES.json | 212347 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quests/data/ARR_PREDICATE_SUITES_asymmetric.json | 204406 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quests/data/ARR_PREDICATE_SUITES_seq_zero_candidate.json | 218228 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quests/data/BUILD_RECEIPT.json | 2292 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/quests/data/COVERAGE.json | 1436986 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quests/examples/minimum_sequence_at.json | 55 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quests/examples/minimum_sequence_below.json | 55 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quests/examples/sastasha_one_predecessor.json | 42 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quests/examples/seq0_candidate.json | 255 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quests/examples/thm15_counter_3.json | 159 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quests/examples/thm15_counter_5.json | 159 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quests/provenance/ARR_JOB_LUA_SELECTION.json | 602204 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/quests/provenance/ARR_LUA_REACQUISITION_RECEIPT.json | 868638 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/quests/provenance/CONSUMER_SOURCES.json | 2114 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/quests/provenance/critical_native_registration_evidence.json | 1953 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quests/provenance/SOURCE_PINS.json | 2912 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/quests/validation/ARR_PREDICATE_RECEIPT.json | 585 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quests/validation/ARR_PREDICATE_RECEIPT_asymmetric.json | 648 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quests/validation/ARR_PREDICATE_RECEIPT_seq_zero_candidate.json | 738 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quests/validation/ARR_TODO_BEHAVIOR_RECEIPT.json | 74674 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quests/validation/CLI_EXAMPLES.json | 7495 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quests/validation/CUTSCENE_CALL_LINK_RECEIPT.json | 430 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quests/validation/PORTABLE_VALIDATION.json | 1703 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/quests/validation/QUEST_FIELD_RECHECK.json | 560 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/quests/validation/STANDALONE_VALIDATION.json | 1770 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/quests/validation/STRUCTURE_VALIDATION.json | 1268 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/quest_dispatch/API.zh-TW.md | 8294 | API 與整合合約；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/FILE_MANIFEST.json | 221032 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/quest_dispatch/PACKAGING_FILES.json | 69145 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/quest_dispatch/README.md | 763 | R10 Quest execution module；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/README.zh-TW.md | 12085 | TW 7.3 任務派送、原 Lua 合約與伺服器候選執行器（R10）；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| modules/quest_dispatch/SOURCE_PINS.json | 4966 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/quest_dispatch/data/cross_namespace_opening_dispatch.json | 1425 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/data/event_constants.json | 1658 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/data/opening_parameter_bindings.json | 26009 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/data/quest68020_diving_calls.json | 13472 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/source/SAPPHIRE_MANIFEST.json | 247017 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/quest_dispatch/source/sapphire/LICENSE.md | 34521 | 文字說明；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/quest_dispatch/source/sapphire/README.md | 2325 | Sapphire - FINAL FANTASY XIV Server Emulator；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/quest_dispatch/validation/ACQUISITION_REPORT.json | 501 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/ADAPTER_STATIC_SUPPORT.json | 2803 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/ALL_HANDLER_COMPILE_REPORT.json | 365 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/ALL_SCENE_VM_0.json | 2660557 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/quest_dispatch/validation/ALL_SCENE_VM_1.json | 2678940 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/quest_dispatch/validation/ALL_SCENE_VM_2.json | 2912776 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/quest_dispatch/validation/ALL_SCENE_VM_3.json | 2785527 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/quest_dispatch/validation/BIT_WINDOW_PATCH_REPORT.json | 588 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/CALLSITE_INDEX_REPORT.json | 540 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/CPP_ORACLE_REPORT.json | 1736217 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/CPP_PARSE_REPORT.json | 8191 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/DISPATCH_REGISTRY_REPORT.json | 542 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/EXECUTION_GRAPH_REPORT.json | 2165 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/quest_dispatch/validation/ISOLATED_PORTABLE_REPORT.json | 868 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/ISOLATED_PORTABLE_TESTS.txt | 1326 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/NATIVE_BIT_WINDOW_REPORT.json | 11597 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/quest_dispatch/validation/NATIVE_CONSTANT_REPORT.json | 105605 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/NATIVE_CUSTOM_TODO_REPORT.json | 9611 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/quest_dispatch/validation/NATIVE_FREE_WORK_REPORT.json | 18663 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/quest_dispatch/validation/NATIVE_SCENE_CORPUS_REPORT.json | 70110 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/quest_dispatch/validation/OPENING_ACQUISITION_REPORT.json | 426 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/OPENING_VM_NATIVE_CONSTANTS_REPORT.json | 494 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/OPENING_VM_REPORT.json | 494 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/ORIGINAL_TRACE_CAPTURE_0.json | 230 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/ORIGINAL_TRACE_CAPTURE_1.json | 230 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/ORIGINAL_TRACE_CAPTURE_2.json | 230 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/ORIGINAL_TRACE_CAPTURE_3.json | 230 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/PORTABLE_TESTS.txt | 1326 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/QUERY_GetTodoInfo.json | 6084 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/QUEST_EXECUTION_SUMMARY.json | 28290 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/quest_dispatch/validation/REMAINING_SCENE_PC_REPORT.json | 426 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/SCENE_PROFILE_RESOLUTION_0.json | 432794 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/SCENE_PROFILE_RESOLUTION_1.json | 429262 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/SCENE_PROFILE_RESOLUTION_2.json | 498172 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/SCENE_PROFILE_RESOLUTION_3.json | 440793 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/SCENE_REASSIGNMENT_REPORT.json | 246 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/SHARED_CONTEXT_REFINEMENT_0.json | 2355792 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/SHARED_CONTEXT_REFINEMENT_1.json | 2525342 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/SHARED_CONTEXT_REFINEMENT_2.json | 2882490 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/SHARED_CONTEXT_REFINEMENT_3.json | 3013394 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/SHARED_SCENE_VM_0.json | 2608593 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/quest_dispatch/validation/SHARED_SCENE_VM_1.json | 2670171 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/quest_dispatch/validation/SHARED_SCENE_VM_2.json | 2939317 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/quest_dispatch/validation/SHARED_SCENE_VM_3.json | 2842889 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/quest_dispatch/validation/SYSTEM_ACQUISITION_REPORT.json | 470 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/TRACE_REPAIR_REPORT.json | 371 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/UNBOUND_ASSET_REPORT.json | 386 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/UNBOUND_INITIALIZERS_REPORT.json | 578 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65537.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65539.txt | 539 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65540.txt | 511 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65541.txt | 511 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65542.txt | 511 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65543.txt | 511 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65544.txt | 511 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65545.txt | 511 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65546.txt | 507 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65547.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65548.txt | 511 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65549.txt | 508 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65556.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65557.txt | 539 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65558.txt | 539 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65560.txt | 715 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65561.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65562.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65563.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65564.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65567.txt | 456 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65568.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65570.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65573.txt | 456 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65574.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65575.txt | 1301 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65576.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65577.txt | 456 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65578.txt | 456 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65582.txt | 5530 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65584.txt | 1195 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65585.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65603.txt | 5538 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65604.txt | 5482 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65606.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65607.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65612.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65621.txt | 3285 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65627.txt | 1195 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65628.txt | 1193 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65629.txt | 3618 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65631.txt | 456 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65637.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65638.txt | 1969 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65639.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65640.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65641.txt | 544 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65642.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65643.txt | 2767 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65644.txt | 402 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65645.txt | 402 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65647.txt | 1511 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65648.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65649.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65650.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65651.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65653.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65654.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65655.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65657.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65658.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65659.txt | 1272 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65660.txt | 1294 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65661.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65663.txt | 4093 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65664.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65665.txt | 2329 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65666.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65667.txt | 537 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65669.txt | 539 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65670.txt | 5490 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65674.txt | 540 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65675.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65685.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65686.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65687.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65689.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65692.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65694.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65695.txt | 2630 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65697.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65699.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65701.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65703.txt | 456 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65706.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65708.txt | 1022 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65709.txt | 456 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65710.txt | 456 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65711.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65712.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65713.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65717.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65718.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65719.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65720.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65721.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65722.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65723.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65724.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65725.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65726.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65727.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65728.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65729.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65730.txt | 876 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65732.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65733.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65734.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65735.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65737.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65744.txt | 511 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65746.txt | 456 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65755.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65789.txt | 539 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65790.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65792.txt | 3003 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65797.txt | 5622 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65807.txt | 541 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65808.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65809.txt | 538 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65810.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65821.txt | 540 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65822.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65824.txt | 406 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65827.txt | 541 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65828.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65839.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65841.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65842.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65843.txt | 3115 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65859.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65860.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65863.txt | 4780 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65864.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65879.txt | 4771 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65880.txt | 542 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65881.txt | 539 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65882.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65883.txt | 2237 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65884.txt | 2290 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65910.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65911.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65912.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65913.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65915.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65916.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65917.txt | 1920 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65918.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65919.txt | 2443 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65920.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65921.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65922.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65923.txt | 1210 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65925.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65926.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65928.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65929.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65930.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65931.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65932.txt | 456 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65970.txt | 2836 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65971.txt | 810 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65976.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65977.txt | 5938 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65981.txt | 2325 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65982.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65983.txt | 2356 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65984.txt | 1175 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65985.txt | 3702 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65987.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65988.txt | 539 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65989.txt | 539 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65990.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65991.txt | 2511 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65998.txt | 808 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/65999.txt | 808 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66000.txt | 809 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66001.txt | 810 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66035.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66036.txt | 511 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66037.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66043.txt | 15478 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66045.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66046.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66047.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66048.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66049.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66050.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66051.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66052.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66053.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66054.txt | 1194 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66055.txt | 9200 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66056.txt | 4741 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66057.txt | 15784 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66058.txt | 3579 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66059.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66060.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66063.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66070.txt | 537 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66071.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66079.txt | 2357 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66083.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66086.txt | 2329 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66092.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66093.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66095.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66104.txt | 1226 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66105.txt | 1248 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66106.txt | 1248 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66107.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66108.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66110.txt | 6192 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66111.txt | 540 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66113.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66130.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66131.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66133.txt | 536 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66135.txt | 511 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66136.txt | 511 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66138.txt | 511 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66139.txt | 529 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66140.txt | 511 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66141.txt | 529 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66142.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66144.txt | 540 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66146.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66154.txt | 1968 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66155.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66156.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66157.txt | 2442 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66158.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66159.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66179.txt | 529 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66180.txt | 529 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66181.txt | 529 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66182.txt | 512 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66196.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66197.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66198.txt | 680 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66199.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66207.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66210.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66211.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66212.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66213.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66214.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66216.txt | 2311 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66219.txt | 881 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66235.txt | 2570 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66241.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66244.txt | 3666 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66245.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66246.txt | 1234 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66247.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66249.txt | 3630 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66250.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66251.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66253.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66254.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66255.txt | 3404 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66256.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66257.txt | 3404 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66258.txt | 3178 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66259.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66260.txt | 2325 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66261.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66262.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66268.txt | 2298 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66269.txt | 508 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66270.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66273.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66274.txt | 3136 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66276.txt | 3545 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66279.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66280.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66282.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66283.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66284.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66288.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66292.txt | 1209 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66293.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66297.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66298.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66299.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66301.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66302.txt | 3630 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66307.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66310.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66311.txt | 1213 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66312.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66313.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66314.txt | 1936 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66318.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66319.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66320.txt | 508 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66321.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66322.txt | 1213 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66323.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66335.txt | 1216 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66336.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66337.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66338.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66339.txt | 1670 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66345.txt | 4536 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66346.txt | 1205 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66347.txt | 2325 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66348.txt | 1226 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66350.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66351.txt | 1212 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66352.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66355.txt | 1216 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66356.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66357.txt | 1212 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66358.txt | 1212 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66367.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66368.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66375.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66376.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66379.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66381.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66382.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66383.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66384.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66386.txt | 1224 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66390.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66391.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66392.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66393.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66398.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66407.txt | 511 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66408.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66412.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66413.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66414.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66417.txt | 1194 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66419.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66420.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66422.txt | 2408 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66423.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66425.txt | 2672 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66426.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66432.txt | 2623 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66433.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66446.txt | 1216 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66447.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66448.txt | 4106 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66453.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66460.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66461.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66462.txt | 1965 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66463.txt | 1216 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66473.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66474.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66475.txt | 2724 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66476.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66477.txt | 4095 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66488.txt | 893 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66489.txt | 891 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66490.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66491.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66492.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66495.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66496.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66497.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66498.txt | 2912 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66499.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66503.txt | 2329 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66504.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66505.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66506.txt | 3666 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66507.txt | 1220 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66508.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66509.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66510.txt | 2422 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66511.txt | 2650 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66514.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66516.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66517.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66518.txt | 2648 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66519.txt | 4099 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66520.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66522.txt | 3308 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66537.txt | 3896 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66538.txt | 2963 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66539.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66540.txt | 4766 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66541.txt | 5357 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66543.txt | 3579 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66544.txt | 3579 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66545.txt | 5262 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66546.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66547.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66548.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66551.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66553.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66572.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66573.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66574.txt | 1220 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66575.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66577.txt | 1217 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66578.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66579.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66580.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66581.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66582.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66583.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66615.txt | 2325 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66616.txt | 3131 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66617.txt | 3868 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66618.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66619.txt | 3152 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66620.txt | 2329 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66660.txt | 1549 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66672.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66689.txt | 511 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66690.txt | 511 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66691.txt | 511 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66692.txt | 511 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66698.txt | 879 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66747.txt | 4662 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66748.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66788.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66823.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66957.txt | 855 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66960.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/66961.txt | 526 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/67022.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/67584.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/67585.txt | 507 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/67586.txt | 508 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/67587.txt | 508 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/67588.txt | 508 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/67616.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/67617.txt | 526 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/67618.txt | 526 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/67619.txt | 526 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/67620.txt | 526 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_dispatch/validation/compiler/67753.txt | 16 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_execution/API.md | 12219 | QuestRuntime / QuestRewardResolver / objective_gate API；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/quest_execution/FILE_MANIFEST.json | 10955 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/quest_execution/PACKAGING_FILES.json | 2892 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/quest_execution/README.zh-TW.md | 11558 | R9：台服任務交易、獎勵原生 consumer 與全任務目標索引；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| modules/quest_execution/SOURCE_PINS.json | 14111 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/quest_execution/data/ARR_REQUIRED_RUNTIME_COVERAGE.json | 185650 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/quest_execution/data/class_job_categories.json | 20235 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_execution/data/ITEM_REWARD_TYPE_COVERAGE.json | 71097 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_execution/data/native_exp_executed_instructions.json | 14271 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_execution/data/native_function_0x1407f4010.json | 1393 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_execution/data/native_function_0x1407fbcc0.json | 1394 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_execution/data/native_function_0x1407fbd40.json | 1394 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_execution/data/native_function_0x140a04330.json | 74900 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_execution/data/native_function_0x140a06e90.json | 16595 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_execution/data/native_function_0x140a07250.json | 6066 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_execution/data/native_function_0x140a91450.json | 32532 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_execution/data/native_function_0x140b7bb20.json | 1661 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_execution/data/native_function_0x140c64c90.json | 13691 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_execution/data/native_quest_reward_binding.json | 4452 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_execution/data/native_quest_reward_ui_xrefs.json | 263192 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_execution/data/native_reward_selection_consumers.json | 10918 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_execution/data/native_reward_selection_executed_instructions.json | 9549 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_execution/data/native_scene_contracts_65886.json | 724 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_execution/data/reward_support_tables.json | 251261 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_execution/provenance/QUESTIONABLE_SOURCE_MANIFEST.json | 2880 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/quest_execution/validation/DATA_BUILD_RECEIPT.json | 355 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/quest_execution/validation/NATIVE_EXP_RECEIPT.json | 1143 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/quest_execution/validation/NATIVE_FIXED_REWARD_RECEIPT.json | 1015 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/quest_execution/validation/NATIVE_REWARD_SELECTION_RECEIPT.json | 1735 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/quest_execution/validation/NATIVE_SCENE_RECEIPT.json | 1036 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_execution/validation/OBJECTIVE_GATE_TEST_RECEIPT.json | 203 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_execution/validation/PROGRESS_CLASSIFICATION_RECEIPT.json | 1627 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_execution/validation/TRANSACTION_TEST_RECEIPT.json | 213 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/quest_execution/validation/VALIDATION_SUMMARY.json | 2909 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/rotation/GATE_REPLAY_RECEIPT.json | 859 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/rotation/INTEGRATION_CONTRACT.json | 1889 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/rotation/PACKAGING_FILES.json | 6288 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/rotation/README.zh-TW.md | 12896 | R9 伺服器自動循環：合法動作排程器；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| modules/rotation/VALIDATION_RECEIPT.json | 7700 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/rotation/data/SCHEDULER_SCOPE.json | 2650 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/rotation/examples/local_scheduler_policy.json | 628 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/rotation/examples/marauder_candidate.json | 546 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/rotation/provenance/NATIVE_FUNCTIONS.json | 132586 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/rotation/provenance/NATIVE_RECEIPT.json | 1693 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/rotation/provenance/R8_INPUT_PINS.json | 5634 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/rotation/provenance/unlock_link_native_contract.json | 1031 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/rotation/provenance/WrathCombo_LICENSE.txt | 1494 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/tw_protocol/PACKAGING_FILES.json | 36404 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/tw_protocol/README.zh-TW.md | 13940 | R9：台服原生封包、任務狀態與 Lobby 加密實作；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| modules/tw_protocol/requirements-native.txt | 31 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/tw_protocol/data/blowfish_pi_constants.json | 11357 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/tw_protocol/data/compression_dispatch_instructions.json | 17704 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/tw_protocol/data/dispatcher_quest_target_candidates.json | 591 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/tw_protocol/data/frame_parser_instructions.json | 30549 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/tw_protocol/data/interop_status.json | 2276 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/tw_protocol/data/kawari_patch_check.json | 475 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/tw_protocol/data/lobby_key_candidate_instructions.json | 11216 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/tw_protocol/data/lobby_native_audit_summary.json | 858 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/tw_protocol/data/native_audit_summary.json | 1088 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/tw_protocol/data/player_state_reward_selectors.json | 2504 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/tw_protocol/data/portable_test_summary.json | 191 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/tw_protocol/data/quest_bitflag8_instructions.json | 5574 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/tw_protocol/data/quest_dispatcher_candidates.json | 10040 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/tw_protocol/data/quest_manager_getter_xrefs.json | 35986 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/tw_protocol/data/quest_reward_after_excel_functions.json | 48627 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/tw_protocol/data/quest_reward_excel_callback.json | 6523 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/tw_protocol/data/quest_reward_inventory_gate_instructions.json | 41802 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/tw_protocol/data/quest_state_consumers_instructions.json | 61718 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/tw_protocol/data/quest_ui_getter_slices.json | 26967 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/tw_protocol/data/scene_return_after_lua_instructions.json | 22348 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/tw_protocol/data/scene_return_builder_callers.json | 273 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/tw_protocol/data/source_inventory.json | 39586 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/tw_protocol/patches/README.zh-TW.md | 1384 | Kawari 固定版本 TW adapter；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/tw_protocol/source/ffcs/source_pin.json | 2365 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/tw_protocol/source/ffcs_tw/source_pin.json | 806 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/tw_protocol/source/kawari/README.md | 1350 | Kawari；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/tw_protocol/source/kawari/resources/data/constants.yml | 1905 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/world_native/API.zh-TW.md | 15675 | 可執行 API 與主機接合契約；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/world_native/MANIFEST.json | 15402 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/world_native/PACKAGING_FILES.json | 15259 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/world_native/README.zh-TW.md | 16531 | R10 台服世界、移動與金蝶原生規則；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| modules/world_native/SOURCE_PINS.json | 38012 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/world_native/data/ACTOR_CONTROL_MOVEMENT_CONTRACT.json | 21147 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/world_native/data/AGENT_CONSTRUCTOR_PROVENANCE.json | 32280 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/world_native/data/BOUNDARY_NATIVE_CODE.json | 240959 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/world_native/data/ENVIRONMENT_PIN.json | 755 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/world_native/data/GATE_VTABLES.json | 3151 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/world_native/data/GOLD_SAUCER_EVENT_CONTRACT.json | 2461 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/world_native/data/GOLD_SAUCER_NATIVE_CODE.json | 102651 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/world_native/data/GOLD_SAUCER_NATIVE_VALIDATION.json | 1402 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/world_native/data/MOUNT_SPEED_AGENT_FLOW.json | 107250 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/world_native/data/MOUNT_SPEED_NATIVE_CODE.json | 12863 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/world_native/data/MOUNT_SPEED_NATIVE_VALIDATION.json | 850 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/world_native/data/MOVEMENT_NATIVE_CODE.json | 31535 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/world_native/data/MOVEMENT_NATIVE_VALIDATION.json | 969 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/world_native/data/PORTABLE_VALIDATION.json | 7385 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/world_native/data/RELATIONSHIP_AUDIT.json | 20358 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/world_native/data/TABLE_PINS.json | 65685 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/world_native/data/VELOCITY_CONTRACT.json | 10301 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/world_native/data/VELOCITY_DOWNSTREAM_STATIC.json | 236186 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/world_native/data/VELOCITY_NATIVE_CODE.json | 72945 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/world_native/data/VELOCITY_NATIVE_VALIDATION.json | 1892 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/world_native/data/WATER_BOUNDARY_CONTRACT.json | 5395 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/world_native/data/WATER_NATIVE_CODE.json | 88643 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/world_native/data/WATER_NATIVE_VALIDATION.json | 2066 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/world_native/source/ffcs/source_pin.json | 9084 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/world_rules/METRICS.json | 3381 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/world_rules/PACKAGING_FILES.json | 7759 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/world_rules/PORTABLE_VALIDATION.json | 539 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/world_rules/README.zh-TW.md | 7199 | R8 傳送費、一般商店、回售與金蝶幣；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | True |
| modules/world_rules/requirements-audit.txt | 41 | 文字說明；文字線索 | OPEN | 未見明確來源 | False |
| modules/world_rules/data/buyback_native_code.json | 76989 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/world_rules/data/BUYBACK_NATIVE_VALIDATION.json | 653 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/world_rules/data/MGP_LUA_VALIDATION.json | 4773 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/world_rules/data/services_native_code.json | 17336 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/world_rules/data/SERVICES_NATIVE_VALIDATION.json | 790 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/world_rules/data/teleport_native_code.json | 25715 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/world_rules/data/TELEPORT_NATIVE_VALIDATION.json | 1149 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/world_rules/examples/buyback_entries.json | 427 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/world_rules/provenance/FFCS_PINS.json | 2286 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/world_rules/provenance/LUA_REACQUISITION_RECEIPT.json | 5087 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/world_rules/provenance/LUA_SELECTION.json | 3526 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/world_rules/provenance/TABLE_PINS.json | 1067 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/world_rules/schema/Aetheryte.json | 6671 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/world_rules/schema/TelepoRelay.json | 8268 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/world_rules/schema/TerritoryTypeTelepo.json | 2045 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/world_server/README.zh-TW.md | 8629 | R9 台服世界交易核心；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/world_server/data/TRAVEL_LAYOUT_VALIDATION.json | 6022 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| modules/world_server/examples/transaction_demo/DEMO_RECEIPT.json | 1946 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/world_server/examples/transaction_demo/initial_equipment_stats.json | 5694 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/world_server/examples/transaction_demo/outbox.json | 48010 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| modules/world_server/examples/transaction_demo/world_state.json | 5546 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/world_server/source/SCENE_FILTER_SOURCE.json | 437 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| modules/world_server/validation/EXTENDED_INTEGRATION_RECEIPT.json | 547 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/world_server/validation/INTEGRATION_RECEIPT.json | 267 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| modules/world_server/validation/NATIVE_BRIDGE_RECEIPT.json | 451 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| previous/r8/AGENTS.md | 2443 | FF14 台服 7.3 資料交接規則；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| previous/r8/COMPLETION_POLICY.json | 1652 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| previous/r8/HANDOFF_CODEX_CLAUDE.zh-TW.md | 18882 | 給本機 Codex／Claude 的 FF14 台服 7.3 修復交接；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| previous/r8/MODULE_ASSEMBLY.json | 2091 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| previous/r8/PACKAGE_MANIFEST.json | 883982 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| previous/r8/README.zh-TW.md | 7618 | FF14 台服 7.3：R8 統一交接工作包；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| previous/r8/RELEASE_METRICS.json | 634826 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| previous/r8/REPORT.zh-TW.md | 28574 | FF14 台服 7.3：統一資料、解析與修復交接報告；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| previous/r8/SUPERSESSION.json | 5984 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| previous/r9/AGENTS.md | 9129 | 本機 Codex／Claude：FFXIV TW 7.3 R9 工作指示；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| previous/r9/COMPLETION_POLICY.json | 2017 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| previous/r9/HANDOFF_CODEX_CLAUDE.zh-TW.md | 28856 | FFXIV 台服 7.3 R9：Codex／Claude 本機實作交接；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| previous/r9/MODULE_ASSEMBLY.json | 2820 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| previous/r9/PACKAGE_MANIFEST.json | 998595 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| previous/r9/README.zh-TW.md | 4777 | FFXIV 台服 7.3 — R9 完整合併交付包；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| previous/r9/RELEASE_METRICS.json | 685197 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| previous/r9/REPORT.zh-TW.md | 15644 | FFXIV 台服 7.3 — R9 合併研究與本機核心交付報告；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| previous/r9/SUPERSESSION.json | 8496 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| release_tools/README.zh-TW.md | 770 | 封裝來源工具；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| release_tools/r9_download/FILE_MANIFEST.json | 1151 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| release_tools/r9_download/PACKAGING_FILES.json | 357 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| release_tools/r9_download/README.zh-TW.md | 5473 | R9 離線分卷組合與解壓驗證工具；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| release_tools/r9_download/TRANSFER.schema.json | 1368 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| release_tools/r9_download/TRANSFER_TOOL_REVIEW.json | 7033 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/ASSET_ENTITY_INDEX_REVIEW.json | 2135 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| reviews/AVFX_BDNO_REVIEW.json | 2352784 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| reviews/CLI_CHECKER_CORRECTION.json | 5376 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| reviews/CLI_FINAL_RECEIPT.json | 228872 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| reviews/CLI_FIRST_RUN_RECEIPT.json | 226798 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| reviews/CLI_REVIEW.zh-TW.md | 5053 | R8 統一查詢入口：獨立整合驗證；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| reviews/integration_review_2026-12-10.json | 14628 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/integration_review_scd_metadata_tests.json | 8147 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/LOCAL_READER_WRAPPER_RECEIPT.json | 20248 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/PACKAGING_FILES.json | 1350 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/PAP_EDGE_REVIEW.json | 5759 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/PAP_FOOTER_REVIEW.json | 1946 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/R3_RETENTION_REVIEW.json | 781634 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/README.zh-TW.md | 2187 | 獨立審查紀錄；文字線索 | OPEN | 未見明確來源 | False |
| reviews/VFX2_ENTITY_QUERY.json | 7527 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| reviews/VFX2_ENTITY_QUERY_SUMMARY.json | 701 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/WORLD_REVIEW.zh-TW.md | 4563 | R8 世界服務獨立審查；文字線索 | OPEN | 未見明確來源 | True |
| reviews/r10_functional_audit/AUDIT_STATISTICS.json | 491 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| reviews/r10_functional_audit/EVIDENCE_INDEX.json | 95267 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| reviews/r10_functional_audit/FUNCTIONAL_AUDIT.csv | 84525 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| reviews/r10_functional_audit/FUNCTIONAL_AUDIT.json | 1571620 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| reviews/r10_functional_audit/README.zh-TW.md | 1154 | R10 全功能驗收矩陣；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| reviews/r10_release/PACKAGE_QA.json | 5033 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| reviews/r10_release/PATH_PORTABILITY.json | 235 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r10_release/RELEASE_REVIEW.json | 2928 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r10_release/TRANSFER_TOOL_REVIEW.json | 6855 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_functional_audit/AUDIT_STATISTICS.json | 6525 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| reviews/r9_functional_audit/DATA_PRESENCE_CHECKS.json | 323541 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| reviews/r9_functional_audit/EVIDENCE_INDEX.json | 248761 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| reviews/r9_functional_audit/FUNCTIONAL_AUDIT.csv | 154293 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| reviews/r9_functional_audit/FUNCTIONAL_AUDIT.json | 1455706 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| reviews/r9_functional_audit/PACKAGING_FILES.json | 16332 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| reviews/r9_functional_audit/PATH_MAPPING.json | 697 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_functional_audit/README.zh-TW.md | 36666 | R9 全交付功能缺口稽核（97項）；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| reviews/r9_functional_audit/TEST_RECEIPT_REVIEW.json | 75788 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r4/action_native/VALIDATION.json | 111098 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r5/combat/VALIDATION_RECEIPT.json | 33064 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | True |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r5/loot/MODULE_VALIDATION.json | 8763 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r5/loot/NUMERICAL_VALIDATION.json | 8470 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r6/catalog/data/CATALOG_VALIDATION.json | 1220 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r6/encounters/VALIDATION_RECEIPT.json | 3302 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r6/encounters/data/dawn_native_validation.json | 1610 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r6/faux/VALIDATION_RECEIPT.json | 1434 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r6/navigation/data/CONTRACT_VALIDATION.json | 1124 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r6/navigation/data/NAVIGATION_RECEIPT.json | 586 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r6/navigation/data/zone_aether_native_validation.json | 3110 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r6/production/FISH_BUILD_RECEIPT.json | 899 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r6/production/GATHERBUDDY_BUILD_RECEIPT.json | 3277 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r6/production/QUERY_COMPLETENESS_VALIDATION.json | 4278 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r6/production/VALIDATION.json | 35436 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r6/world/data/BUILD_RECEIPT.json | 949 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r6/world/validation/VALIDATION.json | 30941 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r7/cutscene/data/LUA_NATIVE_TRACE_VALIDATION.json | 615 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r7/cutscene/data/NATIVE_VALIDATION.json | 3120 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r7/duties/data/native_reward_probe_receipt.json | 1105 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r7/duties/data/original_lua_vm_receipt.json | 6845 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r7/duties/data/validation_receipt.json | 5034 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r7/event_receive/VALIDATION.json | 643 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r7/progression/validation/ARMY_DISPATCH_RECEIPT.json | 822 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r7/progression/validation/ARMY_LUA_RECEIPT.json | 6829 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r7/progression/validation/ARMY_NATIVE_RECEIPT.json | 777 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r7/progression/validation/NATIVE_RECEIPT.json | 1142 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r7/progression/validation/ORIGINAL_LUA_RECEIPT.json | 5221 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r7/progression/validation/PROMOTION_NATIVE_RECEIPT.json | 1314 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r7/protocol/data/GENERAL_COMMAND_NATIVE_VALIDATION.json | 358 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r7/world_native/data/NATIVE_VALIDATION.json | 22552 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/legacy/r7/world_native/data/REDO_CONDITIONAL_VALIDATION.json | 8181 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/duties/VALIDATION_RECEIPT.json | 8451 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/duties/data/arr_route_scope.json | 21924 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/duties/data/NAMESPACE_RECEIPT.json | 1128 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/enemies/data/BUILD_RECEIPT.json | 1377 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/enemies/data/LEGACY_RULE_RECEIPT.json | 476 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/enemies/data/LEGACY_TIMELINE_RECEIPT.json | 774 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/enemies/data/VALIDATION_RECEIPT.json | 6071 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/equipment/data/native_audit_summary.json | 708 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/equipment/data/portable_test_summary.json | 193 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/jobs/provenance/EFFECT_CLOSURE_RECEIPT.json | 893 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/jobs/provenance/FINAL_RULES_REPLAY_RECEIPT.json | 20418 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/jobs/provenance/NATIVE_RECEIPT.json | 1693 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/jobs/provenance/PAP_FOOTER_RECEIPT.json | 2142 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/quests/validation/ARR_PREDICATE_RECEIPT.json | 585 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/quests/validation/CUTSCENE_CALL_LINK_RECEIPT.json | 430 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/quest_execution/validation/NATIVE_EXP_RECEIPT.json | 1143 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/quest_execution/validation/NATIVE_FIXED_REWARD_RECEIPT.json | 1015 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/quest_execution/validation/NATIVE_REWARD_SELECTION_RECEIPT.json | 1735 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/quest_execution/validation/NATIVE_SCENE_RECEIPT.json | 1036 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/quest_execution/validation/OBJECTIVE_GATE_TEST_RECEIPT.json | 203 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/quest_execution/validation/PROGRESS_CLASSIFICATION_RECEIPT.json | 1627 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/quest_execution/validation/TRANSACTION_TEST_RECEIPT.json | 213 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/quest_execution/validation/VALIDATION_SUMMARY.json | 2909 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/rotation/GATE_REPLAY_RECEIPT.json | 859 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/rotation/VALIDATION_RECEIPT.json | 7700 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/rotation/data/SCHEDULER_SCOPE.json | 2650 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/tw_protocol/data/lobby_native_audit_summary.json | 858 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/tw_protocol/data/native_audit_summary.json | 1088 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/tw_protocol/data/portable_test_summary.json | 191 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/world_rules/data/BUYBACK_NATIVE_VALIDATION.json | 653 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/world_rules/data/MGP_LUA_VALIDATION.json | 4773 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/world_rules/data/SERVICES_NATIVE_VALIDATION.json | 790 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/world_rules/data/TELEPORT_NATIVE_VALIDATION.json | 1149 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/world_server/data/TRAVEL_LAYOUT_VALIDATION.json | 6022 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/world_server/examples/transaction_demo/DEMO_RECEIPT.json | 1946 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/world_server/validation/EXTENDED_INTEGRATION_RECEIPT.json | 547 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/world_server/validation/INTEGRATION_RECEIPT.json | 267 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/modules/world_server/validation/NATIVE_BRIDGE_RECEIPT.json | 451 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_functional_audit/receipt_snapshots/world_views/validation_report.json | 16450 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| reviews/r9_functional_audit/receipt_snapshots/world_views/world_data_summary.json | 1514 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| reviews/r9_release/AUDIT_PATH_RECHECK.json | 155 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| reviews/r9_release/BASELINE_COPY_RECEIPT.json | 283 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_release/CLI_SMOKE_RECEIPT.json | 1163 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_release/DOC_VALIDATION.json | 6862 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/r9_release/MODULE_COPY_RECEIPT.json | 87834 | JSON/表格結構資料；文字線索 | OPEN | 有來源欄位/URL（未驗證） | False |
| reviews/r9_release/PACKAGED_DEMO_RECEIPT.json | 2379 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| reviews/world_native/FINDING_STATUS.json | 1212 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/world_native/NATIVE_REVIEW_RECEIPT.json | 2123 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |
| reviews/world_native/REVIEWED_SOURCE_PINS.json | 7404 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| reviews/world_native/SLOT35_DISPATCH_CASES.json | 591 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| world_views/implementation_contracts.json | 60057 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| world_views/source_index_summary.json | 361 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| world_views/table_receipts.json | 145489 | JSON/表格結構資料；文字線索 | OPEN | 未見明確來源 | False |
| world_views/validation_report.json | 16450 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 有來源欄位/URL（未驗證） | False |
| world_views/world_data_summary.json | 1514 | JSON/表格結構資料；文字線索 | 7.3／TW（文件自述，未驗證） | 未見明確來源 | False |

完整8157檔種類／大檔名稱見inventory.json。資料夾共約2.51 GB，超50MB、封存／執行／資料庫只記名稱與大小，不打開。Python程式只列種類，不複製程式碼。PDF未解析者OPEN。
抽查的十個一致結果偏重物理格式；對場景旗標、傷害規則、開場、原版登入等行為不構成可信度背書。
