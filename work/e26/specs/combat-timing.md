# combat-timing

switch: OF_HIT_TMB (per-action delay) + OF_HIT_RESULT (EffectResultBasic 280; 1 = additive, 2 = monster-only replace) + OF_MOB_CASTBAR (enemy cast bar minus 0.3 s); all default off

# HP-after-hit timing: implementation spec (read-only investigation, nothing changed)

Labels: MEASURED-static = read from a project file or local data this session; INFERRED; OPEN = needs the live client. Line numbers are the current working tree.

## 1. Goal
With switches on:
- (a) a hit's HP lands at that action's own TMB C011 (fly-text) time instead of the uniform 0.6 s;
- (b) the landing is announced with EffectResultBasic (opcode 280), carrying the Effect's global sequence;
- (c) an enemy cast bar is sent 0.3 s shorter than the rules' cast while the effect still resolves at the rules' time.

With switches unset, every packet stays byte-identical.

## 2. Evidence

### How the front sends hits today (MEASURED-static, `work/original-client-run/bridge_front.py`)
- `:112` `HIT_DELAY_S = OF_HIT_DELAY_S`, default 0.6. Comment `:105-108` marks it implementation_choice "until a per-action source is found".
- Effect is sent in two combat places: `:3676` (ally/enemy, `e3.p_effect(tgt, act, self.global_seq, eff, a['rot'])`, `src` = attacker) and `:3825` (`_player_effect`). Both call `_note_hit(m)` right after (`:3677`, `:3827`).
- `_note_hit` `:3770-3779`: sets `hit_at[rid] = now`, calls `_push_hp(rid, now + HIT_DELAY_S)`, logs `HIT ... HP due +%.2f s`.
- `r_hp` `:3206-3229`: an hp message with `reason == 'effect'` is queued in `hp_q[rid]` with due `now + HIT_DELAY_S` (`:3214`). Later hp for the same actor queues behind it (`:3216`). MP goes out at once.
- `_push_hp` `:3790-3798` only raises a due time (`if d < due`), never lowers it.
- `_hp_release` `:3231-3250` applies via `_apply_hp`. The held death uses `hit_at + HIT_DELAY_S` (`:3245`).
- `r_death` `:3835` uses the same expression.
- `_apply_hp` `:3256-3301` sends `UpdateHpMpTp` (player `:3283`, ally `:3293`, monster `:3301`). `_apply_death` `:3856` sends `UpdateHpMpTp(0)`.
- `_hit_text_only` `:3781-3788` sends ActorControl 23 and calls `_note_hit` with no Effect sent, so `self.global_seq` is stale on that path.
- `_player_auto_effect` `:3760` pushes by `now + 0.1 + HIT_DELAY_S` while retrying.
- Only `e3.p_effect` (single target) is used in bridge_front (`:1814, 1833, 1967, 3676, 3825`); `p_aoe_effect` is never used there. An area spell is one Effect per target.
- Enemy and ally cast bar: `r_cast` `:3399` (enemy with footprint) and `:3403` (fall-through for ally or enemy) send `e3.p_actor_cast(act, secs, ...)` with the rules' `castSeconds`.

### Host side (MEASURED-static, `src/Reimagined.OriginalFront/Program.cs`)
- `:2487-2491` fills `hitIds[target] = e.InstanceId` (last hit per target per diff).
- `Show` `:2620-2624` emits `hp` with `reason="effect"`, `inst=<instance>`: one hp per actor per diff, even when several Effects hit it.
- Order inside a diff: companion and monster `Show` run before `Translate` (`:2524`); player `Show` runs after (`:2568`). So for monster and ally targets hp arrives before effect; for the player as target, effect arrives before hp.
- `:325` `HitDelaySeconds` reads the same `OF_HIT_DELAY_S`; `:2562` corpse linger = `3 + HitDelaySeconds`.
- Enemy `cast` message `:3226-3231`: `castSeconds` = rules footprint time, no `sheetCastSeconds`.
- Enemy effect `:3219` carries the TC action id, or 7 for old definitions.

