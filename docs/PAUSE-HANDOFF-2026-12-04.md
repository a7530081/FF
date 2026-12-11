# User-requested pause and model handoff

The user explicitly requested a stopping point and a model switch. Stop development until the user resumes. All three active subagents (asset_recovery, asset_formats, v31_skill_audit) were interrupted. Preserve the complete V3.1 objective; no milestone or final game acceptance was granted.

## The user's decisive observation

The actual game still shows **no integrated skill VFX**. Parsing original AVFX/TMB, rendering isolated original particles, animation playback and audio are not an in-game spell. Do not describe source recovery or probe renders as visible gameplay effects.

The next implementation priority on resume is a visible, source-backed spell chain in the actual client: cast -> release/projectile where present in the original -> target impact -> cleanup/cancellation. Verify an actual cast in the game and retain continuous-motion or frame evidence. Explain honestly which parts are partial. Do not divert this priority into more inventory/count reports or unrelated polish. Keep missing native behavior explicit; no invented generic flash should be labeled original fidelity.

## Authoritative project state

- Read AGENTS.md, MASTER-SPEC-V3.1.md, retained V2 quality/source rules, progress.md, tasks.md and presentation-requirements.md.
- Original installation and extracted archives on D:/Download/FINAL FANTASY XIV TC remain read-only. Large caches remain local.
- Native player: 187 bones,13 exact selected clips, starter outfit colorset correction. Four original enemy variants have native animated scenes; original named clips verified in standalone captures.
- Native job gauges and ability icons are integrated; movement while casting remains45% speed. Combat34/34 and prior HTTP12/12 checks remain engineering evidence.
- `NativeMusic.gd` now plays source-linked exploration/battle/victory OGGs, source-tagged loops and a user volume slider. `MusicPlaybackCheck.gd` passed actual decoding and loop/end mixing for3tracks.
- The last **passing** actual client run before enemy-audio/environment changes was24.441s,3stages,5choices,settlement/newrun; music mixer captured1,227,776 frames. This is a short engineering route, not dungeon pacing acceptance.

## Latest run is a failure, not a pass

Current `evidence/client/full-run.json` and preserved `full-run-enemy-audio-first-failure.json` report **passed=false**,25.176s, reason `No original enemy release sound played`. Progression did complete, but the new audio assertion failed.

One Acid Mist release was accepted, no sound played, one source section skipped. The enemy effects manifest was being augmented during integration, so a publication race is suspected, not proven. The agent subsequently finished/froze the manifest and added typed skip diagnostics, but the actual full client has **not been rerun** after that correction.

- Frozen `state/conversion-cache/enemies/animated-effects/enemy-effects.json` SHA256: `442446906bf3ce47eefa40a686635ce04693e6d6aaca9d3c7a869ed31fb282d2`;6decoded C063 sections,5clock proofs.
- `NativeEnemyAudio.gd` supports exact C063 sections, native TMB offsets at30fps, snapshot-latency seeking, bounded voices/queue/dedupe, and muted test bus. `diagnostics.manifest` records the version loaded; `skip_history` distinguishes missing metadata/file, failed load and late arrival. Six standalone WAV/3D-playhead tests passed. Integrated audio is still unverified.
- `EncounterView.gd` integrates this adapter, compensates animation start for snapshot latency, retains death animation for recently defeated entities even across a stage change, clears old entities on new run, and exposes presentation evidence. Actual failed run recorded10source animation requests. Check death visuals/cleanup after resume; standalone pose evidence does not settle continuity.

## Scene/material changes

- Boss3 dual-layer shader is derived from original installed bg.shpk/DXBC; original UV0/UV2, alpha blend and native two-map inputs now apply to62surfaces. Third opacity material remains fallback.
- `NativeEnvironment.gd` and `arena-source-environment.json` replace generic directional light in the dungeon. Original cave sunlight/moonlight intensity0 is proven; source AMB+16local lights are retained. SH normalization, attenuation/radius and weather/time selection are explicitly candidate approximations.
- Latest actual inside-client screenshot `evidence/client/run-stage-3.png` is now a very dark green cave, no longer the bright white room. This is **not accepted visual quality**. Source-aware corrections need further comparison; do not hide the darkness/color limitations.
- TerritoryType1039 native sourceColumn12 WeatherRate0 resolves100% Weather2 (晴朗). ENVB also contains owner19 (黑暗); event-driven override selection is unknown. Temporary query `work/asset_formats/query_totorak_weather.py` contains the exact raw-column evidence. Do not assume the first ENVB/AMB slot is the correct combat state.
- asset_formats was interrupted during a follow-up monster material correction: Graffias's native diffuse really is black/yellow, but current monster materials omit characterlegacy colorset/normal/PBR. It intended to regenerate3model caches and rebuild scenes from existing animation configs, preserving native clips. Inspect actual derivative files before resuming; completion was not reported. Original sources are untouched.

## VFX recovery state (not live gameplay)

- Full bindings and source contracts are in the existing VFX cache; shared `magic_thm_end.tmb` -> `cmth_shoot1c.avfx` is a proven original Fire/Blizzard/Thunder release reference.
- `NativeVfxCurves.gd`:504cases match the pinned unchanged VFXEditor C# evaluator. `NativeVfxFrameInterpreter.gd` pools source particles/materials instead of rebuilding every frame. Frame-indexed Fire hit probe renders15supported source instances; full-effect fidelity remainsfalse.
- Strict capability handling currently supports only Firec1t component0 (weapon-tip binding BPID5) and Firet0t component0 (target damage-circle binding). Neither anchor has been proven in the live client. Do not substitute caster origin or n_buki_r and claim native binding accuracy.
- Starter weapon native skeleton has only n_root/n_hara; BPID5 is not an explicit tip bone there. Caster effects require further Windmill/model emitter/AxisY/loop/UV support. AVFX real-time frame rate remains independently unverified; TMB/PAP30fps does not automatically prove AVFX30fps.
- asset_recovery's latest lead: installed client strings identify exact original shader paths `shader/sm5/shpk/apricot_shape.shpk`, `apricot_model.shpk`, `apricot_powder.shpk`, `apricot_lightmodel.shpk`. Targeted shader extraction/disassembly can reuse asset_formats tools to verify actual particle shader behavior. Agent was interrupted here; inspect files rather than assume completion.

## Safe continuation

Do not restart extraction/scanning or overwrite originals. No new permission is needed for ordinary authorized development once the user resumes. Do not resume merely because a new model reads this file. User model switch alone is not a request to restart paused work.

For verification, use existing tools/Check-Client.ps1 -Render -FullRun (isolated saved state, hidden process, muted audio). Loopback requires the already established approved execution path in this environment. Do not call the latest test passing until it actually passes. No client/server test process was running when paused; last run exited6 and its server was stopped by the test wrapper.
