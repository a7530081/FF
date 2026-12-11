# Original THM / BLM VFX restoration

Status (2026-12-04): a shared, data-driven cast → release → impact chain runs in the playable client for
every Action row the job catalogs and encounter configs name. See "Integrated spell chain" at the end of
this file for what a player sees, the measured timing and the list of source features that are still not
drawn. The chain is partial: trails, lightning strips, lasers, decals and discs are skipped and counted.
No formal visual parity with the original client is claimed. The earlier sections record the isolated
component work the chain builds on.

## Authoritative local outputs

- `state/conversion-cache/vfx/ability-vfx.json`:42source-backed curated abilities,
  original Action IDs and audited cast/release/hit dependencies.
- `source-manifest.json`:60immutable source dependencies for Fire141,
  Blizzard142 and Thunder144, catalog IDs, local raw files and SHA256.
- `decoded-manifest.json`:7TMB and12AVFX structurally decoded with no errors.
- `textures/texture-export.json`:41native ATEX decoded without recoloring.
- `runtime-contract.json`:original scheduler/timeline items, emitter spawn
  curves/items, particle types, transforms/RGB/alpha/UV curves, texture indices,
  bind properties and validated embedded AVFX geometry. Unknowns remain explicit.

Duplicate AVFX Item/ItPr blocks contain cumulative snapshots. The final block
is selected, following VFXEditor, rather than emitting every duplicate snapshot.
Native curve keys preserve int16frame/type and float3data. Type0is spline,
1linear,2step. For scalar curves dataXYare tangent weights andZis value;
RGBcurves carry originalRGB instead.

## Exact release chain

Fire release uses `cbbm_mgc_thm_3`. Original C012 events reference
mgc_fire1c0t/c1t atframe14, mgc_fire1t0t at26, mgc_fire1t1t at28.
The separate fire_hit TMB references t0t at0. Blizzard release uses
`cbbm_mgc_thm_3b`, with mgc_blizad1t0h at15. Thunder uses
`cbbm_mgc_thm_3c`, caster mgc_thnd1c0c at0 and t0c at27.

C002nestedreferences resolve magic_thm_end.tmb, which in turn references the
original shared cmth_shoot1c.avfx. Its reuse is a source relationship.
C012decoding retains both origins/types/IDs, vector pointers for scale,
rotation, position, RGBA, visibility and actor/track associations. These
are not silently simplified to one generic target location.

player-starter.scn contains13native clips, including separate
cast_release_blizzard and cast_release_thunder. Fire remains cast_release.
Native PAP sampling uses30fps in the pinned mature preview implementation;
this does not establish the independent AVFX frame rate. Preserve original
frame values. An experimental display clock must be labeled explicitly.

## Actual rendered evidence and limits

`tools/engine_route/evidence/vfx/fire-hit-component.json` and frame00/02/03/
06/09/12PNGs show the original Fire-hit Quad component0 advanced through its
13original frame values, using source scale/RGB/alpha/SclA curves. This is an
isolated source component test. Native implicit quad dimensions, exact
TCATMax composition, complete emission, attachment and shader parity remain
unaccepted. The original A8glow texture storesRGB0and its mask in alpha;
the adapter routes it as a mask, leaving the exported PNG unchanged.

NativeVfxParticle capability checks reject unsupported non-Quad/non-additive/
non-screenbillboard geometry, active secondary/distortion textures, random
life/transform/color channels, animated UV/rotation and soft-particle depth.
They must not be silently ignored to accept arbitrary AVFX files.

NativeVfxCurves implements the pinned mature scalar evaluator, including
quantized spline tangents, step, repeat/add pre/post behaviors and axis links.
504cross-language cases against the unchanged C#source evaluator passed with
maximum absolute error4.89e-15. This validates curve math, not whole effects.

NativeVfxFrameInterpreter adds an explicitly opt-in experimental point-emitter
generation plan, initial scheduler/timeline selection, native count/interval
curves, child lifetimes and source position/scale/rotation inheritance. It
rejects nested/model/random emitters, unsupported particle components and
unknown creation/inheritance modes. Fire-hit testing planned15supported
component instances and rendered43native frames, preserving5unsupported
particle reasons. Evidence is fire-hit-emitter.json and emitter-frame PNGs.
CrTm semantics, binder/native spatial parity and shader parity still prevent
whole-effect acceptance. JSON enum values are explicitly cast before
membership tests, avoiding Godot float-vs-int Array.has mismatches.

NativeVfxBindings resolves both C012 binding origins/types before the AVFX
point reference. Callers must supply actual origin/fit_ground/damage_circle
or original named bone transforms. Missing anchors are rejected; actor origin
is not used as an automatic substitute for a requested damage circle. The
Fire-hit binder specifically requests target DamageCircle. Optional context
is accepted by advance_native_frame; absent context is explicitly reported as
isolated-source-frame-space. String Name blocks are decoded as native strings,
avoiding their accidental reinterpretation as apparent nested tags.

Validated embedded AVFX geometry is also retained: original half4positions,
normal/tangent bytes, color, all4UVsets, triangle indices and emission vertices.
Finite values, serialized strides and vertex index bounds pass for the current
12effects. Blizzard's original ice models are available for the next model
particle adapter; no primitive substitute is assigned to unsupported models.

## Primary references and attribution

