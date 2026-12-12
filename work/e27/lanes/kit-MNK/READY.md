# kit-MNK READY

Verdict: READY to integrate. This is engineering-checked in a scratch copy only, not client or play evidence.

Switch: `OF_E28_KITS=MNK`. When it is unset, the loader and all hooks are inert. The switch-off goldens are unchanged: starters 27/0, roles 26/0, rotation 12/0, and PglRotation 13/0.

Apply order:
1. rotation-PGL FINAL 02. This is required.
2. `git apply work/e27/lanes/kit-MNK/kit-mnk.patch`. It adds 8 new files.
3. The HOOKS.md hooks H1-H6, or `apply_hooks.py <root>`.
4. Build and run tests/Reimagined.E28KitMnk.Checks. Expected result: 17/0.

Unblocks:
- MNK 武僧 Lv30-100 automatic rotation for the player and AI companions, on the same planner path. It covers:
  - every MNK action and trait from the local sheets, with quest gates;
  - the 鬥氣, fury, 脈輪 and 太陰/太陽鬥氣 gauges;
  - 震腳 and the 必殺技 outcomes;
  - the Lv92 象形拳 upgrades and 絕空拳/乾坤鬥氣彈;
  - single-target and AoE brackets at 30/50/60/70/80/90/100.
- The MNK side of job-MNK quest-chain playback.

Conflicts and dependencies:
- It requires rotation-PGL 02: H4 anchors on its Casting.cs line, and the kit reuses its ids, keys and furies.
- It touches the same Kit.cs and Casting.cs areas as other kit lanes:
  - H1, H2, H5 and H6 only insert lines.
  - H3 replaces the `requires-` line in ResourceRestriction. No other lane replaces it.
- kit-DRG adds a different src/Reimagined.Runs/E28Kits.cs loader. This lane uses E28KitMnk.cs, with data file names that its loader ignores, so both can land. A later merge of the two loaders is optional.
- The melee role actions (`melee.*`) are left to whichever lane owns them.
- Front: the MNK gauge_wire table and the 25764 必殺技 button mapping are OPEN.
