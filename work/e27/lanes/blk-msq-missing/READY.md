# READY: blk-msq-missing

**Verdict: data-ready for integration review; nothing becomes playable by applying it.** `git apply --check` exits 0. The checker reports 0 errors. Every file is new, and the register is inert. Every scene binding is INFERRED, and nothing was played in the client.

## What it unblocks (derived from `data/story/msq/chain.json` and `work/e27/lanes/arr-quest-status-v2.json`)

- **66280 蠻神拉姆 → 66282 從森林歸來.** These sit at route positions 67/68 (uldah), 66/67 (gridania) and 65/66 (limsa). The direct successor 66283 不祥的感覺 has `previous [66282]` and is `playable-untested`, with `upstreamNotPlayable [66282]`. The direct predecessor 66279 巴斯卡隆的禮物 is also `playable-untested`. However, v2 lists `upstreamNotPlayable [66050]` for 66280: 66050 千獄深處的響聲 waits on `instance-duty`, so the 66280 → 66282 → 66283 segment stays behind that capability. These two definitions remove only the missing-data stop at this point. Each route has 916 quests after 66282.
- **66053 陰雲籠罩 → 69403 靜止的時間.** 69403 is `playable-untested`, with `upstreamNotPlayable [66053]`. The upstream 66393 憤怒土神泰坦 is `waiting-capability: eobj-interact, instance-duty`, so this branch also waits on that.
- **Eight quests drop their kill-name gates:** 65610, 65801, 65855, 66601, 66611, 66613, 66617 and 66629. Their other gates are unchanged: order-dp scenes, the K2 kill + talk rule, and capabilities.

## Integration order

1. Apply the patch and run `check_blk_msq_missing.py`.
2. Load the three MSQ definitions into the definitions consumer. They are not offered until the front serves these capabilities:
   - `eobj-interact` (enter-area for 66053 and 66282);
   - `emote`, plus an EObj-target emote rule, and UI8BH = 1 after accept (`e27.eventItemGrant`) for 66280.
3. For the eight kill-name files, prefer them over the definitions-e25d entry for the kill field only.

## Live checks needed (from `register.json`)

- 66280:
  - On accept, the letter 2000596 is given and cutscene 242 plays.
  - /張望 at 指定地點 (Level 4269047) plays scene 3.
  - The hand-over to 沃爾賽勒 plays scene 7, then scene 8.
- 66282: entering 砂之家 plays cutscene 96.
- 66053:
  - Entering 砂之家 plays scene 3.
  - 諾拉克希亞 plays the three cutscenes.
  - Menu choice 3 at 伊琉德 leads to reward and cutscene 248.
- Kill quests: the nameplates at the listed Level rows match the bound names.

## Still OPEN (exact datum in `reexamine-34.json`)

- **13 quests are OPEN:** they have scene gaps where all candidates are empty handlers, or no QB prompt (65612). 65684 also has no kill-name source.
- **10 are PARTLY:**
  - QB prompt scene located but the actor not settled: 65592, 65662, 65886, 65975, 66103, 70127;
  - single-candidate scene gap: 65800, 65854, 65889;
  - kill name done by class-PGL but the seq 4 scene still OPEN: 66098.
