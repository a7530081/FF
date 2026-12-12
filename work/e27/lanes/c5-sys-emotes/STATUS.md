# c5-sys-emotes STATUS

Deliverable: c5-sys-emotes-0001.patch (new files only; `git apply --check` from repo root: OK), HOOKS.md (one optional front log line, no host hook).
Patch files: data/original-client/e27-sys-emotes/{emotes.json,register.json}, work/original-client-run/e27_emotes_{build,gate,test}.py.
Switch: OF_E27_EMOTES=1 (default off; gate.describe raises PermissionError when off; nothing is called until HOOKS.md is applied).

## One version chosen
The behaviour that already exists is the E26-stations path (OF_QUEST_EMOTE): bridge_front.py CT500 branch echoes ACS 290 and sends the `emote` rules message;
QuestHost.OnEmote -> RunService.QuestEmote -> QuestRules.Emote (ClientQuests.cs:433) checks step type, emote id, target NPC and distinct-NPC count.
Codex's solo-round2 emotes/rules.patch is a second rule set for the same job, so it is NOT adopted.

## Decisions
| Item | Decision | Reason |
|---|---|---|
| Codex rules.patch (Emotes.perform credit + once-per-target) | 先留 | Duplicates QuestRules.Emote + OnEmote; its key (quest,seq,emote,target) adds nothing the distinct-NPC rule lacks. Not copied. |
| Emote catalogue (TC names, timeline0, unlockLink, hasCancel; 278 rows) | 接 | Re-derived from Emote.exh/exd here (MEASURED: sheet rows; Emote.exh column type/offset pairs checked in build script). Names verbatim. |
| Quest use-emote cross-check | 接 | MEASURED: definitions-e25d.json has 14 use-emote steps; all emote ids (11,12,23,30,41,59) are in the sheet; only 59 帝國式軍禮 (66057, 66540) has a nonzero UnlockLink (23). |
| CT500 diagnostic log (name, needsUnlock, noTarget sentinel 0xE0000000) | 接 (log only) | Layout +4 emote, +0x18 u64 is MEASURED once (work/e26/ref/eobj-area.md sec. 4). |
| Unlock gating by UnlockLink | 先留 | Meaning of UnlockLink ids (23, 263...) not resolvable locally; the client gates its own menu, our unlock-state packet is not documented. OPEN. |
| Cancel (HasCancelEmote) | 先留 | No documented C2S/S2C cancel packet; only 2 of 278 rows have the flag. OPEN. |
| Server-sent timeline | 先留 | The client plays from its own sheet via ACS 290; nothing to send. |
| Host (src) code | 先留 | Nothing new needed; QuestHost already credits. |

## Evidence labels
- MEASURED: Emote sheet rows (e.g. 12 質疑 timeline 702; 180 好熱 unlock 263); 14 quest steps; CT500 no-target sample; bridge_front.py CT_EMOTE branch; ClientQuests.cs:433-440.
- INFERRED: column NAMES UnlockLink(col 23)/HasCancelEmote(col 15)/ActionTimeline[0](col 1) come from Codex's R10 schema file (clue; type/offset matched, meaning not confirmed locally). The same schema names TextCommand/Icon/Order columns whose values do not look like those names, so those are not used.
- OPEN: target encoding of a CT500 at a placed NPC; C2S 994 (docs/original-client-event-packets.md:155 "Emote start?"); whether the client lets the player do emote 59 without an unlock packet; 65996 seq 5 (emote 11, no NPC target).

## Ran
`e27_emotes_test.py` in a scratch tree outside the repo (project venv, -I -B -X utf8): 10/10 including re-derive equality with the sheet. `git apply --check` OK. Did not run the suite runner, any host, or the client.

## Shortest live measurement
In game: do /dance(跳舞, 11) at an NPC, then emote 59 (帝國式軍禮) without it unlocked, then /cry with no target. Read the OF log: CT500 value at +0x18 for a targeted emote, whether 994 arrives, whether emote 59 is selectable. That settles target form, 994 and unlock gating.

## Owner decisions (conservative defaults taken)
- Whether locked emotes (59) should be granted by the server: default = no change (client decides).
- Whether to add a cancel path: default = none.