### Opcode plumbing (MEASURED-static)
- `zone_c.py:209-220` `ipc(name, payload, opcode=…, src=…)` uses an explicit opcode when the name is not in `overrides`. The length check applies only to names in `OPS`. The scrambled check uses `SCRAMBLED` (`:40`), which does not contain 280.
- `data/original-client/opcodes-tc-7.3.json:1520` names 280 EffectResultBasic, `obfuscated: false`.
- `e3_exp.py:307-309` `send()` would look up an unknown name in `zs.opcode()` and raise KeyError. The new packet must therefore go through `self.c.ipc('EffectResultBasic', payload, opcode=280, src=target_actor_id)`, with no table edit.

### Packet layouts (MEASURED-static in `work/e26/ref/combat-timing.md:113-155`, from the local exe; not re-disassembled this session)
- EffectResultBasic 280 = 24 bytes: `+0` u8 count, `+4` u32 GlobalSequence, `+8` u32 (unread by the handler), `+0xc` u32 HP, `+0x10` u8 target index.
- The IPC source actor must be the actor that was hit. HP is written to the same field UpdateHpMpTp writes.
- Whether the client waits for this confirmation to show fly text: OPEN (`combat-timing.md:155`).

### C011 values (MEASURED-static this session)
- I parsed the local raw TMBs through `state/conversion-cache/vfx/actions/presentation.json` (`actions[id].release` → `sources[path].file`/`sha256` → `state/conversion-cache/vfx/actions/raw/<file>`).
- 127 of 127 actions in that manifest have exactly one C011; 0 sha mismatches.
- Values match `combat-timing.md:72-78`: Fire 141 = 26 frames, Blizzard 142 = 21, Thunder 144 = 27, Stone 119 = 30, Aero 121 = 30, Fast Blade 9 = 14, Fire III 152 = 34, Rage of Halone 21 = 43, Storm's Eye 45 = 45, Holy 139 = 60, Heavy Shot 97 = 40.
- Outliers: Manafont 158 and Swiftcast 7561 = 0; limit breaks 204/205 = 108/131.
- Actions 7 and 8 (auto-attack) are not in the manifest.
- 30 fps: `combat-timing.md:63` (project file `tools/engine_route/evidence/vfx/tmb-pap-clock-check.json`).
- "C011 is the moment the client shows fly text": INFERRED (`combat-timing.md:65`).

### Discrepancy to record
`combat-timing.md:61-62` says 1,652 reference TMB paths hash-equal a local file under `state/conversion-cache`. I count 435 `.tmb` files and 181 distinct hashes there (136 with C011). The 127-action table above is what is locally reproducible. PGL, LNC, ROG and ACN rows exist only in the unverified reference folder (`combat-timing.md:82`) and must not enter the data file.

### Enemy cast bar minus 0.3 s
INFERRED only (`work/e26/ref/monsters.md:16`, `:197-200`: international ACT logs, 15,498 of 15,531 rows; effect still at sheet time). No TC live measurement.

### Earlier pacing work (MEASURED-static, `docs/original-client-play.md`)
- `:2993-2997`: the E24 audit items that built the current hold.
- `:2994` and `:3014`: EffectResult never tried; on-screen HP-bar and fly-text timing never measured (owner P1–P3).
- Existing engineering check: `work/original-client-run/test_e24_timing.py`. Log gate: `work/e24/tools/hit_timing_gate.py`, which takes one uniform delay.

## 3. Switches (all default off, read once at import of the new module)
- `OF_HIT_TMB=1`: per-action delay. Optional `OF_HIT_TMB_CAP_S` (default 2.0) and `OF_HIT_TMB_MIN_S` (default 0.10).
- `OF_HIT_RESULT=1`: send EffectResultBasic 280 immediately before the existing UpdateHpMpTp at landing (additive). `=2`: diagnostic mode, monster targets only, sends 280 instead of the monster UpdateHpMpTp at `:3301`, to learn whether 280 alone moves the bar.
- `OF_MOB_CASTBAR=1`: enemy ActorCast seconds minus 0.3. Optional `OF_MOB_CASTBAR_CUT_S` (default 0.3).