- [VFXEditor pinned source](https://github.com/0ceal0t/Dalamud-VFXEditor/tree/49012104303caae373ac4b37b385a3affedca472):
  AVFXparticle/emitter/timeline/binder definitions, TMB C002/C010/C012/C063
  pointer layouts and AvfxCurveEvaluator. MITlicense preserved under
  tools/engine_route/licenses/VFXEditor-LICENSE.
- [Physis AVFX format](https://github.com/redstrate/Physis/blob/main/src/avfx.rs):
  reversed4byte tags/alignment and embedded36byte draw vertex/triangle layouts.
  Sourceheader attributes JoshuaGoins, GPL3or later. Unknown render features
  are not supplied by its placeholder blocks.

The Dinstallation and extracted archives remain read-only. No whole-library
rescan or re-extraction was performed. Large raw assets remain local.

## Black Mage release at Ley Lines deployment

The TC PvE Action 3573 黑魔紋 uses `chara/action/ability/thm_black/abl012.tmb`. At its C063 event the client plays index 0 of `SE_VFX_Abi_Blm_MagicCircle_c.scd` on the caster. A C012 event at native frame 16 starts the caster-origin effect `abi_thm_abl012c4m.avfx`. The client draws its two embedded electric meshes with their original primary texture, UVs and color, opacity, brightness, scale and rotation keys. Its two source emitters create six instances in total. The local preparation command supports `--job ley-lines` and `--sound-tool`. [Recorded source files and emitter frames](../evidence/client/ley-lines-release-source.json) · [Official Taiwanese job guide](https://www.ffxiv.com.tw/web/intro/guide/battle/blackmage/)

An isolated level-62 character had already acquired the skill. Pressing its ordinary hotbar icon generated an authoritative deployment, started the decoded SCD in Godot and produced three simultaneously visible native meshes in the captured frame. The scene still uses a local 30 fps presentation clock and approximate material blending. The other three action-specific AVFX, the shared ability-end effect and full native shader behavior remain outside this release playback. [Rendered release](../evidence/client/controls/ley-lines-release.png) · [Action and audio playback record](../evidence/client/controls/ley-lines-release.json)

### Persistent Ley Lines on the ground

TC VFX row 377 resolves to `vfx/common/eff/abi_thm_abl012m.avfx`. Its three embedded mesh records match the C1 release AVFX referenced by Action 3573, including the flat 664-vertex, 632-triangle crest spanning approximately 6.25 m. The common file contains an indefinite emitter and seven native textures. The row identification rests on the matching release meshes, the native resource name and the indefinite ground timeline. The official job guide specifies a 3 m radius and a duration of 20 seconds. [Native asset, dimensions, emitter and texture hashes](../evidence/client/ley-lines-ground-source.json) · [Taiwanese Black Mage job guide](https://www.ffxiv.com.tw/web/intro/guide/battle/blackmage/)

Godot draws the three flat crest layers with native vertex positions, both UV channels, original texture masks, color keys and scrolling tracks. The crest follows the terrain under each vertex. Native projected glow, the upright rim and the game's full emitter and shader composition remain open. The server supplies each active caster's center and deployment tick. Retrace moves the existing crest while preserving its original duration. Between the Lines targets the updated center.

An isolated level-96 character uses the normal hotbar for all three actions. The rendered check records the caster moving away from the circle, relocation without extending its expiry, return to its new center, and removal from both the authoritative snapshot and the rendered scene at expiry. [Gameplay check and measured coordinates](../evidence/client/controls/ley-lines-ground.json) · [Stationary ground crest](../evidence/client/controls/ley-lines-ground-stationary.png) · [Relocated crest](../evidence/client/controls/ley-lines-ground-retraced.png)

## Conjurer spells and White Mage healing

TC Action rows 119, 120, 121 and 135 reference seven TMB timelines, nine AVFX effects and 22 primary ATEX textures. Stone, Cure, Aero and Cure II use the shared caster release from `magic_cnj_end`. The target events point to `mgc_ston1t0h`, `mgc_kearu1t0h`, `mgc_aero1t0h` and `mgc_kearu2t0h` at native timeline values 2, 20, 2 and 20. Sound paths remain in the local manifest.

`prepare_conjurer_vfx.py` preserves source hashes, native mesh geometry, UVs and color, alpha, brightness, scale and rotation tracks. Stone uses the native 66-vertex rock and impact dust. Aero uses three embedded meshes. Cure attaches its two source violet powder layers to the recipient. Cure II adds its own 96-vertex rotating rings and mirrored four-quadrant glow. On very bright ground the client preserves the texture hue to keep the hit legible. The receiving actor follows authoritative movement. Powder distribution, the presentation clock and the timing of impact against HP recovery are adapted. The Cure II polyline particle, secondary material channels, exact native bindings and original audio playback remain open.

The RTX 4090 Godot check renders 13 charge, release and impact samples. It checks both healing tiers on a moving ally against dark scenery and on the moving caster against white scenery. Instant Aero generates its release and impact. The [measurements and image names](../evidence/client/conjurer-effects.json) accompany the [render check](../tests/client/ConjurerEffectCheck.gd).

## Marauder starter weaponskills and defensive actions

Local TC Action 31, 37, 46, 48 and 7531 resolve to the Heavy Swing (wsh001), Maim (wsh004), Tomahawk (ws_s05), Defiance (abl006) and Rampart (rol001) timelines. Running prepare_conjurer_vfx.py with --job marauder resolves seven TMB files and thirteen AVFX files, and exports 47 primary source textures. The local manifest retains source paths, hashes, timeline entry times, particles, native meshes and color tracks. The optional --sound-tool resolves each timeline's C063 SCD and exports its selected audio section through the existing native audio bridge.

Heavy Swing uses wax_heavy1c0h, the 24-point wax_heavy1c1h trail and wax_heavy1t0h on the target. Maim uses wax_mame1c0t and wax_mame1t0t. Tomahawk uses wax_axts1c0s at windup, the embedded cutter model of wax_axts1c1s in flight and wax_axts1t0s at the target. Defiance references abi_veng1c0s through its own TMB, and Rampart references pc_rol001c0c. The client positions defensive effects on the moving caster and schedules weapon effects and sounds from the source actor, track and entry times using its 30 Hz presentation clock. The arc, distribution of selected particles, blend modes and one-texture material rendering approximate the original. Bone-bound placement, secondary texture stages and the full AVFX scheduler remain open.

The isolated MarauderEffectCheck.gd compares three release frames and five impact or defensive frames against a blank stage, and checks the Tomahawk projectile mesh and its progress between the actors. It verifies eight source SCD playback events plus nonzero captured audio in the muted mixer for all five skills. Measurements, source sound paths and image filenames are in evidence/client/marauder-effects.json.

### 超壓斧

台服 Action 41 的施放時間軸 11589 在第 1 格開始播放雙手斧動作 `cbbm_ws_s12`，持續 55 格。客戶端按 30 fps 播放。18 種身形各有可載入的動作庫，中原男性與拉拉菲爾男性使用自身 PAP，其餘 16 種採共用 PAP 並轉至各自的原生骨架。官網確認此招於 10 級學得，以自己為中心攻擊 5 公尺內的敵人。[台服戰士指南](https://www.ffxiv.com.tw/web/intro/guide/battle/warrior/) · [台服動作、特效與音檔來源](../evidence/client/overpower/sources.json)

施放時間軸含兩個 AVFX 與原始揮斧聲。受擊時間軸 1940 對每個實際受傷者發出兩個 AVFX。兩條時間軸都引用同一個打擊 SCD，本作以施放第 17 格對齊受擊第 2 格，每位實際受擊者各播放一次。顯示層保留來源貼圖、雙層 UV、內嵌網格及原始色彩軌。發光網格目前畫出其帶貼圖的表面，投射至場景的光、地面投影環和隨機粒子分布仍待還原。

採石場實測由 10 級斧術士選取東側小蠍，走到西側小蠍與守衛之間並按下快捷欄。兩名受擊者各出現兩組原生 AVFX、各有一次原生打擊聲，範圍外的東側小蠍保留滿血。另外在 18 副角色骨架執行同一個播放元件，分別確認右手武器骨在三個取樣點確實移動。重建用 `tools/engine_route/prepare_overpower.py`，實測用 `tools/engine_route/check_overpower.py --render`。[實機短片](../evidence/client/overpower/cast.webp) · [雙目標命中](../evidence/client/overpower/impact.png) · [實機記錄](../evidence/client/overpower/gameplay.json) · [18 種身形的武器骨取樣](../evidence/client/overpower/body-poses.json)

## 吟遊詩人戰歌與失血箭

台服 Action 114「賢者的敘事謠」於 30 級學得，快捷欄使用原圖 2602。時間軸 11897 的第 1 格啟動 `cbbm_mgc_sng_3`，並呼叫共用時間軸的 `cmsn_shoot1c`。第 16 格播放歌曲 `SE_Vfx_Magic_Brd_mgc08_c.scd` 與專屬 `mgc_bw008c0p`。兩項特效均繫於詩人。該技能是瞬發能力，實作沿用完成動作。受益者依權威 Status 2217 取得戰歌狀態，原命中時間軸 1875 沒有額外的受擊聲光呼叫。[台服吟遊詩人職業指南](https://www.ffxiv.com.tw/web/intro/guide/battle/bard/) · [時間軸、圖示、原音及 PAP 證據](../evidence/client/bard/source.json)

台服 Action 110「失血箭」使用原圖 361、時間軸 359 與雙手弓 PAP `cbbp_u_ws_s01`。原始 C043 於第 44 格移除搭弓的箭，持續 36 格。目標 AVFX 第 45 格開始放出粒子，第 46 格播放打擊 SCD。本作以第一個目標粒子出現時間銜接箭矢抵達，使用武器原生箭模型。各款身形分別載入以原始弓動作製成的動畫庫。原始特效的光照投射、地面投影環與隨機發射量仍待還原。

實測使用兩個獨立帳號同時進入風切採石場，詩人親按兩顆快捷欄按鈕。詩人和幻術士各自的客戶端都觀測到同一首戰歌、同一支箭、三個原生音效事件及雙方的增益來源。兩個視角均擷取到詩人身周的歌環和守衛身上的箭擊。重建工具為 `tools/engine_route/prepare_bard_presentation.py`，雙人實測為 `tools/engine_route/check_bard_presentation.py --render`。[詩人視角](../evidence/client/bard/bard-ballad.png) · [隊友視角](../evidence/client/bard/peer-ballad.png) · [失血箭命中](../evidence/client/bard/bard-bloodletter.png) · [雙人實測事件](../evidence/client/bard/peer.json)

本次錄製另存為 5.4 秒的實機動圖，包含唱歌、拔箭及守衛中箭。立體聲檔直接擷取同一場技能音軌。[實機動圖](../evidence/client/bard/performance.webp) · [實機聲音](../evidence/client/bard/performance-audio.wav)

## Integrated spell chain (2026-12-04)

### Data path

`tools/engine_route/prepare_action_library.py` reads every `sourceActionIds` row in `data/jobs/*.json` and
every encounter Action row in `config/` (74 rows: 61 player, 13 enemy). It resolves Action →
ActionTimeline → TMB → AVFX/ATEX/SCD with targeted single-file reads and writes
`state/conversion-cache/vfx/actions/` (`presentation.json`, `audio-bindings.json`, 181 AVFX, 938 textures).
Nothing is scanned. Two story-monster skeletons (`m0002`, `m0013`) have an unsupported EID layout and are
listed under `unresolvedActions`; 19 encounter attacks have no Action row and keep their existing
presentation (`enemyAttacksWithoutActionRow`).

Per Action the manifest holds the cast effect (`VFX` row and the shared class cast effect), the C012 calls
of the release timeline with nested C002 timelines flattened, the separate hit timeline, the C010 motion
takes, C063 sounds, the sounds named by AVFX emitters (`SdNm` bank + `SdNo` entry) and `impactFrame`.

`impactFrame` is the source frame at which the recipient is struck. It is derived in this order and the
rule used is stored as `impactSource`: arrival of a Linear binder that carries the effect from caster to
target; the release-timeline target sound that equals the hit-timeline sound; the first target-bound
particle; the first target-track event. Fire 141 = 29, Blizzard 142 = 17, Thunder 144 = 29.

### Client

- `NativeActionLibrary.gd` parses the manifest and decodes textures on worker threads. Textures and sounds
  for each actor's loadout are prefetched when the loadout is first seen.
- `SpellEffects.gd` drives one chain for every row: cast start (`charge`, held and looped while the
  authority reports the cast), `release` on `cast-completed` / `utility-used` / `enemy-attack-resolved`,
  the recipient's part of the release timeline (`impact`), and the hit timeline (`hit`). Rows with an
  older typed presenter (archer, marauder, conjurer, Ley Lines, Acid Mist and the typed rows in
  `ActionPresentation.gd`) keep it unless the client runs with `--generic-actions`.
- `NativeTimelineVisual.gd` draws Powder, Windmill, Model, Quad and LightModel-with-mesh particles with
  the source texture, blend mode, UV scroll, colour, alpha and scale curves. New in this pass: emitter
  repeat interval, particle loop range while a cast is held, Linear and Spline binder travel from the
  caster bind point to the recipient, emitter scale and offset inheritance (`ICbS` / `ICbP`), step keys,
  weapon effect points for all 17 catalog weapons, and bind-point fallbacks that are counted.
- Every skipped particle is recorded with a reason in `SpellEffects.evidence().skippedParticles`.
- The release animation comes from the Action's own C010 take. Only the five thaumaturge takes are packed
  in the player scenes; other `cbbm_mgc_*` takes fall back to `cast_release` and are counted under
  `clipSubstitutions`. Weaponskill and ability takes are not packed.

### Impact alignment (presentation only)

The authority applies damage in the same tick as `cast-completed`. The client withholds that amount from
the shown enemy health, the target bar and the defeat animation until `impactFrame / 30` seconds after the
release, then shows the number. Authority state is untouched. Periodic damage shows its number only.
The damage number is a project label; the original fly-text ULD is not restored.

A server field would remove the client-side ledger: `impactDelayTicks` on `damage` / `healed` /
`enemy-hit` events (`impactFrame × 2` at 60 Hz), taken from the same manifest.

### AVFX frame rate

AVFX frames are played at 30 per second, the same clock as TMB. The evidence is internal consistency of
the source files, not a comparison with footage. For every effect carried by a Linear binder, the binder's
arrival frame must coincide with the target-side events of the same timeline:

| Action | Carried effect | Arrival if 30 fps | Target events | If 60 fps |
|---|---|---|---|---|
| 46 飛斧 | wax_axts1c1s | 18 | sound at 19 | 4 frames early |
| 141 火焰 | mgc_fire1c0t | 29 | effects at 27 and 29, sound at 28 | 5 early |
| 147 中火焰 | mgc_fira1c0t | 27 | effect at 26 | 5 early |
| 3561 光陰神的禮讚凱歌 | mgc_bw002c0c | 16 | effect at 17 | 8.5 early |
| 36989 耀星 | mgc_thm016_c0v | 24 | effect at 24 | 11.5 early |

All five agree within one frame at 30 fps. `evidence/client/spell-chain/coverage.md` holds the table.

### Source features not drawn

(First pass. Polyline, Line, Laser, Decal, DecalRing and Disc are drawn since the second pass; see "Spell
chain, second pass" below for the current list.) Counted per effect in
`evidence/client/spell-chain/coverage.md`: particles without a primary texture, random emitter ranges (`XR`/`YR`/`ZR` curves, creation count curves and probability),
emitter rotation inheritance, distortion and normal maps, soft-particle depth and source lighting.
Spline binders are drawn as a straight carry. Emitter scale is sampled continuously while the emitter
lives; whether the source samples it only at creation is not established.

Cast sounds come from `sound/vfx/SE_VFX_common.scd` entries (102 shared thaumaturge cast, 85 fire, 86 ice,
89 thunder, 110 shared release). Their descriptors carry flag `0x10000`, which the local Lumina copy does
not name. They decode under every other check of the single-sound renderer, so they are played; the
meaning of that flag is open. Five emitter sounds are rejected and listed under `unsupportedEmitterSounds`.

The hit reaction of a struck monster is described under "Monster hit reaction" below.

## Spell chain, second pass (2026-12-05)

The shared library was rebuilt after the job catalog grew: 113 Action rows, 263 AVFX, 1,334 textures.
Evidence tiers used below: *static* = analysis of the built library; *headless* = the client chain ran
against a private authority without a display; *rendered* = frames captured from the playable client.

### Particle types drawn now

`NativeParticleShapes.gd` builds geometry for the types that are neither a camera quad nor an embedded
model. Counts, widths, lengths, radii, angles and colours come from each particle's type `Data` block,
which the builder now exports (`data`, `dataCurves`, `textureSlots`; binder `point1` / `point2` / `life`).
The AVFX file does not say how the game turns those numbers into vertices. What is inferred is listed so
it can be corrected against footage:

| Type | Library particles | Drawn as | Read from source | Inferred |
|---|---|---|---|---|
| Polyline 6 | 103 | camera-facing ribbon | point count `PnC`, width `Wd` x begin/centre/end `WdB/WdC/WdE`, colours `ColB/ColC/ColE`, length `Len` | the ribbon follows the positions the particle held over its last `Len` frames; begin = newest point; U runs along the ribbon |
| Line 3 | 53 | one-pixel segment | `Len`, `ColB`, `ColE` | the segment runs along the particle's local +Z |
| Laser 4 | 2 | two crossed strips | `Len`, `Wdt` | local +Z, crossed layout |
| Disc 12 | 94 | flat ring, V around | sweep `Ang`, radius `RB/RE`, width `WB/WE`, edge colours `CEI/CEO`, segments `PCnV` | `R` is the outer radius and `W` the width inwards (83 discs use R = W = 1, 2 use R = W = 0.5, the other 9 W < R) |
| Decal 10 | 44 | flat panel at the actor's base | scale X/Y | drawn flat, not projected onto terrain |
| DecalRing 11 | 15 | flat ring at the actor's base | scale, `WID` | `WID` is the band width as a share of the radius; no terrain projection |

- **Disc plane.** It follows from the data rather than from taste. The 9 discs on a world rotation base
  carry no rotation (ground rings). 84 of the 85 discs on rotation base 5 / 6 (screen / camera billboard)
  carry X = 90 degrees, which faces the viewer only if the ring starts in the XZ plane. Discs on a camera
  base are now turned to the camera before their own rotation is applied.
- **Spline binders.** A spline binder whose middle point has a random range (`bRng`, `RnPX/Y/Z`) bends the
  carry as a cubic curve through start, the two middle points and goal; one random offset is drawn per
  particle. Whether the game re-rolls it every `RnPT` frames is not established. Thunder 144's two bolt
  ribbons use this.
- **Trails on a bound particle.** A Polyline that is not carried by a binder trails the actual past
  positions of its bind point. If that point never moves the ribbon has no length; the layer is then
  counted under `skippedParticles` as `shape-never-drawn` instead of being reported as drawn.
- **Particles without a map.** A particle whose primary slot has an empty texture list and no other slot
  is drawn from its vertex and curve colours when it is a Line, Polyline or Disc. Embedded Model / LightModel
  particles without a map are not drawn (`model-without-map`, switch `DRAW_MAPLESS_MODELS` in
  `NativeTimelineVisual.gd`, off): drawn that way one of them was an opaque purple dome in Thunder III
  (`mgc_thng1t0c` #19, blend 1), so their blend is not understood yet. A particle with only a distortion or secondary map (`TD`, `TC2`..`TC4`) is not drawn as a solid and
  stays skipped as `distortion-or-secondary-map-only`.
- **Still not drawn** (static count over all 113 rows, per emitted particle; see `coverage.md`):
  4,302 drawn, 283 skipped = zero-life 119, embedded model without a map 99 (LightModel 82, Model 17),
  distortion or secondary map only 62 (LightModel 33, Model 19, Disc 7, Quad 2, Decal 1), bind point
  unsupported 2, Powder without a map 1. Also not implemented:
  random emitter ranges (`XR/YR/ZR`, creation count and probability curves), emitter rotation inheritance
  (`ICbR`), the Polyline edge colours (`CoEB/CoEC/CoEE`) and centre point count, particle velocity (a Line
  does not streak along its motion), distortion and normal maps, soft-particle depth, source lighting.

### Size at the default camera distance

Checked against the source numbers before treating it as taste. No scale or bind-point error was found, so
nothing was enlarged.

- **Units.** Embedded model particles carry their own vertex positions; camera quads are one unit wide times
  the particle scale. In the same effect both come out at the same order of size (Fire 141 impact: model
  layers 4.7 to 7.5 m and quads 4.8 to 6.3 m across the bounding-box diagonal at their largest, most of it
  while fading), so the quad unit is not undersized against the models.
- **Emitter scale.** Fire's impact emitters carry scale 0.3 with scale inheritance, applied since the first
  pass. The bright core of the Fire burst is therefore about as tall as a 1.8 m reference post.
- **Bind point.** Fire's impact layers bind to the recipient's origin (its base), not its body centre. On a
  tall monster the burst sits at the feet. That is the source binding.
- **Higher tiers are large in the source.** Blizzard III 154: ground disc up to 14 m. Fire II 147: ground decal
  7 m, dome layers above 25 m diagonal. Thunder III 153: target layers above 20 m diagonal.
- **Evidence.** `tests/client/ShapeRenderCheck.gd` builds each release timeline through the same
  `NativeTimelineVisual` calls as the chain, between two 1.8 m posts 12 m apart, with no authority and no
  fight: `evidence/client/spell-chain/shapes-standalone/` (`report.json` with per-layer reach, frames,
  `sheet-fire-thunder.jpg`, `sheet-blizzard3-fire2-thunder3.jpg`). Rendered, RTX 4090; another agent's Godot
  started near the end of that run, which matters for timing only and no timing is taken from it.
- **Doubtful in those frames.** The frames were taken while map-less embedded models were still drawn:
  Thunder III shows an opaque purple dome and Fire's impact one extra orange shell. Both are off now and the
  frames were not retaken. Fire II's ground decal shows a grid pattern, which may be a wrong tiling of
  its map. A dark halo stays around the caster after the release rings fade (blend of a `cmth_shoot1c`
  layer); it was not compared with the first-pass frames. Neither was resolved.

### Monster hit reaction

`MonsterHitReaction.gd` (a `SkeletonModifier3D`) plays a monster's own `cbba_add_dmg_f` over whatever
clip its AnimationPlayer is playing, started when the damage is shown (the impact frame for rows on the
shared chain; periodic damage plays none). Nothing is substituted for a model without the clip.

- **What the converted clip holds.** The exported clip stores full poses. On all 16 converted Western
  Thanalan monsters the last frame equals the skeleton rest pose on every bone (0.0 degrees, 0 m) and the
  frames before it converge on it, so each bone's layer is its difference from rest. The first frame is
  already displaced (median bone 10 to 24 degrees); the widest offsets fall between 0.1 and 0.5 s.
- **Project choices, not source.** The layer is composed in the bone's own space and faded in over two
  frames. Local files do not establish the game's composition space or fade.
- **Evidence (standalone scene, not a fight).** `tests/client/MonsterHitReactionCheck.gd` plays idle on each
  converted scene, triggers the reaction through the same call the chain makes and compares the posed
  skeleton with an idle-only copy: all 16 play, idle keeps playing underneath and the pose returns to idle
  afterwards (`evidence/client/spell-chain/hit-reaction/report.json`, stills and `contact-sheet.jpg`).
- **Superseded** by "Hit reaction decode" below: weight and caps now apply.
  rears belly-up; the full-pose still made by the territory spawn build shows the same). Whether that
  matches the original is not established; treat the reaction as unverified until compared with footage.
- **Gap in the playable client.** No enterable route spawns a model that has the clip. The encounter,
  job-trial, story-battle, field-hunt and Sastasha scenes were converted without `cbba_add_dmg_f`
  (their manifests list idle, death and attacks only), and `EncounterView` does not load
  `territory-monsters/w1f1/enemies.json`. In a fight every hit is therefore counted as
  `clip-not-converted|<rig>` in `SpellEffects.evidence().hitReactions`. Converting the clip for those
  scenes belongs to their converters (`prepare_job_trials.py`, `export_enemy_animation.py`).

### Actions that produced no release in the kit run (partial; work stopped here)

Headless, authority build 2026-12-04T23:08:41 (`be3d0412b2001063`), fixture: level-100 black mage alone in
Windcut Quarry (`evidence/client/spell-chain/why2-*`, `pre-*`). For every row the command left the client
(`commandLeftClient`), and the reason below is the authority's own reply shown in the client status line.
None is a client drop.

| Action | Authority reply with no setup | After `~blm.fire_shift` prelude |
|---|---|---|
| Transpose 149 | `no-element-to-swap` | not rerun (authority did not start) |
| Aetherial Manipulation 155 | client gate: needs an ally target, none selected; nothing sent | - |
| Thunder III 153, Thunder IV 7420, High Thunder 36986, High Thunder II 36987 | `requires-thunderhead` | released and drew |
| Manafont 158 | `requires-astral-fire` | released and drew |
| Amplifier 25796 | `requires-elemental-aspect` | released and drew |
| Despair 16505 | caster was down in that batch | released and drew, instant in that state |
| Flare Star 36989 | `requires-astral-fire` | `insufficient-astral-soul` (needs six Fire IV; not reachable before the lone caster dies) |
| Umbral Soul 16506 | `requires-out-of-combat` | not reachable inside an encounter |
| Paradox 25797 | `requires-paradox` | not attempted |
| Foul 7422, Xenoglossy 16507 | `insufficient-polyglot` | needs 30 s of Enochian; not reachable in the fixture |
| Ley Lines 3573 | accepted (a second send answers `cooldown`) | the row is on its older presenter, which writes no chain log: a blind spot of the check, not a rejection |
| Meteor 205 | not determined (caster down, then the authority did not start) | - |

Open: the instant rows above reported the number 455-480 ms after release. That came from a 0.5 s pause the
check itself made after the click; the pause is removed but the rows were not rerun, because the authority
would not start while the job catalog was being edited (`Invalid native job quest chain`, `E-handler ...`).
The authority's default rules do not interrupt a hardcast on movement (`CombatRules.MovementInterruptsHardcasts
= false`), so the check's interrupted-cast case remains a synthetic `cast-cancelled`.


### Monster hit reaction: why it is off (2026-12-05)

`MonsterHitReaction.HIT_REACTION_ENABLED = false`. The layer produced widest single-bone offsets of 41 to 170 degrees (before, from
`evidence/client/spell-chain/hit-reaction/report.json`, standalone `--measure` run); a real flinch is small. After: the reaction is
disabled, outcome `disabled`, 0 degrees on all 16 converted monsters (`report-default.json`, headless). The cause was not found; what was
established with the converted scenes (probe scripts kept in `work/spell_chain/AdditiveProbe*.gd`, output `additive-probe*.txt`):

| Model | widest bone offset from rest (deg) before | posed difference from idle (deg) before | after (switched off) |
|---|---|---|---|
| m0007 | 120.7 | 164.5 | 0 |
| m0014 | 109.9 | 109.9 | 0 |
| m0019 | 84.4 | 96.3 | 0 |
| m0030 | 55.2 | 53.4 | 0 |
| m0034 | 45.9 | 55.0 | 0 |
| m0036 | 93.6 | 143.5 | 0 |
| m0040 v3 | 66.8 | 130.8 | 0 |
| m0041 v2 | 79.2 | 86.2 | 0 |
| m0045 | 170.3 | 156.8 | 0 |
| m0056 v2 | 49.5 | 34.4 | 0 |
| m0080 | 121.4 | 156.9 | 0 |
| m0082 | 145.6 | 179.4 | 0 |
| m0133 | 124.3 | 99.1 | 0 |
| m0142 | 50.8 | 72.9 | 0 |
| m0026 | 61.4 | 117.8 | 0 |
| m0153 | 41.1 | 57.3 | 0 |

- **(a) Conversion.** No project tool treats additive clips: `export_native_clip.export` hands the PAP animation to XAT
  (`toFbxAnimation`) and nothing reads or sets a blend hint. On m0007 the exported clip's last frame equals the skeleton rest pose on all 57
  rotation tracks (0.0 degrees), the same as the earlier result on 16 models. A raw delta clip would end on identity, so XAT output is
  "reference pose combined with the delta" (consistent with a Havok additive layer sampled on the skeleton reference pose). Against the
  skeleton rest pose the deltas are still large: 45 of 57 m0007 tracks exceed 20 degrees, pelvis `n_hara` 67, `j_sebo_a` 121. Using the first
  frame of idle, move, attack or death instead of rest as the reference is worse (peak 116 to 172 degrees, mean 35 against 17), so the rest pose
  is the best of the references tried and "wrong reference pose" does not explain the size.
- **(c) Composition.** The angle of `rest^-1 * q` equals the angle of `q * rest^-1`, so parent versus own-space composition or pre- versus
  post-multiplication changes the axis, not the size. The size is in the decoded track.
- **Skeleton scale.** The idle clip itself differs from the rest pose by a mean of 23 degrees and up to 71 on m0007 (move 70, attack 95, death
  173). Offsets of tens of degrees are normal for these skeletons, so the converted rest pose is not a neutral pose and "small" cannot be
  judged against it.
- **Shape of the clip.** Frames 0 and 1 hold a different axis (about -Z, 71 and 77 degrees) from the rest of the clip (about X, 26 degrees
  rising to 121 at 0.10 s, then decaying smoothly to 0 at 1.3 s). The full-pose still `evidence/territories/w1f1/monsters/m0007b0001-v0001-hit.png`
  shows an upright bird with head thrown back and open beak, an intelligible cry pose.
- **(b) Blend hint / (d) bone subset.** Not established: the PAP binding's `blendHint` is not exposed by the XAT commands used and the Havok
  binding was not parsed; no local file names a bone mask. Next step for whoever continues: parse `hkaAnimationBinding.blendHint` of
  `cbba_add_dmg_f` in `monster.pap` (m0007 `f7d728b3...`) and sample the animation without the reference pose, or find the engine's blend weight
  for the reaction. Re-enable only after `MonsterHitReactionCheck.gd --measure` shows small flinches on every converted monster.

## Spell chain follow-up (agent B, 2026-12-05): cause table, release takes, A/B status

Rendered evidence (contact sheets read by hand): `evidence/client/spell-chain/r2-thm`, `r2-blm-a`, `r2-blm-b` (default camera) and `r2-orbit-fire2` (orbit camera, Fire II: charge, release, orange swirling decal around the target 0.6 to 2.2 s after release, numbers on the impact frame; no grid reproduced in these frames). Orbit runs for Blizzard III and Thunder III failed at entry (`libraryReadyMs` 20000, no combat state under foreign Godot load) and are NOT rendered evidence.

Cause table for the "no release" actions (headless runs k7-*, `work/spell_chain`):
- Released with numbers on time: Fire 152 shift, Thunder IV, High Thunder I and II, Despair, Fire IV, Transpose (no target event in its timeline, so no number is expected).
- Ley Lines 3573: released; the only failure was the check expecting the weapon voice, the typed presenter uses different voices. The check now recognises the typed release and records `typedVoicesPlayed`.
- Meteor: "hotbar button unavailable" is a prerequisite, not a presenter defect (button state recorded in `buttonState`); the run must first set up its requirement. Not yet confirmed as released.
- Manafont, Amplifier, Paradox, Umbral Soul, Flare Star, Foul: queued in `work/spell_chain/tail.sh`; no result yet at time of writing, so they remain unverified.

Release takes (item 3): `tools/engine_route/prepare_release_motions.py` resolves Action row -> AnimationEnd ActionTimeline (Key, ActionTimelineIDMode) -> PAP -> take for archer/bard, marauder/warrior, conjurer/white mage (50 rows, 0 gaps). The headless check `tests/client/ReleaseMotionCheck.gd` passes (evidence `evidence/client/spell-chain/release-motions/report.json`). Rendered confirmation that these clips play in the client is still pending. Gladiator/paladin: no library rows and no GLA scene in Main.gd `job_scenes`, recorded as a gap.

Generic-path A/B (item 4): not completed. Rendered A/B runs (`work/spell_chain/ab2.sh`) were blocked by foreign Godot instances (exit 3 retries) and an earlier mis-chosen ARC spell (Straight Shot needs Hawk's Eye). No job was moved to `"generic":true`; the old presenters stay until a rendered A/B shows the generic one is not worse.

### Spell chain follow-up 2 (agent B, 2026-12-05): hit reaction, cause table, release takes, A/B

Rule for this stretch: another agent's Godot may run at the same time. That invalidates frame-time and latency numbers only. These runs are marked "overlapped: timings not judged" (`overlap.json`: `overlapped_timings_not_judged`); what is on screen is judged. `work/spell_chain/quiet_run.py` with `ALLOW_OVERLAP=1` does this. The check's entry wait is 90 s (was 20 s). The check also now sets every ability gate quest (`jobquest.<id>`) before entry: the authority now rejects a loadout whose ability needs a quest ("Illegal acquired ability"), which had made every entry fail with page "connect".

**Hit reaction, additive decode (still off).** Peak angle of `cbba_add_dmg_f` per bone against four references, max / median over bones (degrees; the angle is the same for both composition orders `ref^-1*q` and `q*ref^-1`, so the order cannot change it). `work/spell_chain/AdditiveProbe4.gd`, output `work/spell_chain/additive-probe4.txt` (all 16 monsters):

| monster | skeleton rest | clip first frame | clip last frame | idle first frame |
|---|---|---|---|---|
| m0007 | 120.7 / 38.7 | 150.0 / 39.3 | 120.7 / 38.7 | 125.3 / 59.1 |
| m0014 | 109.9 / 20.1 | 100.6 / 30.0 | 109.9 / 20.7 | 179.9 / 64.7 |
| m0019 | 84.4 / 40.8 | 91.4 / 39.3 | 84.4 / 40.8 | 113.0 / 71.5 |

No reasonable reference gives a small flinch: the median bone is 20 to 40 degrees from every reference and the widest bone 85 to 180. The clip's last frame equals the rest pose (0.0 degrees) so the reference is right at the end; the excursion in between is what is wrong. A single bone (m0007 `j_sebo_a`) goes 71, 26, 120, 63, 33, 17, 7 degrees over 0.4 s on one axis, which is not a flinch. Conclusion: the converter (XAT additive export) mis-decodes the additive tracks; it needs the Havok blend hint (reference pose and bone mask, not parsed). The reaction stays off (`HIT_REACTION_ENABLED = false`); no new contact sheet was produced because nothing was re-enabled.

**Cause table for "no release" actions** (headless checks, `evidence/client/spell-chain/k7-*`, `k8-*`, `k9-*`; overlapped):
- Released, number on time: Fire 152 shift, Thunder IV, High Thunder I and II, Despair, Fire IV, Transpose and Manafont and Amplifier (no target event, no number expected), Ley Lines 3573 (typed presenter), Paradox (k8-o).
- Paradox: server rejection `requires-paradox`. Prerequisite the check sets up: `~blm.fire_shift:152,~blm.manafont:158` (Manafont grants the marker); then it releases with the number 66 ms after release.
- Foul 7422: `insufficient-polyglot`. Prerequisite: `~blm.fire_shift:152,~blm.amplifier:25796`; then it releases through the typed polyglot presenter, number 38 ms after release (k9-r). The earlier "no number / HP did not wait" failures were the check expecting the shared chain's impact timing from a typed presenter; typed rows now only require the number.
- Xenoglossy 16507: same prerequisite as Foul (Polyglot). Two headless runs timed out (300 and 500 s) before the typed-row fix; not rerun after it. Unverified.
- Umbral Soul: server rejection `requires-out-of-combat` (a living enemy exists in the fixture). The check cannot set this up while the target lives. Not released.
- Flare Star: `insufficient-astral-soul` (needs 6; Fire shift gives 3, each Fire IV 1). With three Fire IV as prerequisite the target (1800 HP) dies before the cast ("target is gone"); a higher-HP target (`quarry-ridgeback`) is not present at entry. Not released.
- Meteor 205: a limit break (`category` limit, `partyLimitLevel` 3). It is excluded from the hotbar and the loadout (JobData.cs, "party limit-break system"), so there is no hotbar button; the check's "hotbar button unavailable" is the correct result. Prerequisite: a limit-break command in the authority (built 2026-12-05: `limit-break`, see server-v31.md "Limit break"; the client button and gauge HUD are not built).
The check's earlier hang on rows with an archer arrow (Bloodletter 110, and probably Xenoglossy) was a check bug: a typed-presenter node without `layers` raised a script error in the sampling loop and the coroutine never resumed. Fixed.

**Release takes.** 64 Action rows (ARC, BRD, MRD, WAR, CNJ, WHM, GLA, PLD) resolved from Action -> AnimationEnd ActionTimeline -> PAP -> take, 0 gaps, index `state/conversion-cache/vfx/release-motions/index.json`. GLA/PLD rows: 9 ws/bt_swd_sld/wsh001, 15 ws_s07, 16 ws_s05, 17 abl004 (cbbm_abl_senti), 20 abl008, 21 ws_s02, 23 ws_s03, 24 ws_s06, 28 magic/swd_knight/auraofcourage (cbbm_mgc_pld_3), 29 ws_s04, 30 abl010, 3542 abl017, 7381 ws_s11 (cbbm_ws_s15), 16457 ws_s12 (cbbm_ws_s16). The action library was rebuilt to include them (113 -> 127 rows; the 113 earlier rows are byte-identical; the previous file is kept as `vfx/actions-presentation.113.bak.json`). Headless `ReleaseMotionCheck`: 64 rows, 0 failures. Rendered: the release library clip plays in the client for CNJ Stone 119 and Cure 120 (`releaseTakes` in `ab-cnj-A`), WHM Cure II 135 and Holy 139, ARC Bloodletter 110 (`ab-arc-A/B`). Whether the motion fits the action cannot be judged from these sheets: the caster is a few pixels tall in the default camera. Not judged.
GLA/PLD in the client: `Main.gd` `job_scenes` has no GLA/PLD starter scene (needs `player-gladiator.scn` for the sword and shield weapon, owned by the client agent); the GLA run (`ab-gla-A`) failed because Fast Blade (melee) was `target-out-of-range-or-sight` and the check cannot move the caster into range. MRD melee rows (Heavy Swing 31, Maim 37) fail for the same reason, so they have no rendered A/B.

**Rendered A/B (visual judgement; overlapped).** `--generic-all` against the default.
- ARC Bloodletter 110: default shows a large red glow on the caster for about a second, then a flare at the target; generic shows a short cyan glow at the caster, an arrow-like streak flying to the target, a flash and sparks at the impact, then the same red marker. Both pass the check. Generic is not worse: moved to the shared chain (`generic_action()` exception for 110). Venomous Bite 100, Heavy Shot 97, Straight Shot 98 and Raging Strikes 101 were not compared and stay on the archer presenter.
- WHM/CNJ Cure II 135: default shows no cast effect during the cast and only a small ring at the heal; generic shows a charge glow, a blue light column and ring, the ground triangle. Generic is not worse: moved (`generic_action()` exception for 135). CNJ Stone 119, Cure 120, Aero 121 stay: the two paths fail different checks (typed: no cast effect, no projectile travel; generic: no target impact effect) and I did not settle which is better.
- BRD Mage's Ballad 114 (typed ballad presenter against generic): both frames are close; the generic one adds stray white ground glyphs late in the cast. Not moved.
- Ley Lines 3573 (`ab-ley-A/B`) and Foul 7422 (`ab-foul-A/B`): both check results recorded, but the persistent crest, Retrace and expiry were not compared in frames, and the Foul B run lost its hotbar button; not moved. Foul and Xenoglossy keep `"library":"polyglot"`.
- MRD, WAR (rows already generic), GLA: no valid A/B (melee range, see above).

**Orbit and decal re-check.** Blizzard III 154 (`r2-orbit-ice3`) and Thunder III 153 (`r2-orbit-thunder3`) pass from the orbit camera. Blizzard III: the sheet captures the charge (purple point at the caster) and only the first two frames after release. Thunder III: two purple orbs fly from the caster to the target, a pink burst rings the target for about a second, damage number on the impact frame. A large orange ground bar beside the target appears in every sheet; it is the encounter's own warning decal, not the spell. Fire II decal grid: `ShapeRenderCheck` row 147 (`evidence/client/spell-chain/shapes-standalone/a147-*.jpg`) shows a fire-textured dome and ground ring with no grid; the earlier grid was not reproduced. Core-perf (item 5) was not regenerated: another agent's Godot was running throughout.

## Spell chain follow-up 3

- Xenoglossy (16507) released headless with number 15 ms after release (evidence/client/spell-chain/k10-xg3, overlapped: timings not judged).
- Not completed: Flare Star, WAR/PLD melee rows, GLA 21/7381 target impact, zoomed A/B decisions (all rows stay on their current typed or generic path).

## Spell chain follow-up 4 (2026-12-05): remaining rows, motion fit, A/B

All runs overlapped with other agents' Godot (`ALLOW_OVERLAP=1`): timings not judged, functional results and frames judged. Headless unless marked rendered. None of this is human play. Evidence under `evidence/client/spell-chain/k11-*`; scratch scripts `work/spell_chain/t11.sh`, `ab5.sh`.

Updated cause table (supersedes the earlier lines for these rows):

| Row | Result | Cause / evidence |
|---|---|---|
| Flare Star 36989 | not released | `k11-fs`..`fs4`: the 6 Astral Soul prerequisite takes 4 casts (shift, 3 Fire IV); the AI companions (the fixture only zeroes their level and abilities, they still fight) kill every enemy present at entry first ("target is gone"). Highest-HP enemy at entry is `quarry-forewatch` (1800, boss); `quarry-ridgeback` (3920) is a later wave and absent at entry. Encounter HP is not in the saved career, so the fixture cannot raise it; needs a server or fixture option for frozen companions. |
| Umbral Soul 16506 | released (headless, `k11-us6`, exit 0) | Cause was the check, three bugs: (1) after the clear the `IntermissionPanel` sits over the hotbar button and takes the click, so no ability command left the client (client layout finding: hotbar and intermission panel overlap after a clear; check now lets clicks through and records `afterKill.intermissionPanelBlockedHotbar`); (2) `_enemy(target).health` on a target already removed from the list; (3) the ConjurerSpell typed node has no `held`/`lifetime`, the `alive` loop raised a script error and the coroutine returned `{}`. The server accepts the command out of combat (`accepted`). A run in parallel with another heavy run timed out on the 8 s command lane (`k11-us5`), so run it alone. |
| WAR 42 | released (`k11-war`) | Earlier out-of-range/downed result was the target: forewatch kills the caster. With `--target quarry-scrambler-east --approach 2.2` it releases, number 458 ms after release (expected 567; overlapped, not judged). |
| PLD 29 Spirits Within | released (`k11-pld`) | number 1209 ms after release (expected 1300; not judged). |
| PLD 3542 Sheltron | not released | `insufficient-oath` in `k11-pld`, `pld3`; oath (50 needed) fills 5 per 3 s only while an enemy holds enmity (Kit.cs `GenerateGauges`, curated pld.kit.json); the idle fixture never engages, and with an attack prelude the caster is downed (`k11-pld4`, `pld5`). New options `--pre-wait`, `--no-target-check` exist. PLD has no cast spell in the data (Spirits Within, Prominence, Sheltron, Hallowed Ground only); Aura of Courage 28 is a take without an ability. |
| GLA 21 | released, impact expectation was wrong | The row's hit timeline is `normal_hit` (visualCalls.hit empty); every effect sits in the release timeline `ws_s02.tmb` (`presentation.json`, row 21). The check now expects a target effect only when `visualCalls.hit` is non-empty (`targetEffectExpected`). Remaining failure is timing only: number 196 ms after release, expected 333 (not judged). |
| GLA 7381 | released (`k11-gla2`) | Hit timeline `ws_s11_hit.tmb` carries `wsw_ws_s11t0t.avfx`; it renders as stage `hit`, the check only looked at stage `impact`. Now accepts either. |

Motion fit (stand-alone rendered sheets, `release-shots/`, read by hand; sheets show the sword without the shield, a known gap):
- MRD 31: swing, yes; weapon stays in hand. MRD 37: yes, but the sheet is byte-identical to row 31 (md5), so either the takes ws_h02 and ws_h06 are the same motion or the packed clips alias; unverified.
- WAR 49: swing, yes, sweep and lunge. WAR 51: yes (overhead chop, low sweep); the axe is not visible in pose 4 (jump with arms up), possibly out of frame or detached; check.
- GLA 9, 15: swing, yes. GLA 21: yes, overhead strike into a crouch; the sword leaves the frame at the top in pose 3.
- PLD 3542 Sheltron: guard, partly: hunched brace with arms forward and a jump; no shield exists so no guard is visible. PLD 29: swing, yes, but in pose 2 the sword floats above the body away from the hand (detached look). PLD spell stand-in row 28 (Aura of Courage take, new sheet `row28-gladiator.sheet.jpg`): cast, yes, sword raised upright in front, lowered at the end.
- BRD song 3559: song, partly: bow held out with an arrow nocked and one arm raised, then the bow is stowed; reads as a bow flourish, nothing detached, no sliding seen.
No T-pose in any sheet.

A/B at zoom 0.5, rendered (`k11-foul-A2`/`B`, `k11-ley-A`/`B`):
- Foul 7422: default (polyglot presenter) shows a flying purple orb, a pink bubble at the target and a short red/white burst; generic shows a very large translucent pink/purple dome that covers much of the frame for about 2 s, a light column, and fails the check ("HP display did not wait for the impact"). Generic is worse; row stays on the polyglot presenter.
- Ley Lines 3573: default shows only a faint blue ring under the caster in the first 1.1 s; generic shows a charge glow, light columns and a persistent golden crest with glyphs that grows brighter through the 3.7 s window. Generic looks richer and passes, but persistence beyond 3.7 s, Retrace (Between Lines) and expiry were not captured, and the default path owns that crest logic; not moved. Next step: capture 30 s of the generic path with Between Lines before moving it.

### Hit reaction decode (2026-12-05, supersedes "why it is off" and the Follow-up 2 conclusion; reaction is ON)

Pack parser (copied read-only to `work/spell_chain/pack_copy/`, not referenced at runtime) applied to `cbba_add_dmg_f` of m0007, m0014, m0019. Scripts: `work/spell_chain/an1.py`, `an7.py`, `an6.py`, `glbq.py`, `AdditiveSeries.gd`.
- **Binding.** In each PAP only the `cbba_add_dmg_f` binding has `blendHint` 1; every other binding has none (NORMAL). transformTrackToBoneIndices is identity+1 for all bindings. Havok's own name for 1: the pack's `extras.additive` treats any non-zero hint as additive; physis' enum lists Normal=0, Additive=1 only; whether the 2012-era Havok called it ADDITIVE_DEPRECATED was not established locally (web search found no source). The check below does not depend on the name.
- **Raw tracks are deltas.** The pack GLB stores the raw spline-decoded tracks; the clip's last frame is the identity rotation on every bone (an absolute pose would end at the skeleton pose). Our exported clip stores rest*delta, so the client's `rest^-1*q` returns the raw delta exactly: per-frame angles of m0007 `j_sebo_a` are 71 77 27 99 121 92 64 ... 0 in BOTH the pack GLB and our converted scene (`AdditiveSeries.gd`). Two independent decoders agree, so the export did not mis-decode the values; the "ignores the blend hint" diagnosis is refuted for values.
- **Peak per-bone rotation (degrees, max / median over rotation tracks):**

| hypothesis | m0007 | m0014 | m0019 | verdict |
|---|---|---|---|---|
| (a) tracks are absolute local poses, shown against the idle first frame | 180 / 69 | 180 / 63 | 180 / 88 | wrong: clip ends at identity, not at any pose |
| (b) deltas composed on current pose (either order; same angle) | 120.7 / 32.9 | 109.9 / 20.1 | 84.4 / 39.7 | correct form; amplitude is the source's |
| (c) full pose converted to delta against skeleton reference pose | 180 / 75 (pack ref) | ref missing in pack GLB; project rest 109.9 / 20.1 | 180 / 76 (pack ref) | wrong: no frame equals the reference except via the delta form |
| (d1) against clip first frame | 150 / 38 | 100.6 / 30 | 91 / 39 | worse than (b) |
| (d2) against clip last frame | 120.7 / 32.9 | 109.9 / 20.6 | 84.4 / 39.7 | identical to (b) (last frame is identity) |

  Composition order or space (own/parent) cannot change the angle (`angle(r^-1 q) = angle(q r^-1)`). Translation tracks: m0014 extents 1.2 to 1.4 equal bone lengths (absolute, not deltas), m0007/m0019 0.05 to 0.4: not applied.
- **What is still true of the source.** The delta is large by itself (up to 85 to 121 degrees on a bone in the first 0.2 s, 30 to 67 degrees later), and its first 12 frames are a dense jitter (knots every 1 to 2 frames). The engine's blend weight for the layer is in no local file. WEIGHT 0.15, per-bone cap 12 degrees and chain cap 25 degrees in `MonsterHitReaction.gd` are project choices; timing and shape are the source's.
- **Change.** `MonsterHitReaction.gd`: delta applied at WEIGHT, per-bone cap, cumulative cap along each bone chain (so no limb swings beyond 25 degrees from where it was), translation tracks dropped, restart-with-blend (a new hit restarts the clip and blends from the offsets shown, one layer per skeleton, so rapid hits and several casters never sum). No re-export was needed (130 of 148 enemy scenes in `state/conversion-cache` carry the clip; 18 do not, listed in `report-v2.json` noClip, and get no reaction).
- **Measured** (`tests/client/MonsterHitReactionCheck.gd`, headless, virtual 30 Hz time, 130 scenes; `evidence/client/spell-chain/hit-reaction/report-v2.json`). Local = widest bone offset applied; global = widest posed rotation difference against an identical copy without the reaction (degrees, median / max over scenes):

| case | local | global |
|---|---|---|
| single hit over idle | 12 / 12 | 16.7 / 24.9 |
| 6 hits within 1 s | 12 / 12 | 16.8 / 24.9 |
| two casters alternating, 8 hits 0.1 s apart | 12 / 12 | 16.6 / 24.9 |
| single hit during move clip | 12 / 12 | 16.9 / 24.9 |
| 6 hits during move clip | 12 / 12 | 16.8 / 25.0 |

  Pose after the clip equals the unreacted pose (<= 0.08 degrees). Before this change (weight 1.0 with a 20 degree local cap only) the global maximum was 117 degrees.
- **Rendered.** `contact-sheet-v2.jpg` (+ `.json`): one hit on m0007 and m0019, 8 frames each (0 to 1.2 s), side view, idle frozen so only the reaction moves. It reads as a brief small flinch (head and wing lift, lean, back to the first-frame pose by the last frame); it is subtle and the monster sits off-centre in the cell. Not human play, not compared with game footage; the amplitude is unverified against the original.
