# enc-x2-d1 READY
Verdict: ready-data-only (default-off). Engineering checks only; nothing seen in the client.
Switch: none needed; every file has `registered:false, enabled:false`. Nothing reads `data/original-client/encounters/`.
Unblocks: per-duty trash placements (CFC 17-24), boss kits (auto + id-bearing abilities on cooldown, 改編 fallback), adds, coffer rows and reward numbers for 2.1-2.3 dungeons, once a loader and `duties/cfc-17..25.json` exist.
Conflicts: `.gitignore` ignores the new folder (see HOOKS.md item 1); the task path `data/original-client/encounters` differs from the existing `spawns/encounters`; CFC 17-25 still lack duty files/index entries (duty2x-a). 25 has no placements; 21/23/25 finals held.
Needs live: boss HP, timelines, death-to-clear trigger, coffer/exit flow.