They are separate because the three rest on different evidence (local data / OPEN / INFERRED), so a live failure stays attributable.

## 4. New files

### `work/original-client-run/hit_timing.py`
- `ON`, `RESULT`, `CASTBAR` from the environment. The table is lazy-loaded only when `ON`.
- `delay(action_id, default)`: `frames/30` clamped to [MIN, CAP]; a missing action or 0 frames returns `default` (= `bf.HIT_DELAY_S`).
- `hd(conn, rid, default)`: delay of the last noted hit on `rid`, else `default`.
- `hp_due_delay(conn, m, default)`: for `r_hp`. If an Effect for `m['inst']` to this rid was noted within 0.5 s (the player-target order, effect before hp), return `sent_at + delay - now` (≥ 0). Otherwise return `default` as a provisional value.
- `note(conn, m, now)`: for `_note_hit`.
  - Stores `hit_at[rid]` and `hit_delay[rid] = d`.
  - Retimes the held `hp_q[rid]` item with `reason == 'effect'` and matching `inst` (or empty inst) to exactly `now + d`. This may lower the due time; today's `_push_hp` cannot, so Fast Blade 0.47 or Shield Bash 0.30 would otherwise stay at 0.6.
  - Plain followers that shared the old due move with it. Order stays non-decreasing.
  - Arms a Timer on `conn._hp_release`. Returns `d` for the log line.
- `effect_sent(conn, m, global_seq)`: appends `{seq, inst, t, amount, heal}` to `conn.hit_seq[rid]`; drops entries older than 5 s.
- `result(conn, rid, hp)`: for each pending entry of `rid`, `conn.c.ipc('EffectResultBasic', struct.pack('<B3xIIIB7x', 1, seq, actor_id, hp, 0), opcode=280, src=actor_id)`, then clear. `actor_id` = `conn.player` for the rules player, else `conn.actors[rid]['id']`. Nothing is sent if there is no pending entry (text-only hits, DoT ticks).
- `bar(actor, secs)`: `secs - CUT` when `CASTBAR` and `actor['kind'] == 'enemy'` and `secs >= 0.5`; otherwise `secs` unchanged.

Stated limits:
- FIFO per target is kept, so a 0.47 s hit queued behind a 1.5 s hit on the same target still waits.
- One hp per actor per diff means several Effects landing on it in the same diff are all confirmed with the final HP.

### `data/original-client/action-hit-frames.json` (generated)
- Row: `{actionId, name, tmb, sha256, c011Frame, seconds, source: "local-tmb"}`.
- Header: fps 30, generator name, manifest sha256, the count, and the note that C011 = fly text is INFERRED.
- Expect 127 rows.

### `tools/original-client/build_action_hit_frames.py` (generator)
- Reads only `state/conversion-cache/vfx/actions/presentation.json` and the raw files it names; verifies each sha256; takes the first C011 (tag `C011`, `<IHH` size/id/time at +4, size in 0x10/0x14/0x18/0x1c, the same parse as `work/e26/ref/tools/combat-timing_tmb_local.py:17-27`).
- No install-folder read, no reference-folder read.
- `--check` mode regenerates in memory and diffs.

### `work/original-client-run/test_hit_timing.py` (new checks, see §6)

### `work/original-client-run/golden/hit-timing-off.json`
Captured from the tree before any hook is added.

### `work/e26/tools/hit_timing_gate2.py`
Log gate that reads the per-hit delay from the `HIT … HP due +X s` line instead of one argument, and pairs `ERB` log lines with the released HP.

## 5. Hooks in existing files

### `work/original-client-run/bridge_front.py`
1. Import block near `:40-65`: `import hit_timing as ht` (plain import; the module has no side effects when the switches are off).
2. `r_hp` `:3214`: `HIT_DELAY_S if reason=='effect'` → `(ht.hp_due_delay(self, m, HIT_DELAY_S) if ht.ON else HIT_DELAY_S) if …`.
3. `_hp_release` `:3240`: before `self._apply_hp(m)` add `if ht.RESULT and m.get('reason') == 'effect': ht.result(self, rid, m['hp'])`.
4. `_hp_release` `:3245` and `r_death` `:3835`: `+ HIT_DELAY_S` → `+ (ht.hd(self, rid, HIT_DELAY_S) if ht.ON else HIT_DELAY_S)`.
5. `_note_hit` `:3776-3779`: `if ht.ON: d = ht.note(self, m, now) else:` the existing two lines with `d = HIT_DELAY_S`. The log line keeps its exact format and prints `d`.
6. After the Effect sends at `:3676` and `:3825`: `if ht.RESULT and amount: ht.effect_sent(self, m, self.global_seq)`. Not in `_hit_text_only`.
7. `_apply_hp` `:3301` (mode 2 only): skip the monster UpdateHpMpTp when `ht.RESULT == 2` and a 280 was just sent for this rid. Player, ally, revive, raise and party-list branches are untouched.
8. `_apply_death` `:3856`: before `UpdateHpMpTp(0)` add `if ht.RESULT: ht.result(self, m['id'], 0)` (a monster killed this diff gets no hp message).
9. `r_cast` `:3399` and `:3403`: `secs` in `p_actor_cast` → `ht.bar(a, secs)`. The MOBCAST log keeps printing the rules' seconds.

`_player_auto_effect` `:3760` is unchanged: the auto-attack has no C011 and falls back to 0.6 through the table miss.

### `src/Reimagined.OriginalFront/Program.cs` `:325`, `HitDelaySeconds` getter (one expression)
- When `OF_HIT_TMB == "1"`, return `Math.Max(value, cap)` (cap = `OF_HIT_TMB_CAP_S`, default 2.0), so the corpse linger at `:2562` still covers the latest fall.
- Off: unchanged value.
- This file is not on the Codex future-patch list.
- Alternative with no .NET edit: accept a visible corpse time up to 1.4 s shorter.

No edit to `ClientQuests.cs`, `Quests.Checks/Program.cs`, `test_event_flow.py`, `test_scene_flow.py`, `scene_flow.py`, `e3_exp.py` or `zone_c.py`.

## 6. New checks (`test_hit_timing.py`, fake bridge that records `(name, payload bytes, src)` for both `send` and `c.ipc`)
1. **Off golden.** With all three switches unset, a scripted sequence must reproduce `golden/hit-timing-off.json` exactly (names, payload bytes, src, order). The golden is captured on the pre-hook tree with the same script (`--record`). The script covers:
   - monster hit from the player with seq > 0;
   - ally hit;
   - enemy hit on the player (effect-before-hp order);
   - lethal hit plus death;
   - auto-attack while idle and while busy (text-only);
   - DoT tick;
   - plain regen hp;
   - enemy cast with and without footprint;
   - ally cast.
   
   Also assert `ht.ON`, `ht.RESULT`, `ht.CASTBAR` are False and the table was not loaded.
2. **Data.** `build_action_hit_frames.py --check` is clean; every row's sha256 equals the manifest's; spot values 141 = 26, 142 = 21, 144 = 27, 119 = 30, 9 = 14, 21 = 43; no row for 7 or 8.
3. **`OF_HIT_TMB=1`.**
   - Fast Blade HP lands at 0.47 ± 0.05 s after the Effect (lowering works).
   - Rage of Halone lands at 1.43 s.
   - An unknown action lands at 0.6.
   - Player-target order (effect then hp) lands at the action delay.
   - A second hp never overtakes.
   - Death is sent after the lethal landing.
   - MP is still immediate.
   - Cap and min are applied.
4. **`OF_HIT_RESULT=1`.**
   - Exactly one 24-byte opcode-280 packet per Effect that had an amount.
   - `src` = target actor id; `+4` = that Effect's global seq; `+0xc` = the hp of the UpdateHpMpTp that follows; packet order is 280 then UpdateHpMpTp.
   - None for text-only hits or DoT ticks.
   - A lethal hit gives 280 with hp 0 before the death packets.
   - Mode 2 drops only the monster UpdateHpMpTp.
5. **`OF_MOB_CASTBAR=1`.** Enemy ActorCast f32 at +8 = secs − 0.3 on both branches; ally cast and player `actorcast` unchanged; secs < 0.5 unchanged.
6. **Existing checks unchanged.** `test_e24_timing.py` must still pass with switches unset (not run this session: a suite is running).

## 7. Existing flows that could be disturbed
Every combat flow passes through `r_hp` / `_note_hit` / `_hp_release` / `r_death` / `_apply_death` / `r_cast`:
- the two live-verified class quests (`docs/claude/now.md:9`) with their kill steps;
- the E24 live batches and the Sastasha duty runs (`docs/original-client-play.md:2993-3014`);
- quest battles.

Off-state proof: check 1 (byte golden), check 6, and the fact that every hook is an `if ht.X` guard whose else-branch is the current expression. `ht.py` reads no file and sends nothing when the switches are unset.

On-state risks are in `open_items`.

## files_to_touch
- D:/Download/remake/work/original-client-run/bridge_front.py
- D:/Download/remake/src/Reimagined.OriginalFront/Program.cs

## new_files
- D:/Download/remake/work/original-client-run/hit_timing.py
- D:/Download/remake/work/original-client-run/test_hit_timing.py
- D:/Download/remake/work/original-client-run/golden/hit-timing-off.json
- D:/Download/remake/data/original-client/action-hit-frames.json
- D:/Download/remake/tools/original-client/build_action_hit_frames.py
- D:/Download/remake/work/e26/tools/hit_timing_gate2.py

## live_observations
- Baseline, switches off, screen recording: Fire (141) on a field monster. Count frames from the cast bar finishing to the damage number, and to the HP bar moving. Expected if C011 is right: number about 0.87 s after the Effect, bar at 0.6 s today.
- OF_HIT_TMB=1 as THM: Blizzard, Fire and Thunder should drop the bar in the same frame as the number (0.70 / 0.87 / 0.90 s). As GLA: Fast Blade (0.47 s) should no longer drop the bar after the number.
- OF_HIT_TMB=1, lethal hit: the monster falls when the number appears, not before; the corpse stays about 3 s before disappearing.
- OF_HIT_RESULT=1: no disconnect or freeze; number and bar unchanged or better; the damage number is not shown twice; no 'cannot use now' (LogMessage 579) lockup over about 20 casts.
- OF_HIT_RESULT=2 (diagnostic, monsters only): does the monster HP bar still drop? This tells whether 280 alone updates HP.
- OF_HIT_RESULT=1, enemy hits on the player: the player HP bar and party-list HP drop when the hit lands, and MP does not jump.
- OF_MOB_CASTBAR=1 on a telegraphed monster skill (e.g. a 2.5 s or 3.0 s cast): the cast bar fills about 0.3 s before the damage; the ground marker still disappears at the hit; stepping out during the last 0.3 s still avoids damage.
- Auto-attacks (Action 7/8) with OF_HIT_TMB=1: still use 0.6 s; note whether the number appears earlier or later than the bar, to pick a measured value.

## open_items
- OPEN: whether C011 is the client's fly-text moment relative to Effect receipt (INFERRED from the VFXEditor name and same-frame hit VFX, combat-timing.md:65), especially for cast-time spells where the Effect is sent at the rules' cast end.
- OPEN: whether the client accepts opcode 280 in our stream, and whether fly text or hit reaction waits for the confirmation (combat-timing.md:155; function 0x1408b82d0 not read). The front has never sent it, so the current unconfirmed state is the live-verified one; sending it is the riskiest of the three changes.
- INFERRED: target index 0 for a single-target Effect, and +8 = actor id (the handler does not read it).
- INFERRED: enemy cast bar minus 0.3 s comes from international ACT logs only (monsters.md:16). The host's enemy castSeconds is the rules footprint time and was not checked against the sheet cast; the 0.5 s lower guard is an implementation choice.
- Discrepancy: combat-timing.md:61-62 claims 1,652 locally hash-equal TMBs; I count 435 .tmb files / 181 distinct under state/conversion-cache. Only the 127 actions in state/conversion-cache/vfx/actions/presentation.json are locally reproducible.
- Coverage gap: PGL/MNK, LNC/DRG, ROG/NIN, ACN/SMN/SCH actions and auto-attack 7/8 have no local TMB and fall back to 0.6 s. Extending needs the existing targeted tool tools/engine_route/prepare_action_library.py --only (not part of this change); auto-attack needs a weapon-timeline source or a live measurement.
- Design limit: per-target FIFO means a short hit queued behind a long one (e.g. the player's 0.47 s behind an ally's 1.5 s on the same monster) still waits. One hp message per actor per diff means several same-diff Effects are confirmed with the final HP, not intermediate values.
- Risk: delays up to the 2.0 s cap (Holy 60 frames; limit breaks clamp) hold HP and the fall longer; kill-credit and loot messages are not held, so a quest counter can tick before the monster visibly falls. This already happens at 0.6 s and gets wider.
- Risk: a player Effect waiting on a client request (pending, flushed after 1.5 s at bridge_front.py:3662) keeps today's behaviour, where the provisional 0.6 s HP can land before the Effect. Not made worse, not fixed.
- The Program.cs getter hunk is small but in a file with uncommitted Codex layers; apply it after those are committed, or skip it and accept a shorter corpse time.
- Not done this session: no build, no test run, no exe re-disassembly. The 280/994 layouts are taken from combat-timing.md. Later, statuses could ride on EffectResult 994 instead of a separate StatusEffectList; out of scope here.

# CRITIQUE

verdict: The spec is sound with the switches off, but has on-state design defects that must be fixed before it is implemented. Nothing in it disturbs the two live-verified flows when OF_HIT_TMB, OF_HIT_RESULT and OF_MOB_CASTBAR are unset.

What I re-derived from the working tree (all MEASURED-static, nothing built or run except two short read-only Python reads):
- Every cited bridge_front.py line is correct: :112, :3206-3229, :3231-3250, :3256-3301, :3399/:3403, :3676-3677, :3746-3768, :3770-3779, :3781-3788, :3790-3798, :3825-3827, :3835, :3856. p_effect has exactly five call sites (:1814, 1833, 1967, 3676, 3825) and p_aoe_effect none.
- Program.cs :325, :2487-2491, :2524, :2562, :2568, :2620-2624, :3219, :3226-3231 are as described. Companion and monster Show runs before Translate; player Show runs after.
- Opcode path holds: zone_c.py:209-220 accepts an explicit opcode for a name outside OPS; 280 is not in SCRAMBLED (:40); opcodes-tc-7.3.json:1513-1520 names 280 EffectResultBasic, obfuscated false. e3_exp.py:307-309 plus zone_c.py:491-492 would raise KeyError for an unknown name, so going through self.c.ipc is right. The '<B3xIIIB7x' pack is 24 bytes and matches combat-timing.md:120-129.
- Data holds: presentation.json has 127 actions, each release TMB has exactly one C011, 0 sha mismatches; spot values 141=26, 142=21, 144=27, 119=30, 121=30, 9=14, 152=34, 21=43, 45=45, 139=60, 97=40, 158=0, 7561=0, 204=108, 205=131; no rows for 7 or 8. 435 .tmb files, 181 distinct hashes.
- work/e24/tools/hit_timing_gate.py does take one uniform delay argument.
- No collision with the Codex-reserved files. bridge_front.py is clean in git; Program.cs is modified (uncommitted Codex layers) but is not on the reserved list.

The defects are listed in wrong_or_unsupported; four of them (1-4) change what the client would see with the switches on.

## wrong_or_unsupported
- Hook 3 (ht.result before _apply_hp at bridge_front.py:3240) sends opcode 280 in cases where no HP packet goes out today. _apply_hp's player branch returns early at :3259-3260 (pending raise), :3261-3275 (staged native revive, HP sent only at the end) and :3276-3277 (native dead). A 280 there writes HP onto a dead player before SetMode 1, contradicting the spec's own statement that revive and raise are untouched. On-state only.
- result() flushes every pending entry for the rid with the HP being released. Two hits from different diffs (two hp_q items, e.g. 900 due +0.87 s and 800 due +1.2 s) are both confirmed on the first release with hp 900, and the second release sends no 280. Entries must be paired to their own hp item (by inst or a per-rid generation stamped in r_hp). Check 4 has no multi-hit case, so it would not catch this.
- Text-only hits get the TMB delay. _hit_text_only (:3781-3788) shows the number at once with ActorControl 23 and then calls _note_hit; with hook 5 that becomes ht.note and applies the action's C011 (Rage of Halone 1.43 s, Holy 2.0 s). HP would then drop long after the number, worse than today's 0.6 s. That path should keep HIT_DELAY_S or a short fixed value.
- hp_due_delay cannot work under OF_HIT_TMB alone. It needs the last Effect's instance and send time per rid, but note() stores only hit_at and hit_delay, and effect_sent (which stores inst and time) is gated on OF_HIT_RESULT. The player-target order (effect before hp) would fall back to 0.6 s unless note() also records m['instance'].
- The stated design limit is incomplete. Program.cs:2491 keeps only the last hit instance per target per diff, so when two Effects hit one target in the same diff only the last one's note() matches the hp item. The combined HP lands at the last hitter's delay: a Fire (0.87 s) followed by a Fast Blade (0.47 s) drops both amounts at 0.47 s, before Fire's number. The first non-matching note() must not leave the item below the largest delay; use the max of the delays noted for that diff.
- Live observation 3 ('the corpse stays about 3 s') contradicts the proposed Program.cs hunk. With HitDelaySeconds = max(value, cap 2.0) the host despawns 5.0 s after settlement, so the corpse stays about 5.0 - d s after the fall (about 4.1-4.5 s for common actions). Without the hunk it is 3.6 - d (1.6 s at the cap). 'About 3 s' is true for neither.
- The 'discrepancy' with combat-timing.md:61-62 is not shown to be one. work/e26/ref/tools/combat-timing_tmb_local.py:9-12 counts reference paths whose sha equals a local file; many paths can share a hash, so 1,652 paths against 181 distinct local hashes is not a contradiction. The 1,652 figure itself is unverified this session (it needs the reference folder's tmb_files). The 127-row conclusion stands either way.
- 'C011 relative to Effect receipt' is treated as the only open point for cast-time spells. For the local player's own instant weaponskills with seq > 0 (Fast Blade and similar), the client may start the timeline at its own request, not at Effect receipt (INFERRED, not measured here). Then frames/30 counted from the Effect send overshoots by the request-to-Effect gap. This is OPEN and missing from open_items.
- 'Enemy cast bar minus 0.3 s' is specified against the rules' castSeconds, but the rule in monsters.md:16 and :197 is defined against the Action sheet cast. The host value is (ResolvesAt - Tick) from the monster-skill data (Program.cs:3226; MonsterSkills.cs:51) and was not checked against the sheet. The spec does label this INFERRED; the point is that the subtraction is only right if the two are equal.

## missing
- OF_HIT_DELAY_S=0 makes OF_HIT_TMB=1 silently inert: r_hp (:3213) and _note_hit (:3774) both short-circuit on HIT_DELAY_S <= 0, and hooks 2 and 5 sit behind those tests. The spec should state this, or log one line at start when both are set.
- Cleanup of the new per-rid state. r_despawn (:3164) clears only hp_q, death_q and hit_at; hit_delay and hit_seq are not in the hook list. r_raise despawns and respawns the same rid at :4010, so stale entries can survive. Either add the two keys to the :3164 tuple (one-token hunk) or have ht drop state when hit_at for the rid is gone.
- No check covers the Program.cs hunk, and the file currently carries uncommitted Codex layers. The spec's own no-.NET alternative is safe: with the 2.0 s cap the fall is at most 2.0 s after settlement and despawn is at 3.6 s, so the fall is never lost. Recommend that as the default and defer the hunk.
- The generator finds C011 by raw byte search. It should assert exactly one accepted C011 per file and fail otherwise (true for all 127 today), rather than silently taking the first.
- Enemy actions are not covered and the spec does not say so. Monster Effects carry the TC action id (Program.cs:3219), but the 127-action manifest is player kits plus a few others (364, 786, 1933 ...), so nearly every monster skill falls back to 0.6 s. presentation.json has an enemyAttacks section (32 entries) that was not examined.
- Check 3 needs cases for: two Effects on one target in the same diff with different delays; a text-only hit under OF_HIT_TMB; player-target order with OF_HIT_RESULT unset. Check 4 needs: two diffs pending on one rid; player target while player_native_dead or pending_raise (expect no 280).
- Off-state proof should also assert that importing hit_timing with the switches unset creates no attributes on the connection (hit_delay, hit_seq) and opens no file; the golden only proves packet bytes. The golden directory work/original-client-run/golden and work/e26/tools do not exist yet and must be created.
- test_e24_timing.py's fake c.ipc has no src keyword (:90, :105, :130, :138, :149). That is harmless with the switches off, but it means that file cannot be reused for on-state checks; the new test file needs its own fake, as the spec proposes.
- Live list additions: (a) a client-initiated instant GCD with seq > 0, recording when the animation starts relative to the Effect; (b) OF_HIT_RESULT=1 while the player is dead and being raised; (c) two attackers on one monster (player plus recruited ally) to see the combined-HP landing.

## corrected_points
- Move the 280 send to where HP is really sent. Either call ht.result from inside _apply_hp immediately before the three sends at :3283, :3293 and :3301, or keep hook 3 and make ht.result return without sending when rid is the rules player and player_native_dead or pending_raise is set.
- Pair confirmations to hp items. In r_hp, stamp each queued effect item with a per-rid generation (or keep its inst); effect_sent tags entries with the generation current at send time; result(conn, rid, hp, item) sends only that item's entries. Entries for an Effect sent after its HP was already released should be dropped, not attached to the next release.
- Text-only path keeps the old delay. Have _hit_text_only pass a marker (for example a copy of m with a text-only flag, or a second argument to _note_hit that defaults to the current behaviour) so ht.note returns HIT_DELAY_S for it. The off-state bytes are unchanged because the default argument path is the existing code.
- note() must record the instance and send time per rid under OF_HIT_TMB itself, so hp_due_delay works without OF_HIT_RESULT. When several Effects hit one rid before its hp item is released, retime the item to the maximum of their landing times, never below.
- Default to no Program.cs edit. Document the corpse time as 3.6 - d s with OF_HIT_TMB on (1.6 s at the 2.0 s cap) and fix live observation 3 accordingly. If the hunk is added later, the expected corpse time is 5.0 - d s and it needs its own check.
- State that OF_HIT_TMB requires OF_HIT_DELAY_S > 0 (the default 0.6 qualifies) and that OF_HIT_DELAY_S=0 still means the pre-E24 behaviour.
- Replace the 'discrepancy' item with: the 1,652-path figure counts reference paths, not local files, and was not re-run; only the 127 actions in presentation.json are reproducible from local data, and only those enter the data file.
- Add to open_items: the C011 reference point for the local player's instant actions (request time or Effect receipt) is OPEN; if it is the request, the delay must be reduced by the measured request-to-Effect gap for seq > 0 instants.
- For OF_MOB_CASTBAR, first confirm statically that the monster-skill castSeconds equals the Action sheet Cast100ms/10 for the rows in use; apply the cut only to rows where it does, and keep the >= 0.5 s guard labelled as an implementation choice.
- Hook list after corrections, bridge_front.py only: import; r_hp :3214; _hp_release :3245; r_death :3835; _note_hit :3776-3779; after the Effect sends at :3676 and :3825; _apply_hp send sites (or guarded hook 3); _apply_death :3856; r_cast :3399 and :3403; r_despawn :3164 key tuple; _hit_text_only :3788. Each is an 'if ht.X' guard whose else-branch is the current expression, so the off state stays byte-identical. No reserved Codex file is touched.