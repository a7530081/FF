# Territory pipeline

`build_territory` turns one bg scene into data for the full-size playable map. Each agent owns and appends its own section of this file.

## Scene build

2026-12-04. These are engineering checks run on Ul'dah (TerritoryType 130, `bg/ffxiv/wil_w1/twn/w1t1`) and the Steps of Thal (131, `w1t2`). No visual acceptance has been done, and the town is not complete.

### Commands

```powershell
$py = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
& $py tools/territory/build_scene.py 130          # or a bg path; --cell-size 64|128, --workers 8, --force-layers, --retry-failed, --skip-convert
& $py tools/territory/check_scene.py 130          # writes evidence/territories/<bg-name>/scene.json
```

SceneBridge (`tools/scene_bridge`) targets .NET 10. Build it with `work/engine_route/dotnet10/dotnet.exe build tools/scene_bridge/SceneBridge.csproj -c Release -p:LuminaProject=<abs>/work/engine_route/Lumina-master/src/Lumina/Lumina.csproj`. The csproj default Lumina path is stale since the repository moved. Native files are fetched one at a time through SceneBridge and AssetBridge. There are no archive scans, and the TC installation stays read-only.

### What `build_scene.py` does

1. **Layers.** Runs SceneBridge `--full-markers` on `bg`, `planevent`, `planmap` and `planlive` and writes `scene/layers/<layer>.json`. Results are cached by the SceneBridge tool version. The pipeline accepts exit code 3, which means festival shared groups (chi/kor) are missing from the TC client: 490 for w1t1 and 370 for w1t2. Exit 4 means the parser rejected the file. Tiny `planner.lgb` files throw an out-of-memory error in Lumina and now exit 4 instead of crashing. `planner.lgb` is not part of the four layers processed here.
2. **Terrain.** Fetches the TERA file with `AssetBridge --raw` and parses it with `tools/asset_formats/terrain_manifest.py`. All plates are included: 27 for w1t1 and 34 for w1t2.
3. **Instance manifest** (`scene/instances.json`). Lists every base instance with its full native matrix, model path, layer and root layer. It also carries the condition index (root layer, layer-set reference type, set ids, versionMask), historical and effective festival/temporary flags, the shared-group chain with initial door, rotation and colour states, the collision path and type, and the shadow flag.
4. **Markers** (`scene/markers.json`). Entries are grouped by category, each with its full matrix, local transform and trigger shape:
   - exits, with the destination TerritoryType and the paired destination PopRange
   - popRanges
   - musicRanges, emitted always, with their BGM situation id
   - mapRanges, with map, place name and weather
   - collisionBoxes
   - eventNpcs, eventObjects, eventRanges, aetherytes, chairMarkers, prefetch ranges, VFX and sound placements

   Trigger volumes (ExitRange, CollisionBox, MapRange, EventRange) are the [-1,1]³ unit shape times the marker `matrix`, the convention the collision section uses. The `trigger.shape` field gives box or cylinder.

   Exit pairing loads the destination territory's plan layers. These come from its own scene folder when that has been built, or from `scene/destinations/` otherwise. The pairing matches `DestInstanceId` to the PopRange `InstanceId`.
5. **Conversion** (`tools/territory/_scene_convert.py`). Runs the existing AssetBridge unchanged with `--bg-layer-inputs`. This is the input `NativeBgMaterial.gd` needs. Models are converted in parallel (thread pool of `dotnet` processes) and the step is resumable: a model is skipped when its `conversion.json` says converted. Each model gets a record in `conversion.json` and in `shared/models/bg-layer-inputs/conversion-log.jsonl`. The record holds the native path, source MDL sha256, output sha256 (gltf+bin), bridge sha256, seconds, triangles, textures and a failure reason on failure.
6. **Cell packs** (`scene/cells/*.json` + `.bin`). The world is divided into square cells, 64 m for towns and 128 m for fields (`--cell-size`). An instance goes to the cell of its world AABB centre. Instances are grouped by model and condition so one MultiMesh is built per group. Each group records its world AABB, a suggested `visibilityEnd` and its instance ids. Bins hold float32 Godot MultiMesh `TRANSFORM_3D` rows, using the same native-row to basis-column mapping as `NativeScene.gd`. The `base` pack is always loaded and holds all terrain plates plus every instance whose bounding radius exceeds one cell, such as skyline and enkei models. It has no visibility range.
7. **Manifest** (`scene/manifest.json`). Records the tool versions and SceneBridge/AssetBridge hashes, source LGB/SGB/TERA hashes, the TerritoryType rows sharing this bg, source counts, the condition table, the model table (AABB, triangles, surfaces with their material path, textures, hashes), cell index and limitations.

### Shared store decision

- **Textures.** Stored once per native texture path at `state/conversion-cache/shared/textures/<native .tex path>.png`. If the same path ever decodes to different bytes, the second copy is kept as `<name>.<sha12>.png` and recorded. Nothing is overwritten.
- **Models.** Stored at `state/conversion-cache/shared/models/bg-layer-inputs/<native .mdl path without extension>/`. Sharing is safe because the output depends only on the native path and the AssetBridge flags, and the flag profile is part of the key. Each `model.gltf` image URI and `bg-materials.json` texture file is rewritten as a relative path into the texture store, and duplicate images within a model are merged. The raw MDL copy and `skin-data.json` (unused for static BG) are deleted after hashing.
- **Godot texture cache.** `shared/textures-godot/` holds S3TC/RGTC-compressed, mipmapped Image resources made by the loader bake (see below). It is derived and can be regenerated.
- Existing per-scene caches such as `state/conversion-cache/towns/uldah` are untouched.

### Results (observed 2026-12-04)

| | w1t1 (130) | w1t2 (131) |
|---|---|---|
| bg.lgb BG instances, all layers | 55,497 | 46,012 |
| base instances (bg + plan layers) | 4,934 | 5,953 |
| unique base models | 537 | 594 |
| terrain plates | 27 | 34 |
| models converted / total | 564 / 564 | 628 / 628 |
| cells (64 m) + base pack | 42 + 1 | 39 + 1 |
| exits paired | 7 / 7 (5 → 131, 1 → 140, 1 → 141) | 6 / 6 (5 → 130, 1 → 141) |
| music ranges / situations | 166 / 15 | 129 |
| EventNPC placements | 1,202 | 653 |
| CollisionBox | 107 | 20 |
| texture memory, all referenced (RGBA8+mips / BC estimate) | 602 MB / 151 MB | 567 MB / 142 MB |

- **Base instance count.** The earlier probe figure of 23,112 "non-festival" instances is wrong. It used the nearest layer's flag, so shared-group contents placed by festival root layers counted as base. For example, `bg_christmas20xx_00` places about 870 each. A base instance here has no festival id and no temporary flag on either its own layer or its root layer. The check recomputes the split from the raw layers, and 18,197 instances are festival only through their root layer.
- **Conversion time.** 881 unique models for both scenes converted with no failures in 454 s using 8 workers, an average of 4.1 s per model.
- **Disk use.** The shared store totals 94 MB of models and 198 MB of textures (309 unique), plus 74 MB of compressed Godot textures. The old 39-model Ul'dah crop cache measures 2,781 MB. The scene folders are 90 MB (w1t1) and 71 MB (w1t2).
- **Material path per instance surface.** Before (2026-12-04 first build) and after the bgcommon fix below. Counts are instance-surfaces over base instances and terrain plates.

| path | w1t1 before | w1t1 after | w1t2 before | w1t2 after |
|---|---|---|---|---|
| bg.shpk adapter | 9,060 | 10,567 | 10,933 | 11,447 |
| bg.shpk variant fallback (vertex-paint `4f4f0636` or opacity `a9a3ee25` keys NativeBgMaterial rejects) | 5,110 | 5,304 | 5,417 | 5,713 |
| no BG sidecar | 1,726 | 0 | 824 | 0 |
| crystal.shpk (diffuse fallback) | 0 | 24 | 0 | 14 |
| bgprop.shpk | 146 | 146 | 107 | 107 |
| water.shpk | 6 | 7 | 7 | 7 |
| river.shpk | 6 | 6 | 4 | 4 |

### bgcommon sidecar fix (2026-12-04)

- **What the checks gated.** `AssetBridge/Program.cs` line 134 gated `NativeBgMaterial.Export` (the `bg-materials.json` sidecar with shader name, keys, constants and every `g_Sampler*` texture). Line 305 gated the `COLOR_0` vertex-colour attribute. Both required `--bg-layer-inputs` and a `bg/` native path, so `bgcommon/` models got neither.
- **Change.** Both tests now call `BgModelPaths.IsBg(nativePath)` (class at the end of `Program.cs`), which accepts `bg/` and `bgcommon/`. `AssetBridge.csproj` also had a stale `../../../../../work/...` default for both project references; they now resolve from `$(MSBuildThisFileDirectory)../../../work/engine_route/...`, with `LuminaProject` and the new `XivModdingFrameworkProject` still overridable. Build: `DOTNET_CLI_HOME=work/engine_route/dotnet10-home work/engine_route/dotnet10/dotnet.exe build tools/engine_route/AssetBridge/AssetBridge.csproj -c Release` (net10.0, 0 errors).
- **Why it is valid for bgcommon.** MDL parsing goes through the same xivModdingFramework path, so the `VertexColor` layout is the same. The 69 affected models (55 w1t1, 33 w1t2, 19 shared) all converted with a sidecar and `COLOR_0`. Their materials: 113 bg.shpk surfaces that pass NativeBgMaterial's acceptance test, 15 bg.shpk variants (8 with key `4f4f0636=bd94649a`, 7 with `a9a3ee25`), 9 crystal.shpk (aetheryte crystal `w_aet_001_01a-g`, `04a/b`: mixed with a bg.shpk surface) and 1 water.shpk (`w_itm_011_01a`). Vertex colour is white (255) in 61 of 69 models. The other 8 carry non-white colour (checked on `w_itm_012_15a`: mostly 127 grey, from a `4f4f0636` variant material; the per-model cause was not examined for the rest). Such variant surfaces fall back anyway, where vertex colour is disabled.
- **Reconversion.** `build_scene.py <id> --reconvert-prefix bgcommon/` (repeatable; implemented through `convert_all(reconvert_prefixes=...)` and `convert_one(force=...)` in `_scene_convert.py`) re-runs AssetBridge for models under the prefix and keeps all others cached. Run for 130 and 131, then `check_scene.py` for both (ok, no problems), then the headless `--bake` (no new textures: 309 in the store before and after, 0 compressed on load).
- **Result.** w1t1: 55 models / 744 instances (1,726 instance-surfaces) now have sidecars; 1,507 go to the bg.shpk adapter, 194 are bg.shpk variants, 24 crystal.shpk and 1 water.shpk fall back. w1t2: 33 models / 718 instances (824 surfaces): 514 adapter, 296 variant, 14 crystal.shpk. The still-falling-back surfaces are shader-family or key rejections that also occur on `bg/` models, not a missing sidecar. `w_itm_012_15a` alone is 136 (w1t1) and 222 (w1t2) instances of variant fallback.
- **Regression check.** SHA-256 of `model.gltf`, `model.bin`, `bg-materials.json` and `evidence.json` for all 881 models in the shared store were recorded before the rebuild. After it, all 812 `bg/` models are identical and all 69 bgcommon models changed (new `COLOR_0` and sidecar). The earlier per-model `conversion.json` of cached `bg/` models still lists the older `bridgeSha256`; their output is unaffected because the `bg/` code path did not change.
- **Visible change.** The aetheryte crystal and aethernet shard models gain a bg.shpk adapter surface next to the crystal.shpk surface (still diffuse). Not checked in a rendered run.

### Known gaps

- **bgcommon models get no BG adapter.** Fixed 2026-12-04, see "bgcommon sidecar fix" above. 
- **Visibility conditions are not evaluated.** Layer-set conditions are preserved but not evaluated. The loader's default (`visibleByDefault` and `defaultReason` in the condition table) is inferred, not verified against the LVB or TerritoryType layer sets:
  - `All` and `Exclude` layers are shown.
  - bg `Include` layers are hidden. In w1t1 these are `bg_anniversary_Ncut` (273 instances), `event_2.3_xxx` (85) and `bg_layerset_w1to` (8).
  - Plan-layer `Include` layers are shown, because they hold the fixtures: `LVD_aetheryte_01` is the plaza aetheryte crystal `w_aet_001_01a-g`, `LVD_townportal_01` the aethernet shards and `LVD_fcchest_01` the company chest. In w1t2 `CRF_market_01` is also shown.
  - When two conditions place identical instances, only the one with the lowest layer-set id is shown. `LVD_5th_etc` (set 24) duplicates `LVD_aetheryte_01` (set 6) and is hidden. Root layers whose names end in `_` (`pa_a0_`, `pa_w0_`, lamp shared groups; 891 instances) are not duplicates of the unsuffixed layers. `prepare_town_district.py` dropped them without a documented reason. They are shown and flagged with `underscoreSuffix`.
- **Unresolved shared groups.** Every unresolved shared group belongs to a festival layer, so no base instance is lost. In w1t1 there are 490 references to 7 SGBs: `bgcommon/world/chi/shared/for_bg/sgbg_w_chi_003_01a`, `_003_01b`, `_006_01a`, `_006_02a` and `_006_03a`, plus `bgcommon/world/kor/shared/for_bg/sgbg_w_kor_004_01a` and `_004_01b` (all `.sgb`). In w1t2 there are 370 references to 5: chi `003_01a`, `003_01b`, `006_01a` and kor `004_01a`, `004_01b`. Together that is 12, which matches the collision section's `bridgeMissing` count.
- **Unreliable visibility flag.** The `visible` field reads 0 for every BG instance, so it is ignored. The collision section below shows why: Lumina reads offsets 0x44/0x48 as `CollisionConfig`/`IsVisible`, but per FFXIVClientStructs that field is MaterialIdHigh. SceneBridge keeps the field only for compatibility (`nativeVisibleFlag` in `instances.json`).
- **Not rendered by the cell packs:**
  - door, rotation and colour states, and shared-group overrides
  - festival layers
  - EObj and ENpc models (placements only)
  - lights, VFX, sound and EnvSet records (kept in the layer files)
  - water, river and crystal shaders (diffuse fallback; the aetheryte crystal has no emissive). Since 2026-12-05 NativeBgMaterial gives water/river a labelled neutral tone and hides verticalfog/lightshaft, and TerritoryStream uses it (see "BG material variants")
  - native lighting and weather
- **Probable white polygons.** Data check (not a rendered run, 2026-12-04): `bg/ffxiv/wil_w1/twn/common/material/lod_dummy1a.mtrl` is a `bg.shpk` material with no shader keys and white tint constants, whose ColorMap0/NormalMap0/SpecularMap0 are `bgcommon/texture/dummy_d/_n/_s.tex`. Each is a 4x4 single-colour texture: `dummy_d` is pure white (255,255,255,255), `_n` (132,130,132), `_s` (0,69,0). The adapter therefore outputs flat white-ish surfaces, and they pass the acceptance test (`bg.shpk-adapter`).
  - Surfaces that use it, per plate (triangle counts): w1t1 plates 0000 (52, the whole plate), 0001 (565), 0002 (193), 0007 (6), 0008 (6), 0009 (202), 0012 (6), 0013 (13), 0014 (13), 0018 (7), 0019 (7) = 1,070 triangles on 11 of 27 plates. w1t2 plates 0014 (5), 0015 (1), 0018 (25), 0023 (8), 0024 (44), 0029 (10), 0030 (11) = 104 triangles on 7 of 34 plates. Plates 0000, 0023, 0029 and 0030 consist only of this material. The earlier note's "14 instance-surfaces, plates 0000–0009" was an undercount.
  - It is also one surface of the base-instance model `bg/ffxiv/wil_w1/twn/common/bgparts/w1t0_f0_awy2a.mdl` (58 of 396 triangles, 3 instances in each scene).
  - These are the only `lod_dummy*` materials in either scene's model table. The material name and the dummy textures indicate a stand-in, but the native meaning (distant-only, hidden behind other geometry, or visible) is unverified. Rendering was not changed. Whether they are the white polygons seen in views is still not confirmed by hiding them.
- **Visibility ranges are not native LOD.** `visibilityEnd` is clamp(30 × radius, 80, 1200) m, an engineering value.

### Repeating for another territory

`build_scene.py <id>` resolves the bg path from `work/map_inventory/territories.csv`, so the inventory must include the row. Everything after that is automatic: layers, TERA, conversion of any models not yet in the shared store, exit pairing against destination plan layers, and packs. Then:

1. Run `check_scene.py <id>`.
2. Run the loader bake: `Godot --headless --path src/Reimagined.Client --script <abs>/tests/client/TerritoryStreamCheck.gd -- <bg-name> --bake`.
3. Run the rendered check without `--headless`.

Fields should use `--cell-size 128`, which is the default for non-town categories. The rendered check's route needs an Aetheryte marker and ExitRanges. Without an aetheryte it starts at the origin.

## Streaming loader

The loader is `src/Reimagined.Client/TerritoryStream.gd`, and its standalone check is `tests/client/TerritoryStreamCheck.gd`. The game uses it for the Ul'dah town and Toto-Rak (see "Client integration" below).

### Design

- **Opening.** `open(manifest_path, origin)` reads the manifest. The node is placed at `-origin`, so its children stay in native coordinates. `set_focus(native_position)` drives streaming.
- **Cell selection.** Cells whose XZ AABB lies within `load_radius` of the focus are requested nearest first. The default radius is 4 cells, which is 256 m for towns. At most `max_tasks` (3) WorkerThreadPool tasks run at once. A cell unloads beyond `load_radius + cell`.
- **Worker tasks.** A worker reads the cell JSON and bin, imports each model it needs, binds materials and textures, and builds each MultiMesh, including its buffer and custom AABB. The main thread only adds MultiMeshInstance3D nodes, within a 2 ms per-frame budget. Each group sets `visibility_range_end` and a 10 % margin, and stores its condition in metadata for `set_condition_visible()`. A model's mesh is evicted when no loaded cell uses it.
- **Model builds are serialised.** With concurrent model builds, Godot 4.7.2 (compatibility renderer) crashed with signal 11 in 3 of 3 runs. Locking only the `GLTFDocument` import still crashed. Locking the whole model build (glTF import, material creation and texture binding/decoding) ran clean in every later run, 8 of 8. The exact cause is not isolated. Cell JSON/bin reads and MultiMesh buffer setup stay parallel. Texture decode is effectively serial, but it reads the pre-baked compressed cache in about 1 ms per texture.
- **Materials follow the NativeScene + NativeBgMaterial path.** Supported `bg.shpk` materials use `NativeBgMaterial.gd`'s own `CODE` through one shared Shader, with the same acceptance test and the same constant and sampler mapping. Everything else gets the glTF StandardMaterial3D with vertex colour disabled, exactly what `NativeBgMaterial.apply()` leaves, plus anisotropic mipmapped filtering as in `NativeScene` and `SafeTown`. (2026-12-05: NativeBgMaterial now also has `classify/build/fallback` for the bg/bgprop variants; TerritoryStream still runs the old acceptance test until the client agent applies the change in "BG material variants".)
- **Parity with the current Ul'dah town is partial.** Today's town (`SafeTown` with `district.gltf` from `prepare_town_district.pack_models`) does not use NativeBgMaterial. It forces OPAQUE on `bg.shpk` materials without the opacity key `a9a3ee25` (the native default ignores diffuse alpha) and applies the common × colour UV scale.
  - The loader applies the same OPAQUE rule to its fallback surfaces by default (`bg_fallback_opaque`). That covers 4,693 of 6,994 fallback instance-surfaces in w1t1. `--mask-fallback` restores the plain NativeScene MASK 0.2.
  - No fallback surface in w1t1 has a UV scale other than 1, so the UV-scale difference affects nothing here.
  - Water uses `TownWater.gdshader` in the town but the diffuse fallback here. Lighting is the town set-up re-created in the check.
  - Pixel parity against the current town was not measured.
- **Differences from today's material path:**
  - Image references are stripped before `GLTFDocument` import, so each model no longer decodes private texture copies.
  - Textures are cached by shared-store path, giving one GPU texture per native texture.
  - Textures are VRAM-compressed: S3TC, and RGTC for `_n` maps. The bake stores them in `shared/textures-godot`. The source textures are BC-compressed natively. The re-encoding is lossy and has not yet been compared pixel by pixel against the uncompressed path.
  - The check can disable compression with `--no-compress`.

### Measured (observed 2026-12-04)

Hardware and settings: RTX 4090 (driver GL 3.3.0 NVIDIA 621.01, `gl_compatibility` renderer) and i9-13900K (32 threads). The rendered image was 1440×900 (the project window size; `--resolution` had no effect), with vsync off, shadows on and the town sky/fog/sun set-up from `Main.gd`. The camera flew at 10 m/s from the aetheryte plaza to every exit in nearest-neighbour order. No other Godot process was running before each run; the game-measurement agent's processes could not be seen during runs.

| run (code state) | route frames | avg | P95 | P99 | max | >16.7 ms | draw calls avg / max | video mem | attaches / unloads | initial load |
|---|---|---|---|---|---|---|---|---|---|---|
| w1t1 r256, final code 22:10 | 8,546 | 6.74 ms | 8.32 | 9.03 | 15.9 | 0 | 6,878 / 9,569 | 110 MB | 43 / 1 | 31 cells, 5.20 s |
| w1t1 r256, final code 21:55 ("slowrun") | 7,965 | 7.25 ms | 12.22 | 17.75 | 58.4 | 90 | 6,016 / 9,555 | 110 MB | 43 / 1 | 31 cells, 1.32 s |
| w1t1 r256, before opaque/plan-layer change 21:3x | 9,741 | 5.91 ms | 8.40 | 9.17 | 13.6 | 0 | 6,196 / 9,552 | 110 MB | 43 / 1 | 31 cells, 1.20 s |
| w1t1 r96 stress, before change | 11,815 | 4.87 ms | 7.15 | 8.03 | 14.1 | 0 | 5,219 / 9,442 | 110 MB | 37 / 18 | 9 cells, 0.63 s |
| w1t2 r256, before change | 9,776 | 5.03 ms | 8.92 | 9.94 | 14.8 | 0 | 4,989 / 9,926 | 108 MB | 40 / 3 | 39 cells, 1.29 s |

- **Final-code runs.** The two final-code runs disagree:
  - The 21:55 run had 27 route hitches up to 58 ms.
  - The 22:10 run had none.
  - Both final-code runs took about 8 minutes of wall time, against about 2 minutes for identical earlier routes. The 22:10 initial load took 5.2 s and 15.6 s of summed task time, against 3.5–3.9 s in the other runs.
  - System CPU was about 7 % during the slow period. Throttling outside the process (window occlusion, display state or disk contention) is suspected but not identified.
  - The r96 and w1t2 runs were not repeated with the final code. That code adds 15 aetheryte/shard instances and 16 opaque fallback materials.
- **Phases outside the route.**
  - In the 22:10 run, initial-phase frames (cells attaching while the camera is still) peaked at 26.0 ms, hold frames at 9.9 ms, and route frames with a cell attach at 9.5 ms.
  - The stress run's attach frames peaked at 13.0 ms.
- **Hitches.** The hitch threshold is max(33.3, 2 × median of route frames without an attach). These figures apply only to the standalone window with no characters, UI or server. They do not predict game-client frame times.
- **Output files.**
  - w1t1: `evidence/territories/w1t1/stream-perf.json` (22:10), `stream-perf-slowrun.json` (21:55) and `stream-perf-r96.json`.
  - w1t2: `evidence/territories/w1t2/stream-perf.json`.
  - Each holds per-frame route samples (ms, draw calls, objects, video memory, loaded cells, attaches) and per-phase summaries (22:10 file only).
- **Screenshots.** `stream-perf-spawn.png` and `stream-perf-exit-<n>-{a,b,top}.png` are saved in each folder.
  - The a/b shots are at eye level at the ExitRange centre, along its local ±Z axis. Some face corridor walls, for example exits 2 and 3 of w1t1. The top shot is 40 m up.
  - The w1t1 set is from the final code. It shows streets, gates and native textures, and the aetheryte crystal (diffuse fallback, no emissive).
  - The w1t2 set predates the plan-layer change, so its shards are hidden.
  - NPCs, doors, lighting parity and the white LOD-dummy polygons remain open.
- **Draw calls (inferred).** About 1,775 MultiMesh groups and 7,800 surfaces are loaded in w1t1. I infer that the directional shadow passes multiply the draw count, but no run with shadows off was made. Possible reductions are merging small repeated props across cells and limiting shadow casting by size.
## Client integration (2026-12-04)

The original Ul'dah territories are the played town for Ul'dah-born characters. `src/Reimagined.Client/TerritoryTown.gd` replaces `SafeTown` for the `uldah` origin when both scene packs and both collision packs exist (`TerritoryTown.available`). Limsa Lominsa and Gridania keep `SafeTown`. This section replaces the former "Integration plan into the town scene (not done)".

### Pieces

- **Scene.** One `TerritoryStream` per territory (w1t1 = 130, w1t2 = 131), opened with the district origin (-47, 4, -141) so Main's town-local coordinates stay valid. `hide_lod_dummy` is on. Only the current territory is visible; a visited territory stays loaded.
- **Collision.** `src/Reimagined.Client/TerritoryCollision.gd` is a GDScript port of `Reimagined.Geometry` (RCOL v1 reader, 2 m CSR grid, material policy, `CollisionWorld.TryGround`/raycast/line of sight, `CharacterMover` with depenetration, step-up, slab clipping, ledge drop and float32 substep count). The pack loads and indexes on a WorkerThreadPool task (195 ms w1t1, 279 ms w1t2) and the town waits for it.
- **Loading screen.** A full-screen overlay ("<territory> 載入中⋯⋯") stays up until the collision is ready and every cell within 96 m of the arrival is attached. Cells attach under the stream's 2 ms per-frame budget; nothing blocks a frame for a whole cell (rendered: every hitch frame that also attached a cell spent under 1 ms attaching). Toto-Rak on f1r1 has no such cover yet: its base pack with the terrain plates attached 8.6 s after `enter` in the rendered check.
- **Position source.** With the authority's `state.territory` (docs/server-v31.md, "Territory location and original collision") Main sends `town-move` and predicts the own character with `LocalPredictor`, whose new optional `mover` hook is `TerritoryTown.predict_move` (this collision), reconciled to `territory.self`. Exits, 130 <-> 131 transfers and field entry are the authority's; the client switches the scene when `territoryId` changes and has no second exit trigger. Other characters come from `territory.people` through `SnapshotBuffer`. Without `state.territory` the town falls back to local walking on the same collision with a client-side ExitRange trigger (same [-1,1]^3 x matrix test, feet or feet + 0.9 m, re-arm after leaving).
- **Camera.** The orbit camera's occlusion hook raycasts the pack from the look point to the eye and pulls the eye 0.3 m in front of the first face (minimum 0.35 m). The camera-ground clamp uses the floor at or below the camera. The conversation close-up uses the same occlusion.
- **Toto-Rak.** When `/api/adventure` gives a route `collision: {bgName: "f1r1", origin}`, Main streams `territories/f1r1/scene` at `native - origin` instead of the older `conversion-cache/totorak` NativeScene, loads the f1r1 collision, draws remote actors and enemies at the snapshot `y`, and stands the own predicted character on the floor near its authoritative `y`.

### Equivalence of the port (engineering)

`tests/client/TerritoryCollisionCheck.gd` compares the port with reference vectors exported from C# by `Reimagined.Geometry.Checks --export-vectors` (additive mode, `tests/Reimagined.Geometry.Checks/ClientVectorExport.cs`): 2,000 ground queries, 3,000 single moves (0.067-1.5 m), 24 chained walks of 240 steps at 4 m/s / 60 Hz, 2,000 rays with line of sight, 1,000 stand/snap queries. Result on both packs: 0 mismatches of 15,760 comparisons (positions within 1 cm, identical blocked/dropped/substep/ground/hit/sight/stand flags). Largest walk error 0.74 mm (w1t1) and 0.21 mm (w1t2). The port follows the CharacterMover revision of 2026-12-04 23:36: support under the centre or an 8-point ring at 0.15 m, the 0.3 m lip below which rises skip the step-depth rule, swept step-up samples every 0.05 m (raised strips block unless they have step depth or are thinner than 0.025 m), and the down-step keep-level fallback, with the float32 substep and sample counts. The earlier port of the 21:39 mover was 267 / 250 mismatches against the new vectors until this was ported. Cost in Godot on this machine: 83 / 102 us per single move (worst 3.6 / 4.8 ms for a 1.5 m move), 58 / 59 us per 4 m/s 60 Hz frame step, 1.7 / 2.8 us per ground query, 86 / 112 us per ray (C#: 4.3 / 4.65 us per move). Load and index on a worker: 195 / 279 ms. Evidence: `evidence/territories/<bg>/collision-client-port.json`. Re-exported and rerun on 2026-12-05 for w1t1, w1t2 and w1f1: still 0 of 15,760 mismatches each, against CharacterMover.cs dated 23:36. Note that the vectors cover single moves of fixed lengths. The w1f1 dead stops in docs/client-v31.md show that the mover's result on some slopes depends on the step length (0.05 m passes where 0.075 m stops), so "equivalent" means equal per call, not step-length invariant. Any further CharacterMover change needs the vectors re-exported and this check rerun; the server Release build must be rebuilt at the same time or client prediction and authority disagree (see docs/client-v31.md).

### Loader notes for the field packs

- Terrain plates are ordinary groups (one model per plate `bgplate/NNNN.mdl`, `count` 1, transform in the bin, world `aabb`, `condition` -1, `visibilityEnd` 0). By default they sit in `base.json`.
- **Plates in cells (2026-12-05).** `build_scene.py <id> --plates-in-cells` is opt-in and off by default, so other territories are unchanged. It moves each plate into the streaming cell that contains its XZ centre, and the cell `aabb` grows to contain it. The manifest then has `terrainPlates: "cells"` plus `loadRadius`/`unloadRadius` in metres. These default to 2.5 x cellSize and +100 m, which is 320/420 m for 128 m field cells, and they replace the 4/5-cell defaults for every cell. `check_scene.py` checks plate placement against `terrainPlates`.
  - w1f1 (140) was rebuilt this way, without reconverting anything (`--skip-convert`, about 6 s):
    - base pack: 115 to 15 groups, 235k to 46k triangles, 94 to 66 textures (588 to 292 MB uncompressed)
    - cells: 88 to 108, one plate each; check ok
  - The flag is not sticky. A plain rebuild puts the plates back into base, so pass it again.
  - In the client, rendered run `evidence/territories/w1f1/field-client-t5`: the first arrival needed 27 attached cells before the cover dropped (base plus every cell within 96 m), 7.8 s after the hand-over. The largest single cell attach in any field frame was 0.39 ms. Texture memory was 532 MB in town, 1003 MB at the field arrival and 1092 MB after walking, and stayed 1082 MB back in town, because textures are not released. No cell unloaded in any run: the walks stayed inside the 420 m unload radius. Client details: docs/client-v31.md, "Seamless field 140".
  - Backup of the previous w1f1 pack: `work/territory-client/w1f1-scene-backup/`.
  - Invoke it with the TerritoryType id (`build_scene.py 140 ...`). Passing the bg name finds no territory and drops every plate.
- A cell's groups are generic: `{model, condition, offset, count, aabb, visibilityEnd}` rows in the cell JSON with the transforms in its bin. Terrain plates moved from `base` into cells without any loader change (above). Each plate group keeps its world AABB, the cell's `aabb` contains it (selection uses the cell AABB's XZ distance), and `visibilityEnd` is 0 (no range).
- The base pack never unloads. Other cells load within `loadRadius` and unload beyond `unloadRadius` of the focus (XZ distance to the cell AABB). Both default to 4 cells and 5 cells; the manifest may now set `loadRadius` and `unloadRadius` in metres (128 m field cells would otherwise load 512 m around the player).
- Meshes are freed when no attached cell uses them. Textures are not: they are decoded once per process into a shared cache and never released. With plates streamed per cell, texture memory still grows with everything visited; a reference-counted release is needed before fields can rely on streaming to bound memory.
- A stream that leaves the tree sets `retired`. Queued and running cell tasks then return before their next model build, so freeing a stream mid-load waits for at most one build. Before this, leaving the 140/141 fields right after the hand-over froze one frame for 4.5-9.0 s (town-client-r6); with it, the largest frame was 248-351 ms (r7).
- Model builds and texture decodes are serialised process-wide (static locks). A second stream instance crashed Godot 4.7.2 with signal 11 in every rendered run, traced to `ResourceLoader.load` of a compressed texture .res that the first instance had already loaded (worker thread). Making the build lock process-wide alone did not help (2 of 2 still crashed); the process-wide texture cache (each texture decoded once) did: the 130 -> 131 switch, w1t1+w1t1 and w1t1+w1t2 ran clean afterwards, and the rendered town check made 5 transfers per run without a crash.

## Collision

Owner of this section: the collision agent (tools/territory/*collision*, tools/territory/_pcb.py, src/Reimagined.Geometry, tests/Reimagined.Geometry.Checks). Status 2026-12-04: baked and checked for Ul'dah 130 (w1t1), Steps of Thal 131 (w1t2) and Toto-Rak 1039 (f1r1). The library is **not wired** into CombatWorld, FieldTravel or the client yet. All results below are engineering checks of baked data plus the C# mover. None of them is rendered-client or human-play evidence.

### Commands

```
python tools/territory/bake_collision.py 130 131 1039      # TerritoryType id or bg path
python tools/territory/check_collision.py 130 [--sweep]    # writes evidence/territories/<bg>/collision.json
work/engine_route/dotnet/dotnet.exe run --project tests/Reimagined.Geometry.Checks -c Release
```

- The bg path comes from the installed TerritoryType sheet, column 1 (`<bg>/level/<name>`). 131 resolves to `bg/ffxiv/wil_w1/twn/w1t2`. 1039 resolves to `bg/ffxiv/fst_f1/rad/f1r1`.
- `tools/territory/collision_bridge` (net10, Lumina WTFPL) reads single files through Lumina index lookups. It reads `collision/list.pcb`, the tiles that list names, `level/bg.lgb` (recursing into shared groups) and `level/planmap.lgb`/`planevent.lgb` markers.
- The bridge copies the raw PCB bytes to the scratch folder `work/fullmap_probe/raw`, and their SHA-256 is recorded. It performs no archive scans and never writes into the installation.

### Outputs (`state/conversion-cache/territories/<bg>/collision/`)

| File | Content |
|---|---|
| `collision.rcol` | Binary pack, RCOL v1, little-endian (see below) |
| `manifest.json` | Tool version, source paths with byte counts and SHA-256, counts by kind, bounds, validation, exclusions with ids, material analysis, unknown bits, ExitRange/PopRange/actor markers |
| `placements.json` | CollisionBridge output: instance matrices, raw record bytes, analytic shapes, CollisionBoxes, shared-group chain with door state |
| `gate-input.json`, `gate-report*.json` | Gate inputs and raw C# report |

Evidence files: `evidence/territories/<bg>/collision.json` (gate), `collision-sweep.json` (130 step/slope sweep), `collision-diagnose.json` (group-removal re-floods), `collision-checks.json` (checks project: synthetic and real-data cases, timings).

RCOL v1 layout:

| Offset | Content |
|---|---|
| 0 | `char[4] "RCOL"`, `u32 version=1`, `u32 triangleCount N`, `u32 sourceCount S` |
| 16 | `f32[3] boundsMin`, `f32[3] boundsMax`, `u32[2]` reserved |
| 48 | `N × 9 f32` world-space vertices (FFXIV world, Y up) |
| then | `N × u64` effective material |
| then | `N × u32` source index |
| then | `S ×` entries of (`u8 kind`, `u8 0`, `u16 byteLength`, UTF-8 label) |

- Source kinds: 0 tile, 1 mesh instance, 2 analytic BgPart, 3 CollisionBox shape, 4 CollisionBox mesh.
- Labels are the tile path or `<instance id path>|<pcb or model path>`.
- Readers: `_pcb.read_pack`, `Reimagined.Geometry.CollisionPack.Load`.

### Results (run 2026-12-04)

| Territory | Triangles (tile / mesh inst / analytic / CollisionBox) | PCB files decoded | Level gate (types 8, 9, 40) | Exits (from PopRanges) | Reachable area |
|---|---|---|---|---|---|
| 130 w1t1 | 117,790 (32,108 / 45,054 / 40,476 / 152) | 141/141 | 590/611 = **96.6 %** pass (ENpc only 555/576) | union **7/7**; per start **fail** (11 of 47 starts reach none) | 22,583 m² |
| 131 w1t2 | 168,372 (67,552 / 55,948 / 44,848 / 24) | 166/166 | 452/454 = **99.6 %** pass (ENpc only 432/434) | union **6/6**; per start **fail** (1 of 34 reaches none) | 25,505 m² |
| 1039 f1r1 | 341,023 (127,387 / 99,794 / 6,740 / 107,102) | 98/98 | **insufficient**: 1 Level row (a BNpc, no floor within 0.1 m) | no ExitRange in its LGB; all 11 PopRanges reach each other | 19,522 m² |

Notes on the results:

- **The per-start exit gate fails in both towns.** The cause is unverified.
  - 130 splits into three start groups. 36 starts share one 86,078-node area and reach all 7 exits. Two isolated groups sit at y ≈ 82–84: 7 starts in 2,601 nodes and 4 starts in 1,687 nodes. They do not reach each other.
  - In 131, one PopRange at (-43, 18, -28) is isolated (551 nodes).
  - Whether these areas are reached by NPC transport, a door event or a step the rule refuses has not been checked.
  - `evidence/.../collision.json` therefore carries `unionPass` (true) and `perStartPass` (false), plus the start groups.
- **Level-gate misses** (21 in 130, 2 in 131) are all ENpc rows with no collision surface at all within 0.1 m. They are not classified further.
- **Unreachable NPCs** (ENpc rows with a floor but not reached: 41 in 130, 57 in 131) are the main open invisible-wall signal.
  - Floors in 130: `w1t0_ia1_wal1` interiors 14, `tr1513` 5, `w1t0_f0_kadn1` planter tops 4 (closed by the 0.5 m step), `w0_stp1` 3.
  - Floors in 131: `tr1616` 10, `tr1815` 7, `f0_cls2` 7 (its faces carry 0x400), `if*_idr1` interiors 9.
  - Diagnostic re-floods (`--diagnose`, `collision-diagnose.json`) dropping one group each:
    - Closed-door shared groups: +0 reached NPCs.
    - Ignoring 0x400: +5 Level rows in 130, +0 in 131.
    - All analytic BgParts: +3 / +10 Level rows, +6 / +13 LGB ENpcs.
    - All CollisionBoxes: +0.
  - No single source group explains the unreachable NPCs. Raising the step to 0.55–0.7 adds only 2–4 in 130.
  - Unchecked hypotheses: NPCs behind counters, interiors entered by event, and the 0.4 m radius at narrow openings.
- **LGB actor markers**, reported for information:
  - 130: EventNPC 535/544 have a floor, 448 are reachable.
  - 131: 573/583 have a floor, 452 are reachable.
  - Toto-Rak: EventNPC 4/4 reachable; EventObject 11/19 have a floor, 13 are reachable. It has no LGB BattleNPC entries, so dungeon monster placements have to come from another source.
- **Scripted routes:** the checks project walks A* routes over the derived graph at 6 m/s / 30 Hz with the real mover. It reached all 7 exits in 130 and all 6 in 131, over 26–311 m each.
- **NPC standability:** 527/555 (130) and 395/432 (131) NPC floors pass `CanStandAt`. The rest penetrate a blocking face within the 0.4 m radius. The faces involved have not been classified by source kind.
- **Wall blocking:** 300/300 sampled tall faces, at least 1.5 m wide, block both walking and line of sight in each of the three packs.
- **Ledge policy:** blocking drops changes nothing in 130 and removes 154 m² in 131.

### Decoder (proven by checks on every decoded file)

- **Node layout.** It follows FFXIVClientStructs (MIT) `MeshPCB` FileHeader/FileNode, which agrees with `tools/asset_formats/inspect_native.py`:
  - A 16-byte header, then 0x30-byte nodes with child offsets and local bounds.
  - Float3 vertices first, then u16×3 vertices quantised over the node bounds, then 12-byte primitives.
- **Primitive layout.** Bytes 0–2 are indices, byte 3 is padding, and a u64 material sits at +4. Lumina's `Polygon.Unknown` u16 at +5 is a subset of that field.
- **Checks run on every file:**
  - The polygon count equals the header.
  - Indices are in range.
  - Float vertices lie inside the node bounds (0 outside).
  - Tile vertices lie inside their `list.pcb` bounds (0 outside).
  - All bytes are consumed except zero padding to a 16-byte boundary. That padding appeared on 110 of the 141 Ul'dah files and is accepted only when it is under 16 bytes, all zero and the file length is a multiple of 16.
- **Header node count.** Its third field is consistently one less than the node count (141/141 files). It is recorded, not enforced.
- **Versions.** All files are version 1.

### Instance placement and layouts

- **Matrices.** The same row-vector convention as SceneBridge (scale·Rx·Ry·Rz·translation, local·parent). The probe established that floors match the rendered terrain within 0.05 m. Mirrored matrices (negative determinant) get their winding flipped.
- **BgPart record layout: proven against data.** It follows FFXIVClientStructs `FileLayerGroupInstanceBgPart`:
  - Collider type at 0x38, then MaterialMaskLow 0x3C, MaterialIdLow 0x40, MaskHigh 0x44, IdHigh 0x48, and the analytic-collider offset at 0x4C.
  - Evidence: for Box-type instances the 0x4C offset is 0x5C, or a negative value that points to a shared block. The block's MaterialId equals the instance MaterialIdLow, its type is 1/3 (box/cylinder), and its bounds are finite.
  - Lumina's `BGInstanceObject` reads 0x44/0x48 as `CollisionConfig`/`IsVisible`. So SceneBridge's `visible` field is really MaterialIdHigh and reads false for normal parts. This affects the scene owner.
- **Analytic (Box-type) BgParts.** They are built as unit primitive · (half-extent of the LGB bounds, centre) · shape transform · instance matrix, with cylinder z = x.
  - The unit shapes are FFXIVClientStructs `Collider.cs`: "half-width is 1", and the cylinder has "half-height and radius are 1".
  - The bounds come from the LGB, not the MDL header.
  - The largest are Ul'dah towers and gates (up to 17.7 × 19.9 × 17.7 m at y = 60) and `w1t0_f0_apl1b` boxes of 10 × 30 × 13 m. These have **not** been compared against the rendered models.
- **LGB CollisionBox (0x39).** Read at the FFXIVClientStructs offsets (shape 0x30, active 0x36, material 0x3C–0x48, path 0x50) and applied to the [-1,1] unit shapes.
  - Excluded: inactive-by-default boxes, and boxes with `(materialId & 0x410) == 0x400`. That is vnavmesh's empirical "conditionally active" rule; vnavmesh has no licence, so it is used as a behavioural reference only.
  - Exclusions: 21 in 130, 13 in 131, 22 in 1039, with the ids in the manifest.
- **Festival and temporary layers** are excluded. 130 has 386 festival mesh instances and 9 festival CollisionBoxes.
- **Not evaluated:**
  - Conditional layer sets are included as baked.
  - Doors in shared groups are baked in their initial state. For example `sgbg_w1t0_a0_gmc1/gmc2` and `i0_door1` are `Closed`, which makes them solid.
  - Toto-Rak's 107,066 CollisionBox-mesh triangles (layer `f1r1_col`: rubble, walls, gates) are all active by default. Whether events remove them is unknown.
- **Shared groups not found by Lumina** are listed under `validation.bridgeMissing`: 7 in 130 and 5 in 131. In 130 they are `bgcommon/world/chi/...` paths. Whether the layers that reference them are festival layers has not been recorded.

### Material flags: proven vs assumed

- **Effective material, proven from source.** `(primitive & ~instanceMask) | (instanceId & instanceMask)` is quoted from FFXIVClientStructs `BGCollisionModule.cs`. Every Replace mesh instance in these three packs has mask 0, so primitives keep their own value. Analytic shapes use their own MaterialId.
- **0x7000 = 0x1000|0x2000|0x4000, proven from source.** It is the collider default on construction (FFXIVClientStructs).
- **0x4000 blocks raycasts and line of sight: source-backed.** The FFXIVClientStructs raycast and sweep helpers filter with mask = value = 0x4000, and BossMod (BSD-3) `Shadowcast.cs` tests the same bit. `MaterialPolicy.SightRequireAnyMask = 0x4000` follows this.
- **0x1000 and 0x2000: unknown, so treated as solid.**
  - In Ul'dah, every one of the 555 NPC floors within 0.1 m carries 0x2000.
  - 0x2000-without-0x1000 is mostly lamp, sign and fence analytic shapes. 0x1000-without-0x2000 is mostly interior pieces (`w1t0_iv0_flr2`, `ia1_wal1`, `ie2_idr1`).
  - This fits "0x2000 = character, 0x1000 = camera", but that is a hypothesis.
  - Running the gate with only 0x2000 geometry solid changes area by 9.5 m² in 130 and 12 m² in 131, with exits unchanged. The decision does not affect these gates.
- **Low nibble (0x1–0xF), assumed to be an enumerated surface type.** Values 0, 1, 2, 3, 4, 5, 6, 8, A, D, F occur on floors and walls alike. It is treated as solid with no meaning.
- **External empirical meanings** (vnavmesh comments, reference only):
  - 0x100000 fly-through wall, 0x200000 unlandable, 0x800000 dive roof, 0x1000000 dive surface, 0x8000 fishable.
  - 0x2000000 force-unwalkable, implemented as no-stand.
  - `(m & 0x1F) == 0x11` zone-boundary wall, implemented as no-stand.
  - None of these bits except 0x8000 (64 triangles of a Ul'dah fountain disc) and 0x400 (176 triangles) occurs in these packs.
- **Unknown bits treated as solid,** listed per manifest: 0x2, 0x4, 0x8, 0x800, 0x1000, 0x2000, 0x4000, 0x10000; and 0x20000 in Toto-Rak, mostly on floors.
- **Water** (`w1t0_w1_wat*`, 0x800/0x8000) is solid and standable, so the fountain surfaces in the towns are walkable at a 0.4 m step. FFXIV wading/swimming is not modelled.

### Movement rule (`Reimagined.Geometry`)

- **Character.** A vertical cylinder of radius 0.4 m and height 1.8 m, step height **0.5 m**, slope limit **50°**, snap-down 0.6 m, and ledges dropping up to 40 m (`LedgePolicy.Drop`; `Block` is available).
- **Substeps.** Each substep moves at most 0.2 m (≤ radius / 2).
- **Blocking.** Blockers are solid faces that are not standable, clipped to the body slab [feet + step + 0.01, feet + height]. Depenetration pushes towards the side of the previous position, so a zero-thickness wall cannot be crossed, and a pose that still penetrates is reverted.
- **Step-up.** It requires headroom at the new height and the higher surface to continue for 0.15 m along the move. Rails and wall tops are rejected.
- **Going down.** The character is pushed off a riser or cliff face by at most one radius.
- **Ground.** The highest standable face in [feet - snap, feet + step]. The multi-level ground query takes Y.
- **Line of sight.** A grid-DDA segment test against faces with 0x4000.
- **Derived walk graph.** `PcbDerivedWalkGraph` builds 0.5 m cells, one node per floor level, by flood fill using the mover itself. Edges are directed. It provides a standable-cell query and A*. It is labelled "derived from PCB" and is not an original navmesh.
- **Order dependence.** A node's floor height depends on the floor it is entered from, so changing the start order changed the reachable area by 20 m² (0.1 %). Results are deterministic for a given input.

**Step height evidence** (130, `evidence/territories/w1t1/collision-sweep.json`, reachable m²):

| Step (m) | 0.3 | 0.4 | 0.45 | **0.5** | 0.55 | 0.6 | 0.65 | 0.7 | 0.8 | 1.0 | 1.3 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Area (m²) | 22,182 | 22,363 | 22,457 | **22,583** | 22,741 | 22,788 | 22,811 | 22,839 | 23,587 | 24,220 | 24,597 |

- All 7 exits are reached from 0.3 m upward. From that, the stairs on the exit routes are inferred to rise at most about 0.3 m; no stair rise was measured.
- A cell diff (`work/fullmap_probe/step_diff.py`) shows what each extra step height opens:
  - 0.55–0.6 m mainly opens the tops of `w1t0_f0_kadn1` planters (rise 0.51 m). vnavmesh's Ul'dah customisation forces exactly that PCB unwalkable.
  - 0.7–0.8 m opens 742 m², including a drop from the 84 m terrace onto `tr1515` at about 77 m.
- 0.5 m is the largest value that keeps the planters closed. It equals vnavmesh's AgentMaxClimb; Sapphire uses 0.6.
- **Slope:** 40°, 45°, 50°, 55° and 60° give 22,438, 22,454, 22,583, 22,597 and 22,611 m², with no exit change. 50° sits between vnavmesh's 55° and the probe's 40° classifier.
- **Open:** which 0.45–0.5 m rises are actually walkable in the original game. This needs real-client comparison.

### Exit volumes

- Trigger boxes are the [-1,1]³ cube times the instance matrix. Sources: FFXIVClientStructs `ColliderBox` ("local bounds are (-1,-1,-1) to (1,1,1)"), the ±1 box vnavmesh builds for ExitRanges, and BossMod's ±1 corners.
- With a [-0.5, 0.5] box, two of Ul'dah's exits to 131 are not entered (nearest reachable cell 4.1–4.2 m from the centre). An earlier gate run used that smaller box by mistake.

### Timings (Release build on this machine, single thread)

- `Move` along the real routes: 0.8–1.6 µs per call at 6 m/s / 30 Hz (130 and 131, several runs). Each such call is a single 0.2 m substep.
- Synthetic field with 400 boxes: 1.5–1.6 µs per random move.
- Ground query: 0.32 µs (130), 0.52 µs (131).
- Line of sight over 2.4 m: 1.2–3.6 µs.
- Pack load plus index build: 31 ms (130), 64 ms (131), 77 ms (1039).
- Flood fill of the whole town: 1.5–2.6 s.
- 20 m/s mount moves in random directions from random graph nodes, many of them straight into walls: 4–24 µs at 60 Hz (0.33 m, 2 substeps) and 7–43 µs at 30 Hz (0.67 m, 4 substeps).
  - The spread comes from depenetration iterations and from other processes running on the machine.
  - Pack load and index for 131 varied between 64 and 547 ms across runs on this shared machine.
- The per-tick path does not allocate: it uses `stackalloc` scratch, CSR grid spans and no LINQ.

### Not verified

- Rendered-client agreement of analytic and CollisionBox shapes.
- Door, gimmick and layer-set state at runtime.
- Water and swimming.
- The meaning of 0x1000/0x2000 and of the low nibble.
- Toto-Rak monster and exit placements, and the boss-arena reachability that depends on door events.
- Whether the isolated terrace PopRanges really connect by transport.
- Human feel of the step, slope and radius values.

## Territories built

Served by the authority (2026-12-05): every baked town, field and indoor pack listed in `data/territories/served-index.json` (`tools/server/build_served_index.py`); known geometry-gate failures per pack are in `data/territories/geometry-gate.json` (`tools/server/run_geometry_gate.py`) and are shown as `defects`, not held back. Per-pack table (served as, exits linked, spawns, NPC files, defects): [server-v31.md, Data-driven territories and travel](server-v31.md#data-driven-territories-and-travel-2026-12-05-engineering-only). Rerun both tools after a bake; `r2f1` and `a2f1` were baked during that work and have no gate input yet.

Engineering checks only (data/pack/headless texture bake). No rendered Godot run was done for these three (resource limit while the game was being measured); none is complete. Built with `--workers 6` (the existing option; default is 8), one territory at a time, 2026-12-04. No tool source was changed.

| bg name | TerritoryType | date | counts (scene) | collision gate results | known gaps |
|---|---|---|---|---|---|
| `w1f1` Western Thanalan | 140 | 2026-12-04 | 7,706 base instances (7,663 bg + 43 plan), 810 base models, 100 plates, 910/910 models converted, 0 failed; 88 cells of 128 m + base pack (119 instances, 235k tris, 588 MB uncompressed textures); 3/3 exits paired (130, 141, 341); 15 music ranges (situations 1037, 1038, 1040 x4, 1043 x5, 1089 x4); 550 EventNPC; 33 PopRange; 238 CollisionBox; scene build 711 s; check_scene ok. Largest cells: -4,-3 (726 instances, 241,870 tris, 410 MB), -3,-6 (313,533 tris), -3,-3 (436 MB texture). Shared-store textures referenced 487 (352 MB PNG) | pack 909,683 tris (175,361 tile / 712,930 mesh / 19,900 analytic / 1,492 CollisionBox), 698/698 PCB decoded; **Level gate fails: 429/490 rows have a floor (87.55 %)**, 61 misses, mostly PopRange rows with no collision within 0.1 m (not classified); ENpc 206/211 floors, 192 reachable; exits 3/3 reached from all 32 starts (nearest reachable cell to centre 7.7 / 30.2 / 23.2 m); EventNPC 450/545 reachable | flood stopped at the 3,000,000-node cap (`truncated: true`), so 642,407 m2 and the reach counts are lower bounds; no water/swimming model; cliffs use LedgePolicy.Drop (with ledge blocking the area falls to 266,194 m2, exits 3/3); 31 conditional CollisionBoxes excluded; 8 territory ids share this bg |
| `f1r1` Toto-Rak | 1039 | 2026-12-04 | cell size **32 m** (dungeon; 118 cells + base pack of 158 instances, 327,821 tris, 98 MB textures, because all 142 terrain plates sit in base); 3,324 base instances, 132 base models, 142 plates, 274/274 models converted, 0 failed; 0 exits (no ExitRange in LGB); 11 PopRange; 4 EventNPC; 19 EventObject; 10 EventRange; 21 MapRange; 22 treasures; no musicRanges (BGM comes from the TerritoryType row); scene build 282 s; largest cell 2,0 (85 instances, 64,389 tris); textures 110 (55 MB PNG, 166 MB uncompressed) | collision pack pre-existing, not rebuilt or rerun (Level gate insufficient: 1 row; 11 PopRanges mutually reachable, 19,522 m2, flood not truncated) | no exits, so the exit pairing could not be checked; monster placements are not in the LGB; boss-door events not modelled |
| `w1f2` Central Thanalan | 141 | 2026-12-04 | 7,064 base instances, 634 base models, 103 plates, 737/737 converted, 0 failed; 80 cells of 128 m + base pack (130 instances, 302k tris, 767 MB uncompressed textures); 6/6 exits paired (130, 131, 140, 145, 146, 147); 18 music ranges (bgmSituationId not present in markers, so situations not listed); 421 EventNPC; 40 PopRange; 77 CollisionBox; scene build 826 s (13 m 46 s wall); largest cells: 0,-4 (596 instances), -2,-1 (236,718 tris), 0,5 (379 MB texture) | pack 416,295 tris (154,127 tile / 215,382 mesh / 46,344 analytic / 442 CollisionBox); **Level gate passes: 428/435 rows with floor (98.39 %)**; exits 6/6 reached from all 36 starts (nearest cell 6.5 to 34.8 m from centre); EventNPC 336/392 reachable | flood truncated at 3,000,000 nodes (668,023 m2 is a lower bound); 7 conditional CollisionBoxes excluded |
| `f1t1` New Gridania | 132 | 2026-12-05 | cell 64 m: 2,143 base instances, 383 base models, 319 plates, 702/702 converted, 0 failed; 59 cells + base pack (369 instances, 253k tris, 281 MB textures); 4/5 exits paired (3 -> 133, 1 -> 148; the fifth, ExitRange 4204868 -> 148, has `DestInstanceId` 0 and no destination PopRange, so `check_scene` reports ok=False for this one problem); 2 music ranges; 188 EventNPC; 36 PopRange; 21 CollisionBox; scene build 311 s; largest cell 410 instances / 229k tris / 454 MB texture; scene folder 24 MB; territory 183 shares this bg | pack 106,733 tris (53,148 tile / 45,269 mesh / 8,196 analytic / 120 CollisionBox), 386/386 PCB decoded; **Level gate passes 258/259 (99.61 %)**: the 1 miss is ENpc row 1144352 with a floor 0.3 m below; exits **4/5** (4204868 nearest reachable cell 11.5 m from centre); 30 starts form one group; ENpc 202 of 229 floors reached (unreached: inn/guild room interiors `ia1_room1/2`, `ig0_room`, `if0_room1`, and `b0_air00` airship-landing pieces) | flood hits the 3,000,000-node cap (638,856 m2 is a lower bound; cliffs drop into the surrounding forest). With ledge blocking: 73,457 nodes, 17,643 m2, 4/5 exits. 4 conditional CollisionBoxes excluded |
| `f1t2` Old Gridania | 133 | 2026-12-05 | cell 64 m: 5,886 base instances, 643 base models, 234 plates, 877/877 converted, 0 failed; 80 cells + base pack (296 instances, 349k tris, 308 MB textures); 5 exits, 4 paired (3 -> 132, 1 -> 154; ExitRange 4205073 -> 152 has no destination PopRange, ok=False); 143 music ranges, all festival, 0 base; 1,105 EventNPC; 38 PopRange; 42 CollisionBox; scene build 328 s; largest cell 803 instances / 356k tris; scene folder 97 MB; territories 238 and 865 share this bg | pack 227,106 tris (93,562 / 116,144 / 17,256 / 144), 249 festival mesh and 11 conditional boxes excluded; **Level gate passes 764/784 (97.45 %)**: all 20 misses have a surface 0.1-1.0 m off (17 within 0.5 m, 3 quest ENpc rows 1.0 m below the floor); exits **4/5** (4205073 nearest 12.8 m); 21 starts one group; area 41,382 m2 (flood complete, ledge blocking 40,691 m2); ENpc 740 floors, 41 not reached (16 on terrain tile `tr1514` around x -50..-30, z -90..-125; `iw0_room1/2` interiors) | exits 5th unpaired; no door/event transport model |
| `f1f1` Central Shroud | 148 | 2026-12-05 | cell 128 m: 6,929 base instances, 760 base models, 117 plates, 877/877 converted, 0 failed; 105 cells + base pack (201 instances, 441k tris, 623 MB textures); 4/4 exits paired (132, 152, 153, 154); 0 music ranges (base situation 1004: day/night BGM_Null, battle 13); 133 EventNPC; 33 PopRange; 131 CollisionBox; 149 MapRange; scene build 1,100 s (18 m 20 s; plate models of 30-85 s each); largest cell -1,0 (556 instances), base pack 441k tris; scene folder 22 MB; 12 further territory ids share this bg | pack 628,512 tris (324,662 / 301,938 / 1,628 / 284), 28 conditional boxes excluded; **Level gate fails: 409/486 (84.16 %)**: 77 misses = 67 PopRange (59 with the nearest floor 0.7-3.0 m below the marker, 5 within 0.5 m, 3 at 3.2-3.7 m), 5 ENpc (all within 0.5 m) and 5 BNpc (4 within 0.5 m, 1 within 3 m); exits **4/4** from all 31 starts (nearest cell 11-61 m from the large trigger boxes) | flood hits the 3,000,000-node cap (615,232 m2 lower bound); ledge blocking completes at 1,647,808 nodes / 396,745 m2, 4/4. 19 FATE/quest groups keep layers without a local match (see territory-spawns.md) |
| `s1t1` Limsa Lominsa Upper Decks | 128 | 2026-12-05 | cell 64 m: 6,782 base instances, 699 base models, 47 plates, 746/746 converted, 0 failed; 229 cells + base pack (91 instances, 236k tris, 449 MB textures); 4/4 exits paired (1 -> 135, 3 -> 129); 132 music ranges (2 base, 130 festival); 709 EventNPC; 32 PopRange; 68 CollisionBox; scene build 655 s; largest cell 324 instances / 229k tris / 537 MB texture; scene folder 83 MB; territories 181, 409, 474 share this bg | pack 233,615 tris (94,366 / 130,827 / 8,348 / 74), 288 festival mesh instances excluded; **Level gate passes 434/438 (99.09 %)**: 4 ENpc misses 0.1-0.5 m off at y 44-46; exits **4/4** from 23 of 26 starts (see below); area 202,458 m2 (flood complete), ledge blocking 20,177 m2; ENpc 45 of 416 floors not reached (`ia1_indb` inn interior 7 + 17 LGB EventNPC, `if1_idr6` doors 5, `f0_gilt4` 4, `b0_2fer` ferry piece 3) | start groups: main 23 starts (821,011 nodes, 4 exits); 2 PopRanges at y 92 on the interior floor `id1_flr3` (2,212 nodes, no exit); 1 planevent PopRange at (-53.8, 20.2, 0) on terrain tile `tr1515`, 1.6 m above it, with its own 775,513-node region, no exit and no other start. No transport model (lifts, ferry, aethernet) |
| `s1t2` Limsa Lominsa Lower Decks | 129 | 2026-12-05 | cell 64 m: 7,007 base instances, 729 base models, 47 plates, 776/776 converted, 0 failed; 229 cells + base pack (95 instances, 301k tris, 449 MB textures); 4/4 exits paired (3 -> 128, 1 -> 134 Middle La Noscea); 0 music ranges (base 1020 = day 25, night 26, battle 33); 211 EventNPC; 28 PopRange; 42 CollisionBox; scene build 337 s; largest cell 597 instances / 298k tris / 549 MB texture; scene folder 41 MB; territory 404 shares this bg | pack 243,151 tris (96,360 / 130,722 / 13,328 / 2,741), 24 conditional boxes excluded; **Level gate passes 237/237 (100 %)**; exits **4/4** from 26 of 28 starts; area 202,296 m2, ledge blocking 22,553 m2; ENpc 22 of 225 not reached (`iw1_flrc` 6, `ie2_wal1` 3, `iw1_flr1` 3 interiors) | 2 PopRanges at (-151.9, -129.4, 259.6) on the interior floor `it1_flr2`: 803 nodes, no exit (an instance-style interior far below the town) |
| `s1f1` Middle La Noscea | 134 | 2026-12-05 | cell 128 m: 3,730 base instances, 273 base models, 144 plates, 417/417 converted, 0 failed; 107 cells + base pack (155 instances, 359k tris, 733 MB textures); 4/4 exits paired (129, 135, 137, 138); 0 music ranges (base 1021: day/night BGM_Null, battle 33); 205 EventNPC; 18 PopRange; 58 CollisionBox; 62 MapRange; scene build 779 s; largest cell 1,-2 (388 instances, 212k tris); scene folder 19 MB; 4 further territory ids share this bg | pack 375,323 tris (160,782 / 207,515 / 6,500 / 526), 5 conditional boxes excluded; **Level gate passes 248/251 (98.8 %)**: 3 misses (BNpc and ENpc within 0.5 m, 1 PopRange within 3 m); exits **4/4** from all 18 starts; area 404,822 m2 (flood complete, 1,957,866 nodes); ledge blocking 270,496 m2 | spawns: see territory-spawns.md |

Shared store after the six builds of 2026-12-05 (as reported by the last `check_scene`): models 827 MB (30,931 files), textures 2,287 MB (2,935), Godot compressed textures 773 MB (2,626). Per-territory folders: f1t1 32 MB, f1t2 114 MB, f1f1 57 MB, s1t1 98 MB, s1t2 56 MB, s1f1 41 MB. `--bake` ran headless for each (no issues; no rendered run). A first `check_collision 134` failed in its automatic `dotnet build` of the checks project (cause not investigated; another agent was working in the same tree) and was rerun with `--no-build`. After the 2026-12-05 batch `check_collision 130` gives level 96.56 %, 7/7 exits, but 22,689.75 m2 (documented 22,583): `CharacterMover.cs` and `PcbDerivedWalkGraph.cs` in `src/Reimagined.Geometry` were modified at 23:36-23:39 on 2026-12-04, and the checks exe was rebuilt at 00:12 from that source; no territory tool was touched. `check_scene 130`: base 4,934, plates 27, 564/564, 7/7, 42 cells (unchanged). Territories not yet built that these connect to: 152, 153, 154 (Shroud), 135, 137, 138 (La Noscea).

Shared store after the three builds: models 312 MB (12,986 files), textures 910 MB (1,138), Godot compressed textures 234 MB (870 files, `--bake` ran headless for each; it prints a dummy-renderer `texture_2d_initialize` null error at exit for w1f2 only, harmless to the bake). Per-territory folders: w1f1 74 MB, w1f2 49 MB, f1r1 26 MB. Not confirmed: stream performance and any rendered frame of these maps; layer-set defaults; the 31/7 excluded CollisionBoxes against the real client.

## Batch 2026-12-05 (second, headless, no rendered run)

Built in order: interiors 210 w1e4 and 212 w1e6, dungeons 1036 s1d1, 1037 f1d1, 1038 w1d1 (duties), then 145 w1f3, 135 s1f2, 153 f1f3, 154 f1f4, 137 s1f3, with 152 f1f2 and 138 s1f4 (Western La Noscea; an earlier version of this line wrongly called it the s1d1 neighbour) done earlier in the run (rows below). **Stopped before** 146, 1045 (trial), 139, 1040 and later `uldahTerritoryOrder` entries. 1036, 1037, 1038 are duties; 210 and 212 are interiors; 1039 f1r1 was already built.

| Territory | base instances | plates | models | exits | Level gate | reachable area | notes |
|---|---|---|---|---|---|---|---|
| 152 f1f2 | 7,655 | 119 | 801/801 | 2/2 reached, not from every start | 89.84 % of 610 | 609,274 m2 (cap hit) | 20 ranges; 28 starts, one with its own 1,124,557-node region |
| 138 s1f4 | 8,912 | 144 | 755/755 | 2/2 reached, not from every start | 88.66 % of 723 | 617,748 m2 (cap hit) | 31 ranges; 49 starts; spawns 155 groups, 574 points, floor 571/574, hunting log 50 of 53 found |
| 210 w1e4 | 72 | 0 (no terrain.tera) | 29/29 | 0 | 100 % of 3 rows (insufficient rows) | 172 m2 | interior; no collision/list.pcb in the installation |
| 212 w1e6 | 1,726 | 0 (no terrain.tera) | 138/138 | 0 | 95.0 % of 80 | 1,161 m2 | interior; 13 starts |
| 1036 s1d1 | 6,517 | 31 | 267/267 | 0 | no gated rows | 61,555 m2 | duty |
| 1037 f1d1 | 1,801 | 93 | 305/305 | 0 | no gated rows | 11,390 m2 | duty |
| 1038 w1d1 | 2,713 | 132 | 276/276 | 0 | no gated rows | 19,360 m2 | duty |
| 145 w1f3 | 7,768 | 241 | 961/961 | 3/3 | 87.13 % of 505 | 702,714 m2 (cap hit) | 33 music ranges |
| 135 s1f2 | 7,746 | 116 | 722/722 | 5/5 | 81.63 % of 539 | 509,037 m2 (cap hit) | 17 ranges |
| 153 f1f3 | 8,402 | 217 | 814/814 | 3/3 | 82.46 % of 570 | 247,029 m2 (complete) | 32 ranges |
| 154 f1f4 | 8,378 | 140 | 674/674 | 4/4 | 93.72 % of 382 | 510,631 m2 (cap hit) | 12 ranges |
| 137 s1f3 | 8,541 | 444 | 1,099/1,099 | 4 of 4 reached; **not from every start** | 82.40 % of 716 | 674,131 m2 (cap hit) | 55 ranges; 78 starts, some isolated |

- Fields do not meet the 99 % Level gate; misses are classified in the evidence of each territory (PopRange markers that hover, ENpc/BNpc rows off the floor, water, lifts). The gate was not loosened for ENpc/BNpc.
- **Tool changes.** `build_scene.py`: a missing `terrain.tera` gives an empty plate manifest (interiors); the base pack AABB is `[[0,0,0],[0,0,0]]` when empty (the old value was inf and made the JSON invalid). `bake_collision.py`: a missing `collision/list.pcb` gives an empty list and an entry under `excluded.noTerrainTilesListPcbAbsent`, not an error. `check_scene.py` and `check_collision.py`: ExitRange placeholders (unit box, DestInstanceId 0, ReturnInstanceId 0) are reported separately (`placeholder`, `placeholderExitsExcluded`) and no longer count as unpaired. This explains 4204868 in 132 and 4205073 in 133. `build_music.py`: planner.lgb is read for MapRangeBGM (see territory-music.md).
- **Regression after the tool edits.** `check_scene 130`: ok, base 4,934, plates 27, models 564/564, exits 7/7 (+0 placeholder), cells 42. `check_collision 130 --no-build`: level 96.56 %, 7/7 exits.
- **PopRange hover.** About 80 % of PopRange markers lie on the floor; the remainder hover 0.5 to 20 m, and only in fields. Not consistent, so the gate is unchanged and no projection was added.
- **f1r1 fallbacks (item 5).** The 183 surfaces are textured props whose material is rejected by the client adapter `NativeBgMaterial.gd` (paint key 4f4f0636 other than 7c6fa05b, opacity key a9a3ee25) or are bgprop/water/crystal shaders; they keep their glTF base colour (ColorMap0). A headless load found only 3 water surfaces without an albedo texture, so the white and flat olive result is the adapter's StandardMaterial3D fallback, not a missing conversion. The same rejection explains most of w1f1's ~15,300 fallbacks (mostly the 4f4f0636 paint variant). The pipeline has nothing to fix; the f1r1 pack was **not rebuilt or swapped**. A real fix needs paint/opacity variant support in the client adapter. Follow-up 2026-12-05: done in the adapter, see "BG material variants" below. The large white floor disc in f1r1 turned out to be a second cause: already-adapted `*_bgs0/_bgs1` plate materials blended toward a white `dummy_d` layer 1.
- Unchecked: any rendered frame, stream performance, interior lighting, real-client behaviour of the isolated start groups in 137 (and 152).

Shared store now: models 1.67 GB, textures 5.13 GB, shared total 8.87 GB; all territory folders 1.26 GB (new ones: 210 1 MB, 212 9, 1036 25, 1037 15, 1038 15, 145 70, 135 57, 153 57, 154 50, 137 64, 152 63).

## BG material variants (2026-12-05)

`src/Reimagined.Client/NativeBgMaterial.gd` draws the bg.shpk material-key variants and bgprop.shpk from the sidecar data. A labelled fallback remains only for shader packages that are not reproduced. Since the second change of 2026-12-05 `TerritoryStream.gd` routes its materials through `NativeBgMaterial.classify()/build()/fallback()` (see "TerritoryStream integration" below), so the streamed territories (Ul'dah w1t1/w1t2, the fields, Toto-Rak f1r1) use these rules. The same change dropped the albedo square (see "Colour convention"). The NativeScene path (`NativeBgMaterial.apply()`, used by SafeTown, QuarryScene, TrialField and the legacy Main scene) uses the same rules. That path was checked headless, not rendered.

### Census (instance-surfaces / unique model-surfaces, whole scene: base pack plus every cell)

Tool: `tests/client/bg_material_census.py f1r1 w1f1 w1t1 w1t2 --json ...`. It is read-only, and its `new_outcome()` mirrors `NativeBgMaterial.classify()`. Full output, including the key and sampler tables: `evidence/territories/bg-variants/census.txt` and `census.json`. Every surface in the four scenes carries `COLOR_0` and `TEXCOORD_1`. The pack is not missing vertex colour or UV2.

| shader | f1r1 | w1f1 | w1t1 | w1t2 |
|---|---|---|---|---|
| bg.shpk | 8,484 / 2,484 | 20,377 / 4,495 | 15,871 / 3,459 | 17,160 / 3,369 |
| bgprop.shpk | 1,906 / 7 | 617 / 12 | 146 / 16 | 107 / 8 |
| water.shpk | 3 / 3 | 17 / 16 | 7 / 7 | 7 / 7 |
| crystal.shpk | - | 10 / 10 | 24 / 12 | 14 / 2 |
| river.shpk | - | 7 / 7 | 6 / 4 | 4 / 3 |
| verticalfog.shpk | - | 1 / 1 | - | - |

| bg.shpk material keys (selection) | f1r1 | w1f1 | w1t1 | w1t2 |
|---|---|---|---|---|
| none | 4,259 / 1,327 | 4,268 / 664 | 7,021 / 1,575 | 7,168 / 1,433 |
| b616dc5a=1df2985c (± foreign keys) | 2,058 / 964 | 10 / 10 | 1 / 1 | 16 / 14 |
| b616dc5a=941820be | 275 / 3 | 135 / 42 | 402 / 43 | 382 / 34 |
| a9a3ee25=72aaa9ae (± 575ca84c) | 1,857 / 171 | 726 / 43 | 240 / 81 | 302 / 80 |
| 4f4f0636=bd94649a | - | 7,295 / 2,027 | 3,666 / 934 | 4,086 / 880 |
| 4f4f0636=bd94649a + b616dc5a (1df2985c or 941820be), ± 36f72d5f | 30 / 17 | 4,527 / 903 | 1,201 / 127 | 1,009 / 122 |
| 4f4f0636=bd94649a + 36f72d5f only | - | 2,214 / 598 | - | - |
| 4f4f0636=bd94649a + a9a3ee25 (± 575ca84c, ± b616dc5a) | - | 527 / 63 | 174 / 38 | 276 / 57 |
| cbdfd5ec / 0b59cee7 / bfc2e0f7 / 1a43d949 only (scene/foreign keys) | - | 586 / 131 | 3,143 / 647 | 3,881 / 741 |

Samplers: bg.shpk is single-set (ColorMap0, NormalMap0, SpecularMap0) except f1r1 2,823 / 1,952 and w1f1 3,358 / 1,166 dual-set surfaces, w1f1 179 / 77 with SpecularMap1 only, and w1t1 1. bgprop is always single-set. water/river have only WaveMap/WaveMap1/WhitecapMap(/Reflection) and no albedo map. crystal has ColorMap0, EnvMap, NormalMap0 and SpecularMap0.

| outcome | f1r1 | w1f1 | w1t1 | w1t2 |
|---|---|---|---|---|
| **old adapter** | 6,592 / 2,294 | 5,075 / 855 | 10,567 / 2,266 | 11,447 / 2,222 |
| old fallback, total | 3,801 / 200 | 15,954 / 3,686 | 5,487 / 1,232 | 5,845 / 1,167 |
| – bgprop.shpk | 1,906 / 7 | 617 / 12 | 146 / 16 | 107 / 8 |
| – a9a3ee25 | 1,862 / 173 | 739 / 49 | 263 / 94 | 342 / 88 |
| – 4f4f0636=bd94649a | 30 / 17 | 14,563 / 3,591 | 5,041 / 1,099 | 5,371 / 1,059 |
| – water / crystal / river / verticalfog | 3 / 3 | 35 / 34 | 37 / 23 | 25 / 12 |
| **new adapter** | 10,390 / 2,491 | 20,994 / 4,507 | 16,017 / 3,475 | 17,267 / 3,377 |
| – of which alpha test | 3,016 / 178 | 1,883 / 124 | 583 / 148 | 725 / 153 |
| – of which vertex paint | 30 / 17 | 14,563 / 3,591 | 5,041 / 1,099 | 5,371 / 1,059 |
| – of which two layers by vertex alpha | 1,762 / 891 | 888 / 353 | 1 / 1 | - |
| – of which two layers by height | - | 1,892 / 235 | - | - |
| **new fallback** (water/river neutral tone, crystal diffuse, verticalfog hidden) | 3 / 3 | 35 / 34 | 37 / 23 | 25 / 12 |

Already-adapted surfaces whose look changes (old rule: blend layers by vertex alpha whenever ColorMap1 exists): f1r1 1,061 dual→single (default texture mode), w1f1 578 dual→single and 1,892 vertex-alpha→height blend. The f1r1 dual→single surfaces are the `*_bgs0/_bgs1` plate materials. Their layer 1 is the 4x4 white `bgcommon/texture/dummy_d.tex`, and they caused the white floor disc in the Toto-Rak arrival room.

### What each variant means (evidence)

Evidence: the installed packages in `D:/Download/nj4h96/raw/shpk/ffxiv/050000` (read-only). They are identified by the SqPack index2 hash, which is jamcrc of `shader/sm5/shpk/<name>.shpk`:

| package | file | sha256 / identity check |
|---|---|---|
| bg.shpk | `15c3120f_0_0000012ba600.shpk` | `af25cf806d9b…`, equal to the earlier `tools/engine_route/evidence/material-fidelity/native-bg-shader.json` |
| bgprop.shpk | `2354202f_0_000002a03d80.shpk` | by hash |
| water.shpk | `00e8a5b4_0_000006139e00.shpk` | by hash |
| river.shpk | `1f3ccb95_0_0000059b1480.shpk` | by hash |
| crystal.shpk | `80883910_0_000005301680.shpk` | by hash |
| lightshaft.shpk | `d145f6a9_0_0000055a3680.shpk` | by hash |
| verticalfog.shpk | `6e7b137e_0_000006136580.shpk` | by hash |
| bguvscroll.shpk | `afdb0721_0_000002ab6800.shpk` | by hash |
| bgcolorchange.shpk | `1fccb6b8_0_0000029e2280.shpk` | by hash |
| bgcrestchange.shpk | `c8761e7a_0_0000029f2300.shpk` | by hash |

The package is parsed with the 0x0d01 layout already used by `tools/asset_formats/inspect_bg_shader.py` (after Penumbra.GameData `ShpkFile.cs`; only the format layout is used, no code copied; Penumbra's licence was not re-checked in this change). Pixel shaders of selected nodes were disassembled with Windows `D3DDisassemble` into `evidence/territories/bg-variants/shpk/` (`variants.json` lists node → shader indices). No community key names or semantics were relied on. Every rule below comes from the bytecode.

- bg.shpk material keys (from the package's material-key table, with defaults): `4f4f0636` (default 7c6fa05b; other value bd94649a), `b616dc5a` (669a451b; 1df2985c, 941820be), `36f72d5f` (88a3965a; 1e314009, 6936709f, 9807bac4), `a9a3ee25` (5d146a23; 72aaa9ae). bgprop.shpk has only `a9a3ee25`. Keys a material lists that are not in its package's material-key table do not select a shader. They are ignored: `cbdfd5ec` (a scene key; materials set its default a66b15a1), `575ca84c`, `0b59cee7`, `bfc2e0f7`, `1a43d949`, and `4f4f0636` on bgprop.
- Comparison set: the 48 bg.shpk nodes that share the scene keys and subview of node 15620 (vary only the material keys), plus the same three material combinations under all three `cbdfd5ec` values (nodes 15604–15634). The layer and paint maths were identical across those `cbdfd5ec` values.

| rule | implemented | evidence level |
|---|---|---|
| `b616dc5a` absent/669a451b → **one layer**: ColorMap1/NormalMap1/SpecularMap1 are never sampled and vertex colour is not read (ps 1813, vs 162) | yes (`LAYER_MODE 0`) | **confirmed**: a scan of all 36,964 nodes found no pixel shader reachable with 669a451b that declares `g_SamplerColorMap1` |
| `b616dc5a`=1df2985c → lerp(layer0, layer1, saturate(vertex alpha)) for colour×multiplier, normal and mask (ps 1815) | yes (`LAYER_MODE 1`) | confirmed for the comparison set |
| `b616dc5a`=941820be → blend = saturate(saturate(\|2(a−0.5)\| − k.x)·k.w·sign(a−0.5) + lerp(N0.alpha, N1.alpha, k.y)), a = vertex alpha, k = constant `07eda444`, N = normal-map alpha (ps 1817 lines 254–266, used for colour, normal and mask) | yes (`LAYER_MODE 2`) | confirmed for the comparison set; package default k = 0,0,0,0, materials carry 0,1,0,1 (140) or 0,0,0,1 (75) |
| 1df2985c/941820be with no layer-1 maps → drawn as layer 0 | yes | **inferred**: the engine binds some default for the unbound layer-1 slot, which the package does not show |
| `4f4f0636`=bd94649a → colour = max(colour·multiplier (after the layer lerp) + vertex RGB − 0.5, 0), then squared (ps 1816 lines 384–387, ps 1814; the adapter applies the formula in the same encoded space and leaves the square to the engine's decode, see "Colour convention"); the vertex shader passes COLOR through unchanged (vs 164/166) | yes (`VERTEX_PAINT`) | confirmed; vertex RGB in the data is centred on 0.5 (mean 0.498 near the Ul'dah gate) and reaches Godot unchanged (rendered probe 0.5 → 0.498) |
| `a9a3ee25`=72aaa9ae → discard when lerp(ColorMap0.a, ColorMap1.a) < constant `29ac0223` (ps 3741 vs 1815; depth pass 2411 tests ColorMap0.a only); same in bgprop (ps 137 vs 67) | yes (`ALPHA_TEST`, ALPHA + ALPHA_SCISSOR_THRESHOLD) | confirmed; package default threshold 0, all 523 alpha materials set it (0.5 in 483) |
| `36f72d5f` ≠ 88a3965a → distance-faded anti-tiling. A value noise from the runtime `cNoiseTables0` cbuffer picks two offset UVs for ColorMap/NormalMap, faded in by view depth between `b8acce58`.x and .y (default 50→100 m). 9807bac4 = both layers, 1e314009 = layer 0, 6936709f = layer 1 | **no**, plain sampling | meaning confirmed; not reproduced because the noise table is engine runtime data |
| bgprop.shpk: one layer, albedo (ColorMap0·multiplier)² (the square is the engine decode here), same constant layout as bg.shpk (ps 67) | yes, as bg single layer | confirmed for nodes 536/1144 |
| crystal.shpk: ColorMap0 plus cube EnvMap reflection written to the emissive target (ps 2) | no, diffuse fallback | not straightforward (needs an environment cube) |
| water/river/verticalfog/lightshaft | no | no albedo map; water/river get a labelled neutral tone 0.20/0.27/0.29, and verticalfog/lightshaft are not drawn |

Not reproduced in any variant: native lighting, specular from the mask, the detail maps, wetness, dissolve/aura, and anti-tiling. The adapter keeps `cull_disabled` for every surface. The sidecar has no cull flag (see requests below). The glTF materials of the checked f1r1 models are `doubleSided: true` anyway.

### Rendered before/after, first change (`tests/client/BgVariantMaterialCheck.gd`, since retired)

Standalone window, no server.
- "before" is the TerritoryStream of the time. "after" was a subclass calling `NativeBgMaterial.classify/build/fallback`, still with the squared albedo.
- Cameras were identical, under the town light set-up. Frames and `variants.json` are in `evidence/territories/bg-variants/<bg>/`. Run 2026-12-05 03:54, exit 0.

| | f1r1 (arrival room, native 224, −39.29, −144) | w1f1 (Ul'dah gate arrival 461.6, 95.9, 158.4) |
|---|---|---|
| loaded instance-surfaces / model-surfaces drawn by the fallback, before | 847 / 170 | 3,476 / 1,111 |
| same, after | 3 / 3 (water, neutral) | 5 / 5 (2 water, 2 river neutral; 1 verticalfog hidden) |
| frame time at the near view, 300 frames: avg / p95 before | 4.60 / 6.06 ms | 2.62 / 3.39 ms |
| after | 4.68 / 5.83 ms | 2.81 / 3.61 ms |
| draw calls before / after | 3,222 / 3,222 | 1,928 / 1,924 |

- **Timing.** Not reliable: other agents' Godot instances were running (6 Godot processes listed).
- **f1r1 before.** A large white disc with rings and white patches on the arrival-room floor, plus a few grey-blue untextured faces.
- **f1r1 after.** The disc and patches show the stone/moss floor texture, and no white surface remains.
- **w1f1 after.** Much darker and more saturated (red-brown walls). This is the double decode that the colour convention below removes.
- **Distant foliage.** It thins in the wide view under the 0.5 alpha test, where the old fallback cut at 0.2.
- **Vertex colour in Godot** (60 painted/layered surfaces): RGB 0.5 everywhere sampled, alpha 0.5 or 1.0.
- **Crash seen once.** The first w1f1 "after" run crashed with signal 11 while it compressed alpha-keeping normal maps on a worker thread (`Image.compress(S3TC, GENERIC)`). That was 1 failing run; 3 of 3 runs passed with uncompressed RGBA8. The cause was not isolated beyond that.
- **Checks then.**
  - `BgVariantApplyCheck.gd` passed (f1r1 26, w1f1 57 and w1t1 39 models). The dummy renderer prints `material_get_instance_shader_parameters` errors on `free()`, which are headless noise.
  - `TerritoryLodDummyCheck.gd` passed on w1t1: exit 0, 12 models, 14 instances.

### Colour convention (decided 2026-12-05: the adapter does not square)

The native pixel shader squares the sampled colour before its linear lighting (bg.shpk ps 1813–1817, bgprop ps 67). Until this change both adapter shaders did the same (`ALBEDO = colour²`), while the StandardMaterial3D fallback drew the texture plain. The evidence decides which convention is right for this pipeline.

**(a) What the store holds and what the engine does with it.**
- The shared store holds the native texel bytes unchanged. AssetBridge `NativeBgMaterial.Export` writes each `.tex` with `Png.Write(..., texture.ImageData)`: Lumina's BC decode, BGRA→RGBA, no gamma transform, no sRGB chunk (`tools/engine_route/AssetBridge/NativeBgMaterial.cs` line 17, `Program.cs` `Png.Write`). The values are therefore the game's encoded colour, which its shader linearises by squaring.
- Engine probe `tests/client/BgColourEngineProbe.gd` → `evidence/territories/bg-variants/colour/engine-probe.json`. It uses a black background, zero ambient and one light facing a quad.
  - Lit `ALBEDO = 0.5` reads 0.255 / 0.361 / 0.502 / 0.686 at light energy 0.25 / 0.5 / 1 / 2. Decode-light-encode predicts 0.26 / 0.36 / 0.50 / 0.69; no conversion would give 0.125 / 0.25 / 0.5 / 1.0. White at energy 0.5 reads 0.737, the sRGB encoding of 0.5.
  - Unshaded constant and texture 0.5 read 0.502 / 0.498.
  - A 0.5 texture reads the same with and without `source_color`, and through StandardMaterial3D.
- So this Godot 4.7.2 gl_compatibility set-up treats ALBEDO as encoded colour: it decodes it, lights it and encodes the result. The `source_color` hint is a no-op here.
- My earlier note ("no decode, no encode") misread the same numbers and is withdrawn.
- Consequence: `colour²` decodes twice. That is the dark, over-saturated "after" look in the first w1f1 frames.

**(b) Flat lit surface against the decoded source texture** (`tests/client/BgColourConventionCheck.gd -- probe <scene>` → `colour/<scene>/probe.json`, `probe-*.png`). A 6 m quad faces the scene's sun under the scene's lights, with fog off for the probe only. A grey 0.5 quad gives the effective light per channel: 2.23 / 2.34 / 2.44 for the town lights and 3.18 / 3.19 / 3.09 for field 140. "expected" is the texture decoded once, lit and encoded, averaged per texel.

| texture (lights) | texture mean | expected | plain | squared | StandardMaterial3D |
|---|---|---|---|---|---|
| `w1t0_b0_stbl2_d` (town) | .445 .335 .191 | .643 .500 .301 | .639 .482 .262 | .275 .140 .018 | .639 .482 .262 |
| `w1t0_b0_mtst1_d` (town) | .291 .252 .185 | .426 .381 .292 | .408 .356 .256 | .125 .089 .040 | .408 .356 .256 |
| `w1f1_t0_wall1_d` (field 140) | .385 .278 .209 | .635 .482 .367 | .650 .469 .339 | .252 .110 .041 | .650 .469 .339 |
| `w1f0_a0_stvr7_d` (field 140) | .571 .469 .322 | .896 .776 .549 | .904 .770 .525 | .546 .366 .148 | .904 .770 .525 |

Plain matches the single-decode expectation within about 0.04, and the blue channel runs slightly low. Squared lands at roughly half the brightness and loses most of its blue.

**(c) The town as it is today.** Today's TerritoryStream town (re-measured with a saved copy of the pre-change `TerritoryStream.gd` and the legacy `CODE`) is mixed:
- 9,706 instance-surfaces were drawn squared by the old adapter.
- 4,761 were drawn plain, mostly the 4f4f0636 paint fallbacks.
- The same colour maps appear in both groups, for example `w1t0_b0_mtst3_d` (486 adapter / 6 fallback) and `w1t0_b0_stbl1_d` (2 / 629); see `colourMapsDrawnByBothPaths` in `colour/w1t1/today.json`.

In the frames, the walls drawn by the old adapter are dark red-brown brick next to light tan pillars and frames drawn by the fallback. The client screenshot the user has seen (`evidence/territories/w1t1/cl-town-1/spawn.png`) shows mostly the tan look. **Today's dark brick walls are the bug**: they are the double decode. The light tan surfaces are the correct convention.

**Decision.** `VARIANT_CODE` outputs `ALBEDO = c.rgb`. The colour, multipliers, layer lerp, height blend and vertex-paint formula `max(colour·mult + vRGB − 0.5, 0)` are applied in the shader's own encoded space, which is where the native shader applies them before its square. Only the square is left to the engine's decode.
- The engine uses the sRGB curve where the game uses exponent 2. That is an approximation: a value of 0.5 decodes to 0.214 instead of 0.25.
- The legacy squared `CODE` was removed. It has no remaining user, and `grep` finds no other squared BG path.
- Lights: no exposure change is needed. The field lights come from game data and give plain ≈ expected. The town lights were set while most of the town's visible tan surfaces were already drawn plain. Number: exposure 1.0, no light change.

Frames of today, plain and squared under each scene's lights (`colour/<scene>/{today,plain,square}-<view>.png`, side by side in `sheet-today-plain-square.png`). Lights are mirrored read-only:
- w1t1: Main.gd town view (ambient bcc5cf ×0.42, sun 0.94, Ul'dah fog). `hide_lod_dummy`, focus on arrival PopRange 3693863.
- w1f1: FieldExploration zone 140 (sun 255/243/229 ×1.4, horizon ambient ×0.43, field fog).
- f1r1: Main.gd dungeon view (`NativeEnvironment.configure`, 16 local lights, directional off).

Mean luma / mean saturation of each frame:

| view | today | plain (shipped) | squared |
|---|---|---|---|
| w1t1 spawn | .339 / .316 | .377 / .326 | .185 / .251 |
| w1t1 plaza | .249 / .267 | .312 / .298 | .222 / .256 |
| w1t1 street | .322 / .358 | .365 / .365 | .184 / .299 |
| w1f1 near | .392 / .303 | .389 / .301 | .207 / .338 |
| w1f1 ground | .358 / .315 | .357 / .319 | .232 / .341 |
| w1f1 wide | .483 / .428 | .479 / .419 | .247 / .363 |
| f1r1 near | .064 / .639 | .082 / .883 | .025 / .625 |
| f1r1 floor | .301 / .582 | .120 / .784 | .050 / .709 |
| f1r1 wide | .058 / .628 | .070 / .887 | .023 / .589 |

- **w1t1.** The plain town is slightly brighter than today, and no frame has near-white pixels.
  - The dark brick walls of the arrival court become tan sandstone brick that matches the pillars. The pillars, frames and floor tiles look as they do today.
  - The aetheryte's gold metal is a brighter yellow.
  - Squared turns the whole town dark brown, because the paint surfaces now in the adapter would also be squared.
- **w1f1.** Plain is nearly identical to today: the gate's visible surfaces were the plain fallback before. Squared gives the red-brown, nearly black-foliage look the coordinator flagged.
  - The plain wide view adds teal-blue patches in the lower-left foliage, which today's frame lacks.
  - A flat-colour label render and a render with water hidden (`colour/w1f1/crop-*.png`, script `label-render-script.gd.txt`) show what they are. The canopy is bgprop alpha-test foliage, thinner under the 0.5 cut than under the old 0.2 cut. Under it lies terrain plate ground drawn with paint plus vertex-alpha layers (`w1f1_t0_wall1_d`/`grnd2_d`).
  - Those plates carry bluish vertex RGB, up to B−R 0.365; plate 0073 averages R .385, G .469, B .554. The confirmed paint formula `+ vRGB − 0.5` turns that into the teal. It is source data drawn by the native formula, not water; whether the game shows the same tint there was not checked.
- **f1r1.** Today's floor is lit by the white disc and its patches, the `dummy_d` layer-1 bug, which explains the high luma of the floor view.
  - Plain shows a textured stone/moss floor that stays dark and green-tinted under the source lights.
  - Squared is close to black.
  - The very dim dungeon lighting itself (ambient 0.037 plus local lights) is not part of this change.

### TerritoryStream integration (2026-12-05)

`TerritoryStream.gd` changed in material code only. Main.gd, EncounterView.gd and TerritoryMusic.gd were not touched.
- The pre-change file (sha256 `2a613987…`, unchanged by anyone between the backup and the edit) and the legacy `CODE` stub used to re-measure "today" are kept in `evidence/territories/bg-variants/colour/legacy/`. `TerritoryStream.diff` there holds the final diff: 160 changed lines, all in the header comment, `_shader`, stats, `open()`, the material block of `_build_model()` and the material functions.
- `open()` calls `BgMaterial.warm_shaders()` on the main thread. The legacy `_shader`/`CODE` is gone.
- `_build_model()` parses the model's `bg-materials.json` once (`_sources`). It passes it to `_bg_materials(folder, sources)`, which calls `classify()` and `build()` and caches by `"bg:" + name`, and to `_fallback(old, folder, uri, sources)`, which calls `NativeBgMaterial.fallback()` and caches by folder, name and path.
  - `bg_fallback_opaque = false` still keeps the glTF alpha mode.
  - `opaqueFallbacks` still counts fallbacks made opaque.
  - `_opaque_fallbacks` is removed.
- A first version kept every parsed sidecar for the stream's life. That cost about 50 MB of static memory per territory (headless measurement: 274 f1r1 sidecars 50.8 MB, 910 w1f1 54.4 MB). The sidecars are now dropped after each model build.
- `_height_texture(path)` handles normal maps whose alpha the height blend reads. They are decoded from the PNG and kept uncompressed RGBA8 with mipmaps, in the process-wide `_textures` under `_texture_mutex` with the key `path + "|rgba"`.
  - They never come from the RGTC `.res`, and nothing is compressed on a worker.
  - New stats: `heightTexturesLoaded` and `heightTextureBytes`.
  - `retired`, the process-wide texture cache, `bgAdapterSurfaces`, `fallbackSurfaces` and `opaqueFallbacks` keep working.
- `NativeBgMaterial.variant_shader()` normalises CRLF before inserting its `#define`s. With CRLF in the `.gd` the insertion point was missed, so `LAYER_MODE` stayed undefined and every variant failed to compile ("Unknown character '#'"). This happened twice during this work. It now also pushes an error if the defines are missing.
- An attempt to pre-compile all 12 variants with degenerate warm-up draws was measured and removed. It moved 0.12–4.1 s of compile into one frame after `open()` and compiled variants the scene never uses, so it was worse than compiling at first draw.
- `tests/client/BgVariantMaterialCheck.gd` (the subclass "after" path) was retired; its frames in `evidence/territories/bg-variants/<bg>/` stay as the first record. `BgColourConventionCheck.gd` loads `res://TerritoryStream.gd` itself.

**Client-path measurements** (`BgColourConventionCheck.gd`, plain mode = the shipped stream, versus "today" re-measured from the saved pre-change copy). Each run is one process per scene, loaded until idle (radius `cellSize·4` around the focus). The w1t1 "today" baseline used `hide_lod_dummy`. Each mode had at least two runs and the table shows the last sequential one. Other agents' Godot processes were running (4–6 Godot processes listed), so frame and attach times are indicative only.

| | w1t1 today → plain | w1f1 today → plain | f1r1 today → plain |
|---|---|---|---|
| fallback instance-surfaces (model-surfaces) | 4,761 (1,230) → 37 (23): crystal 24, river 6, water 7 | 3,476 (1,111) → 5 (5): verticalfog 1 hidden, river 2, water 2 | 847 (170) → 3 (3): water |
| adapter model-surfaces (`bgAdapterSurfaces`) | 2,248 → 3,455 | 296 → 1,402 | 2,163 → 2,330 |
| texture memory after load | 98.9 → 125.7 MB | 57.3 → 237.2 MB | 42.0 → 44.7 MB |
| video memory | 125.3 → 152.0 MB | 72.8 → 252.7 MB | 60.4 → 63.2 MB |
| static memory | 152.5 → 179.4 MB | 102.4 → 198.8 MB | 81.2 → 84.4 MB |
| height normal maps loaded | – → 0 | – → 6, 83.9 MB RGBA8+mips | – → 0 |
| largest per-frame attach, last sequential run | 3.19 → 6.3 ms | 4.02 → 8.25 ms | 2.16 → 9.64 ms |
| same, range over all runs (4–8 Godot processes listed) | 2.3–4.8 → 3.2–7.0 ms | 4.0–18.2 → 2.5–8.3 ms (one cold 95.8 ms) | 0.9–3.4 → 5.1–9.6 ms, plus a first-cell spike of 60–120 ms |
| largest frame while streaming, last run | 38 → 52 ms | 30 → 78 ms | 30 → 59 ms |
| load until idle | 1.85 → 2.08 s | 0.96 → 1.38 s | 1.34 → 1.46 s |
| textures compressed on load (cache writes) | 0 → 0 | 0 → 0 | 0 → 0 |

- **Memory.** The extra texture memory comes from the normal, mask and layer-1 maps of the surfaces that were StandardMaterial3D fallbacks before, plus the uncompressed height maps in w1f1. The w1f1 static memory rises by about the height-map size, which suggests the engine also holds a CPU copy of those textures (not isolated).
- **Height maps per territory, if the whole scene loaded** (unique normal maps of 941820be materials with layer-1 maps, RGBA8+mips; BC3 would be a quarter):
  - f1d2 7 maps / 10 MB, f1f1 9 / 151 MB, f1f2 9 / 65 MB, f1f3 6 / 101 MB, f1f4 6 / 101 MB
  - s1f1 11 / 141 MB, s1f2 11 / 145 MB, s1f3 9 / 113 MB, s1f4 11 / 179 MB, s1f5 5 / 112 MB
  - w1f1 8 / 112 MB, w1f2 6 / 93 MB, w1f3 4 / 56 MB, w1f4 3 / 25 MB
  - Towns, f1r1 and the other dungeons: 0.
- **Attach.** The largest single attach exceeds the 2 ms budget in every run, including today. The budget is checked between groups, so one group can overrun.
  - w1t1 and w1f1 overlap with today's range.
  - f1r1 is consistently higher (5–10 ms), and its first cell after the first draw took 60–120 ms in two of four runs.
  - The cause of that attach spike was not isolated. Candidates are texture uploads or material set-up on first use.
- **First draw.** It compiles each variant used, once per process. Measured 37–254 ms (first-cell frame) with a warm driver cache and up to 1.27 s cold, the first time a changed variant is compiled. Today's single legacy shader cost 30–228 ms. TerritoryTown and LoadingCover hold the loading cover until near cells are attached, so this falls into the loading phase there. Whether the dungeon entry hides it was not checked.
- **Stream flight** (`TerritoryStreamCheck.gd w1t1 --tag bgv-before|bgv-after`, the first with a copy of the check pointed at the saved pre-change stream; read-only, no cache writes; `evidence/territories/w1t1/stream-perf-bgv-*.json`):


  | before → after | first pair | second pair (`-bgv-before2`, `-bgv-after2`) | reversed pair (`-bgv-after3` run first, then `-bgv-before3`) |
  |---|---|---|---|
  | all frames, avg | 7.36 → 8.37 ms | 7.59 → 9.51 ms | 7.93 → 4.80 ms |
  | p95 | 12.0 → 16.0 ms | 12.6 → 16.6 ms | 15.5 → 16.0 ms |
  | frames over 16.7 ms | 7 → 239 | 15 → 308 | 215 → 591 |
  | frames over 33 ms | 1 → 1 | 1 → 1 | 1 → 1 |
  | hitches | 0 → 0 | 0 → 0 | 0 → 0 |
  | problems | none | none | none |
  | Godot processes listed | – | 6 before, 8 after | 6 during after, 4 during before |

  - In both pairs draw calls are unchanged (max 9,557 → 9,575), initial load is 31 cells in 1.5–2.1 s, and video memory goes 119.6 → 145.2 MB.
  - **The frame-time regression is not confirmed.** The before-then-after pairs showed a p95 rise of about 4 ms. In the reversed pair, "before" ran later and slower (p95 15.5 ms), so the gap shrank to 0.5 ms, while the count of frames over 16.7 ms still rose and the average fell. Other agents' Godot instances changed between runs.
  - A per-pixel cost is plausible but not profiled: about 4,400 paint surfaces now sample colour, normal and mask maps with the variant shader instead of a plain StandardMaterial3D albedo. A clean measurement needs a machine without other Godot instances.

### Other checks run (second change)

- `BgVariantApplyCheck.gd` (headless, `apply()`): ok on f1r1 26, w1f1 57 and w1t1 39 models.
- `TerritoryLodDummyCheck.gd` (rendered, w1t1, routed stream): exit 0, no errors, 12 models / 14 instances, same nearest instance (model 163 `w1t0_f0_awy2a`, 40.1 m). Its frames are now drawn by the variant shaders.
- `BgColourEngineProbe.gd`: as in "Colour convention" (a); rerun after the change with the same values.
- `TerritoryStreamCheck.gd` without `--bake`: as above. It has no separate read-only mode; without `--bake` it writes only evidence and would write the texture cache only for a missing `.res`, which happened 0 times.
- Not run: TerritoryTownCheck and TerritoryFieldCheck (they need the server).

### Requests for the pipeline (not done here)

- **Cull flag.** Export the material's backface flag (mtrl shader flags) into `bg-materials.json`. The adapter draws every surface double-sided.
- **Height normals.** Bake an alpha-keeping BC3 copy of the `_n` textures used by `b616dc5a=941820be` materials with layer-1 maps (list per territory above; 14 fields). Do it at bake time on the main thread, because S3TC on a worker crashed once. That cuts the uncompressed 25–179 MB per field to a quarter. The stream would then load that copy in `_height_texture`.

### Unverified

- No comparison with the original game in any frame. The colour decision rests on the store format, the native shader's square and the engine's measured decode/encode, not on a side-by-side with the game.
- The sRGB-versus-exponent-2 difference was not corrected for.
- The rules are confirmed on one scene-key combination (plus the three `cbdfd5ec` values). Other scene-key paths, such as dynamic lighting variants, were not diffed.
- Distant foliage thinning under the 0.5 alpha test and the missing anti-tiling are known differences.
- The NativeScene consumers were not rendered: SafeTown Limsa/Gridania (Main preview lights: ambient bacce2 ×0.8, light 1.8), QuarryScene (ambient e3d7ca ×0.85, light 0.85) and TrialField (ambient 0.55×scale, light ≤0.8, cave 1.45 with exposure 1.25). Their adapter surfaces were squared until now and become brighter: in the flat-quad probe, plain is 1.7–3.3× the squared value per channel.
- The game client was not run. The town, field and dungeon entries are not covered by real-client frames.
- The f1r1 entry with LoadingCover was not checked against the first-draw compile spike.
- **Seamless hand-over.** w1f1's field-only variants (paint with height or vertex-alpha layers) first compile when w1f1 streams in. If the 140/141 hand-over has no cover, that is a hitch of about 60–250 ms warm and over 1 s cold. Unverified.
- f1r1 has no flat-quad probe, because there is no sun there. The decision for f1r1 rests on the frames and the engine probe.
- `evidence/territories/w1t1/lod-dummy/` now holds frames drawn with the new materials (overwritten by the rerun).

## Batch 2026-12-05 (third, headless, no rendered run)

Correction: 138 is `s1f4` (Western La Noscea), not `s1d1`. Rows for 152 and 138 were added to the second-batch table above from their evidence files; 138's evidence is complete (scene ok, 755/755 models, exits 2/2 paired, 31 ranges, spawns 155 groups / 574 points, floor 571/574).

### Built in uldahTerritoryOrder order

| Territory | kind | base | plates | models | exits | Level gate | reachable area (3,000,000-node cap, before the cap work) | ranges | spawns | build (s, other work running) |
|---|---|---|---|---|---|---|---|---|---|---|
| 146 w1f4 南薩納蘭 | field | 7,716 | 224 | 790/790 | 2/2 | 90.5 % of 558 | 709,606 m2 (cap) | 42 | 163 groups, 638 points, floor 636/638, log 59/66 found | 1,106 (total 1,539) |
| 1045 w1fa 炎帝陵 | trial | 430 | 89 | 115/115 | 0 | no gated rows | 1,202 m2 | 0 (1 situation) | not a field | 104 |
| 139 s1f5 拉諾西亞高地 | field | 6,510 | 107 | 768/768 | 4/4 | 96.32 % of 299 | 385,043 m2 (2.82M nodes, complete); not every start reaches every exit | 14 | 58 groups, 188 points, floor 188/188, log 18/19 agree | 771 (980) |
| 1040 f1d2 靜語莊園 | duty | 4,868 | 40 | 416/416 | 0 | no gated rows | 16,876 m2 | 0 | not a field | 200 |
| 1041 s1d2 布雷福洛克斯野營地 | duty | 3,264 | 37 | 326/326 | 0 | no gated rows | 48,870 m2 | 0 | not a field | 175 |
| 1046 s1fa 歐・葛莫羅火口神殿 | trial | 605 | 14 | 54/54 | 0 | no gated rows | 0 (no start snapped) | 0 | not a field | 40 |
| 155 r1f1 庫爾札斯中央高地 | field | 6,687 | 506 | 1,061/1,061 | 2/2 | 88.65 % of 828 | 661,077 m2 (cap) | 35 | 139 groups, 528 points, floor 526/528, log 64/69 agree | 1,167 (1,588) |
| 147 w1f5 北薩納蘭 | field | 4,571 | 120 | 555/555 | 2/2 | 90.76 % of 249 | 153,086 m2 (651k nodes, complete), every start reaches every exit | 13 | 43 groups, 131 points, floor 131/131, log 7/8 agree | 452 (536) |
| 156 l1f1 摩杜納 | field | 7,179 | 258 | 965/965 | 2/2 | 94.13 % of 630 | 567,820 m2 (cap) | 20 | 68 groups, 244 points, floor 243/244, log 43/45 agree | 1,874 (2,079) |

- Names are the TC names in `chain.json` (`uldahTerritoryOrder`); the kind labels (field, duty, trial) come from the manifest `category` or, for 1040/1041, the duty folder `dun`.
- **Not built (where I stopped):** 1042 r1d1 (duty), 331 / 1047 r1fa (trial), 1043 w1d4, 1044 w1d5 (duties), 1053/1048/1052 w1d5, 136 test town, the remaining inns and rooms, and everything after them in `uldahTerritoryOrder`. 1042 and 331 were queued and dropped to keep the run to a similar length.
- Nothing is complete. Engineering checks only; no rendered frame.
- Sizes: territory folders w1f4 69 MB, w1fa 6, s1f5 47, f1d2 15, s1d2 17, s1fa 5, r1f1 152, w1f5 41, l1f1 59.

### planner.lgb of 135, 140, 141 (SceneBridge exit 4)

- Cause: these three planner.lgb files use a different header layout from 148/134/152: a 32-byte file header instead of 12 and 8 more bytes in the LGP1 chunk header, so Lumina's `LgbFile` reads a garbage layer count and throws OutOfMemory. Raw bytes were read through `AssetBridge --raw` (single files). 135: 72 bytes, a single group `Planner` with no layers. 140: 312 bytes, layers `LVD_position_01/02` and `LVD_navimesh_01`. 141: 5,304 bytes, layers `LVD_position`, `LVD_navimesh`, `LVD_benchmark` with `bnpc`/`enpc`/`lit` object names. None contains the string `BGM`.
- Fix in `tools/scene_bridge/Program.cs` (`LoadLgbLayers`): on a parse failure it retries once on a copy with the 28 extra bytes removed. 135 then parses (0 layers). 140 and 141 still failed inside the layer records, which use a third layout; that layout is reversed and implemented (2026-12-05, next section). `build_music.py` (`planner_variant_note`) now records a raw scan result in `rangeNotes`: size, layer names and the number of `BGM` occurrences (0 for all three).
- Ranges before and after for 135, 140 and 141: 17, 15, 18 and 17, 15, 18. No ranges were missing; planner.lgb of these three holds no BGM layer. This is evidence by string scan, not by a full parse for 140 and 141.
- w1t1 regression after the bridge change: `check_scene 130` ok, 4,934 / 27 / 564/564 / 7/7 / 42 cells; `check_collision 130` 96.56 %, 7/7, 22,689.75 m2.

### Third LGB layer layout (planner.lgb, 2026-12-05)

Reversed from raw bytes (AssetBridge `--raw`, copies in work/lgb/failed/) and checked against Lumina's `LgbFile.cs` / `LayerCommon.cs` (work/engine_route/Lumina-master). Implemented in `tools/scene_bridge/Program.cs` as a ladder in `LoadLgbLayers`: standard parse, then the existing 28-byte retry (variant `file32+chunk8`), then `ParseOldLayers` (variant `file32+chunk8+layerheader24|2c`). Files that already parse take the first rung, so their output is unchanged; the JSON gets a `layoutVariant` field only for variant files. ToolVersion is unchanged (`scene-bridge/2026-12-04.3`), so cached `parseFailed` outputs stay stale until the ToolVersion is bumped or the cache is cleared.

Layout facts:
- File header 32 bytes (LGB1, size, chunk count, 4 dwords); LGP1 chunk header 8 bytes longer than Lumina's (the retry removes 28 bytes in total).
- The layer offset table sits at chunk position + layersOffset, not directly after the chunk header as Lumina assumes.
- Old layer header is 0x2c bytes (id, name offset (unsigned, relative to the layer start), instance offset, count, 4 flag bytes, LayerSetReferencedList pointer, festival id/phase u16 each, OBSetReferenced pointer+count, OBSetEnableReferenced pointer+count), or 0x24 bytes in f1d1 (no OBSetEnable pair). Lumina's is 0x34. The size is detected by checking that the trailing pairs are plausible in every layer.
- Instance tables are relative to the array start; layer instance arrays precede the layer headers, so offsets are negative. The object header (type, id, nameOff, 36-byte transform) is the standard one, so Lumina's `InstanceObject.Read` is reused.

Regression: old and new binaries give byte-identical output on f1f3 planner, s1f1 planner, w1f3 planner and w1f2 planmap.

The 20 files of `_failed.txt` (all 20 now parse; work/lgb/run_failed.py, summary evidence/territories/lgb-variants/summary.json, per-file evidence/territories/lgb-variants/planner-*.json). The index game_path is None for all 20; paths were recovered by jamcrc over TerritoryType bg paths for 17.

| Member | Territory | Bytes | Variant | Content | Old binary |
|---|---|---|---|---|---|
| 1aa82a57 | f1d1 | 46,648 | 32+8, header 0x24 | LVD_BNPC_Dungeon_01..04 (27/42/40/61), LVD_position_01 (10), LVD_zone_01 (1): 170 BattleNPC, 10 PositionMarker, 1 PopRange | exit 4 |
| f46db603 | w1f1 (140) | 312 | 32+8, 0x2c | LVD_navimesh_01, LVD_position_01, LVD_position_02, all empty | exit 4 |
| 573b30aa | w1f2 (141) | 5,304 | 32+8, 0x2c | LVD_benchmark_01 (12 BNPC, 12 ENPC, 1 LayLight), LVD_navimesh_01 (1 PositionMarker), LVD_position_01 (1), LVD_position_02 (1) | exit 4 |
| 7c514321 | w1ti | 644 | 32+8, 0x2c | LVD_position_01 (1 PositionMarker), LVD_zone_01 (1 PopRange) | exit 4 |
| 7c8dd25f | s1ti | 644 | 32+8, 0x2c | same as w1ti | exit 4 |
| 1dd92a9f | s1f5 | 152 | 32+8, 0x2c | LVD_position_01, 0 objects | exit 4 |
| 7527c9d4 | l1f1 | 152 | 32+8, 0x2c | LVD_position_01, 0 objects | exit 4 |
| 13 files of 72 bytes | w1t1, f1r1, s1h1, w1d2, s1f2, r1f1, f1ti, w1r1, f1d2, s1p1 (10 mapped), 2ed86e33, 7912b5e6, a52d8795 (3 unmapped) | 72 | 32+8 | empty group `Planner`, 0 layers | the 10 mapped parse after the 28-byte retry (exit 0); the 3 unmapped were classified by tools/scene_bridge/lgb_probe.py only, neither binary run |

Contents of 140 and 141 and the effect on territory data:
- 140 (w1f1): three empty layers; no change to territory data.
- 141 (w1f2): no MapRange, MapRangeBGM or PopRange, so the existing music ranges (15 and 18) do not change. LVD_benchmark_01 (id 73652) is also in the planmap with 13 objects (12 ENPC + 1 LayLight, instance ids 1368443..1368460); the planner copy has the same instance ids and positions for the 12 ENPC but older BaseIds (10033/10035/10049 vs 1000033...), and data/territories/npcs/w1f2.json already holds the 12 as layerClass "test". New in the planner: 12 BattleNPC (instance ids 1368411-1368442, BNpcBase 2/14/26, NameId 0, around (-69..-57, -13..-12, -18..-9)) and 3 PositionMarkers (3130792 at (-102.9, 12.3, 293.3) type 3; 1148863 at (-104.2, 13.3, 292.9) type 1; 3130793 at (-189.0, -30.4, 94.2) type 1). A rebuild with the new SceneBridge would add those 12 BNPC (benchmark-layer test placements, NameId 0, so no BNpcName binding is possible; they should stay layerClass "test") and 3 markers to w1f2 and nothing to w1f1. No BGM range, pop range or NPC placement in 140/141 changes.
- w1ti and s1ti: one PositionMarker each (comment ids 124 and 146) and one PopRange (PopType 1) near (0, 1, -6.5). The PopRange RelativePositions read as garbage in the old layout (also in f1d1), so only the object transform is trusted.
- f1d1 side finding: planner.lgb holds 170 BattleNPC placements (11 distinct BaseIds, NameId 0 everywhere, levels 18/20/22/23), 10 PositionMarkers and 1 PopRange. This contradicts the statement in docs/territory-spawns.md and docs/main-scenario.md that client LGBs carry no BattleNPC entries (those notes were made without this file). Not adopted: NameId 0 allows no BNpcName binding, and BaseId/Level plausibility is unverified (the old-layout object payload may differ from Lumina's reading). Record only; check against the dungeon encounter data before use.

Switching the bake to the new bridge: the bake binary tools/scene_bridge/bin/Release/net10.0/SceneBridge.dll was NOT replaced. The new build is work/scene_bridge_variant/out/SceneBridge.dll (other DLLs identical). To switch, copy it over the bake binary, or rebuild with the documented command; then bump ToolVersion or clear the cache for 141, f1d1 and the other seven non-empty files. Territories were not rebuilt. `SCENEBRIDGE_DEBUG=1` prints the exception of a failed parse. lgb_probe.py (tools/scene_bridge/lgb_probe.py) is a standalone probe whose type-name table is partly guessed; Lumina's names are authoritative.

### Level gate misses, all eleven built fields (706 misses of 11 fields)

The gate counts a row as a miss when no standable floor lies within 0.1 m. Classified by the nearest collision triangle in the marker's column (`miss3.py` logic: nearest triangle by vertical gap, water = triangle material with bit 0x800 or 0x8000 within 3 m, "excluded-layer geometry" = an instance that exists in the LGB layers but not in the base pack lies within 8 m horizontally and 10 m vertically). Fields: 140, 141, 145, 134, 135, 137, 138, 148, 152, 153, 154. Not yet classified: 146, 139, 155, 147, 156 (they were built afterwards).

| Class | PopRange | ENpc | BNpc | typical gap (median) |
|---|---|---|---|---|
| marker above the floor, 0.1-0.5 m | 33 | 35 | 23 | 0.28 / 0.26 / 0.17 m |
| marker under a surface, 0.1-0.5 m | 14 | 12 | 14 | 0.22 / 0.15 / 0.12 m |
| marker above the floor, 0.5-3 m | 328 | 15 (+21 near excluded-layer geometry) | 4 | 1.65 / 1.14 (0.92) / 0.58 m |
| marker above the floor, over 3 m | 102 | 11 (+15 near excluded-layer geometry) | 0 | 3.7 / 14.1 (27.2) m, max 30 m |
| marker under a surface, 0.5-3 m | 23 | 7 | 0 | 1.5 / 0.7 m |
| marker under a surface, over 3 m | 12 | 0 | 0 | 4.4 m |
| water-flag surface within 3 m | 20 | 12 | 5 | 0.8 / 0.15 / 0.25 m |
| no surface in the column | 0 | 0 | 0 | - |
| total | 532 | 128 | 46 | |

- PopRange (75 % of all misses) is the hovering marker class already found in the first run: 80 % of PopRange markers sit on the floor and the rest float 0.5 to 20 m in fields. It is not a collision gap.
- ENpc / BNpc (174 misses, 3.4 % of 5,060 gated ENpc/BNpc rows):
  - 84 are within 0.5 m of a surface (47 ENpc, 37 BNpc): marker placement just outside the 0.1 m tolerance (feet-on-mesh offset, sloping ground), not missing collision.
  - 36 ENpc (21 at 0.5-3 m, 15 at over 3 m with a median 27 m) stand above terrain next to geometry that lives only in layers outside the base pack (festival, conditional or temporary layers; 441 mesh instances are excluded in s1f3 alone). The cause is the layer rule, not a missing PCB. This is a proximity test, not proof of which instance carries the NPC.
  - 19 (15 ENpc, 4 BNpc) lie 0.5-3 m above terrain with no excluded geometry and no water-flag triangle in the column: either wading in water whose surface is not a collision triangle, or props without collision. Not separated further.
  - 11 ENpc lie over 3 m (median 14 m) above terrain with nothing nearby: unexplained.
  - 17 (12 ENpc, 5 BNpc) have a water-flag surface within 3 m.
- Water as a class: real but small (37 of 706 misses, 5 %; 17 of 174 ENpc/BNpc). The existing pack already contains water-flag triangles (0x800/0x8000) and treats them as solid and standable. What it does not contain is a swim or wading surface at the water level of the sea and ponds: the nearest triangle there is the seabed or pond floor, so a marker at the water line is above it. To make the gate treat water as a surface, the bake would need (a) the water plane height per area, which I did not locate in the PCB data (scene instances with `water.shpk` or `river.shpk` are only a handful per field, for example 8 in s1f3), emitted as triangles with a distinct material class, and (b) a gate rule that counts that class as floor for the markers and a mover rule for wading or swimming. This is an inference; no water level source was verified.

### Flood cap (item 5)

`check_collision.py --max-nodes N` raises the cap of every variant (the checks exe already reads `maxNodes` from the variant input; no source change under `src/`). Run with 12,000,000. The flood is single-threaded, so workers do not help; memory peaked at 4.3-5.2 GB at the cap (31.7 GB machine). Time is about 40 microseconds per node per variant and three variants run, so a full run costs 3 to 40 minutes. Other builds and floods were running at the same time, so times are indicative.

| Field | before (cap 3M) | after (cap 12M) | time | complete? | every start reaches every exit |
|---|---|---|---|---|---|
| 154 f1f4 | 510,631 m2 | 753,611 m2 (4.54M nodes) | 445 s | yes | yes (was a lower bound) |
| 152 f1f2 | 609,274 m2 | 664,666 m2 (3.34M) | 405 s | yes | yes (was false) |
| 137 s1f3 | 674,131 m2 | 835,199 m2 (4.30M) | 492 s | yes | no: isolated starts are real |
| 145 w1f3 | 702,714 m2 | 1,369,872 m2 (5.73M) | 521 s | yes | yes |
| 140 w1f1 | 642,407 m2 | 661,011 m2 (3.10M) | 268 s | yes | yes |
| 141 w1f2 | 668,022 m2 | 2,442,694 m2 (10.77M) | 1,086 s | yes | yes |
| 135 s1f2 | 509,037 m2 | 2,091,091 m2 (12M) | 2,153 s | **no, cap hit** | yes |
| 138 s1f4 | 617,748 m2 | 2,752,942 m2 (12M) | 2,893 s | **no, cap hit** | no |

- 135 and 138 are coastal: with the default `Drop` ledge rule the flood walks off the cliffs onto the sea floor and keeps going. The `final-ledge-block` variant, which refuses ledge drops, is complete for both (135: 5.85M nodes, 138: 0.89M nodes). Raising the cap further will not make the default variant complete there; a region bound (the existing `maxRadius`) or a sea-floor exclusion is needed.
- Not rerun with the larger cap: 148, 132 (town 132 is also truncated), 146, 155, 156. Their areas in the evidence remain lower bounds (3M cap).
- Time scales with node count, not with the number of exits. A regional flood (`maxRadius` around starts and exits) would be cheaper but changes what "reachable area" means.

### Sidecar cull flag

`tools/territory/sidecar_flags.py` (new; also called at the end of `build_scene.py`) reads the `MaterialFlags` word from each material's `.mtrl` header (`tools/territory/mtrl_flags`, one Lumina process for all paths; cache `state/conversion-cache/shared/mtrl-flags.json`) and writes into every row of `bg-materials.json`: `materialFlags`, `materialFlags2`, `hideBackfaces`, `twoSided`, `mtrlSha256Checked`. Bit 0x01 is `HideBackfaces` in xivModdingFramework `EMaterialFlags1`; set means one-sided, clear means two-sided. Only the sidecar files were rewritten (atomic replace, added keys only); no mesh or texture was touched. All hashes match `sourceSha256` (0 mismatches). Report per territory: `evidence/territories/<bg>/sidecar-flags.json`.

Unique two-sided materials per territory (of unique materials): f1d1 4/87, f1d2 8/146, f1f1 29/333, f1f2 42/367, f1f3 25/314, f1f4 22/240, f1r1 13/117, f1t1 6/148, f1t2 19/228, s1d1 2/87, s1d2 21/135, s1f1 16/210, s1f2 23/314, s1f3 44/388, s1f4 25/445, s1f5 31/240, s1fa 0/23, s1t1 7/240, s1t2 4/257, w1d1 1/62, w1e4 0/26, w1e6 1/52, w1f1 16/250, w1f2 17/261, w1f3 16/325, w1f4 16/244, w1fa 5/46, w1t1 1/128, w1t2 2/116, r1f1 11/302, w1f5 2/171, l1f1 14/289. About 5 % of materials are two-sided. Flag values seen: 12 (two-sided) and 13 (one-sided) for almost all, 28 and 29 for a few. Only materials of models with a bg sidecar are counted.

### Height-blend normal maps, BC3 bake

`tools/territory/bake_height_normals.py` plus `bake_height_normals.gd` (new; headless Godot, main thread, `compress_from_channels(S3TC, RGBA)` giving `FORMAT_DXT5` with mipmaps). A height-blend material is a bg.shpk sidecar row with `b616dc5a=941820be` and `g_SamplerColorMap1`; its maps are `g_SamplerNormalMap0` and `g_SamplerNormalMap1` (Map0 stands in for a missing Map1), the ones `NativeBgMaterial.build` loads as `normal_height`.
- Cache: `state/conversion-cache/shared/textures-godot/<texture rel path without extension>.rgba.res`, an Image resource (FORMAT_DXT5, mipmaps, `FLAG_COMPRESS`), next to the existing `<rel>.res` files, which are unchanged. 122 maps in total over the built fields (1.48 GB as RGBA8 with mips, 0.37 GB as BC3 in VRAM); bake time about 8 s. List per territory: `evidence/territories/<bg>/height-normals.json`.
- Per field (maps, RGBA8 with mips -> BC3 in VRAM, quarter size): f1d2 7 (10 MB), f1f1 9 (151 -> 38), f1f2 9 (65 -> 16), f1f3 6 (101 -> 25), f1f4 6 (101 -> 25), s1f1 11 (141 -> 35), s1f2 11 (145 -> 36), s1f3 9 (113 -> 28), s1f4 11 (179 -> 45), s1f5 5 (112 -> 28), w1f1 8 (112 -> 28), w1f2 6 (93 -> 23), w1f3 4 (56 -> 14), w1f4 3 (25 -> 6). w1f1 has 8 maps in the data, not 6.
- Change needed in `TerritoryStream._height_texture()` (not made here): after `var key := path + "|rgba"` and the cache lookup, in place of the `Image.load_from_file` / `convert` / `generate_mipmaps` lines, load the baked image when it exists:
  1. `var baked := compressed_path(path).trim_suffix(".res") + ".rgba.res"`
  2. `var image = ResourceLoader.load(baked, "Image", ResourceLoader.CACHE_MODE_IGNORE) if FileAccess.file_exists(baked) else null`
  3. `if not (image is Image): image = Image.load_from_file(path) ...` (the existing uncompressed path stays as the fallback), then `ImageTexture.create_from_image(image)` as now. `heightTextureBytes` should count `image.get_data().size()` of the loaded image.
- New territories get their maps from `bake_height_normals.py <id>`; it is not yet called by `build_scene.py`.

### Question for evidence: bluish plate colour in w1f1

Data from the 100 `w1f1` terrain plates (`bgplate/*.mdl`):
- Every plate material is `bg.shpk` with `4f4f0636=bd94649a` (paint), `MaterialFlags` 13, and one of the same few key combinations (`b616dc5a` absent, `1df2985c` or `941820be`); 20 plates also carry a `water.shpk` or `river.shpk` row. No plate has a different paint key or flag word.
- All plates have the same vertex layout: one colour element (usage Color, index 0, UByte4n); no second colour set. Raw MDL headers read for plates 0081, 0074, 0082, 0089, 0001, 0002, 0010, 0050.
- Bluish vertices (blue - red above 0.12 and blue at least green) are few: 2,286 of 219,088 (1.0 %). Four plates hold 78 % of them (0081: 737, 0074: 420, 0082: 406, 0089: 229); plates with water or river materials hold 0.14 %, other plates 1.68 %. Plate means: 0081 is 0.44 / 0.48 / 0.52 and 0089 is 0.45 / 0.49 / 0.52 (alpha 0.39 and 0.47); the mean over all plates is 0.495 / 0.497 / 0.499.
- So the mtrl and mdl hold no key, flag or second colour set that marks those plates as exempt from the paint; the blue is in the vertex data itself, concentrated on four plates. The data does not say the paint should not apply there. Which plate sits under the crop's canopy was not determined (the crop has no plate labels). Not checked: whether the game lights those plates differently.

## Batch 2026-12-05 (fourth, main-story order, headless, no rendered run)

Order source: `data/story/msq/territory-demand.json` `routes.uldah-thm.order`, restricted to unbuilt packs, plus `f1e4` (204) which ranks 4 in the gridania route and is not in the Ul'dah list (uldah-gla and limsa add nothing else in their first 20). Engineering checks only: data, packs, headless texture bake, flood fills. Nothing here was rendered or played, and no territory is called complete.

### Tool changes in this batch

- `build_scene.py` now ends by running `bake_height_normals.py <bg>` (BC3 bake of the height-blend normal maps, headless Godot, main thread). Verified on 331 (0 maps), 418 (5 maps); failures are printed and do not fail the build.
- `check_collision.py`:
  - `--extent`: flood only inside the Map-sheet rectangle (`tools/territory/flood_bound.py`, new). See "Coastal flood bound" below.
  - When a territory has no non-festival PopRange, the starts fall back to the non-festival EventNPC, then EventObject placements, recorded as `startSource` in the evidence. See "Start snapping".
  - The evidence now carries `exits.mainGroupPass` and `exits.isolatedPockets` (start groups of at most 2 % of the largest group's nodes with no exit, with coordinates). `perStartPass` itself is unchanged.
- `tests/Reimagined.Geometry.Checks/GateReport.cs` (tests, not src): variant field `floodPack` (flood on another pack, level points and standability on the full pack) and `areaLandSupportM2` / `areaWaterOnlyM2` (per 0.5 m flood cell: land = at least one non-water node, water-only = every node carries 0x800/0x8000 or is a CollisionBox plane; the earlier any-water-node metric was replaced because it overcounted). The checks exe was rebuilt at 06:50. 
- The planner.lgb note `SceneBridge exit 3762504530 ... raw scan failed` in `music.json` of the new interiors, duties and r1fa means the file does not exist in the installation: `AssetBridge --raw bg/.../level/planner.lgb` throws `FileNotFoundException` for r1fa and w1d5 (checked directly). It is not a parse failure.
- `build_spawns.py` exits 1 with `No placement reference for <bg>: HTTP 404` for towns and interiors (the Sapphire dataset has no file for them). That is the expected "no ambient monsters" outcome; `check_enemy_names.py` still runs clean (1,632 names, 0 issues after r2t1).

### Start snapping: 1046 s1fa and 139 s1f5 (defect 2, 2026-12-05)

Engineering checks of baked PCB data and the C# mover. Nothing was walked in a client.

**1046 s1fa (bg `s1fa`, territory ids 293, 296, 954, 1046; TC name 歐・葛莫羅火口神殿 in `chain.json`): "no start snapped" was "no start".**
- The gate had 0 starts. The LGB layers of s1fa contain no PopRange and no ExitRange at all (`scene/markers.json`: `popRanges` absent, `exits` 0; collision manifest markers are 4 EventNPC and 2 EventObject). Nothing failed to snap, because there was nothing to snap. The Level sheet has only QuestMarker rows (type 51) for these ids.
- Rule change in `check_collision.py`: when a territory has no non-festival PopRange, the starts are its non-festival EventNPC placements, then EventObject placements, and the evidence says so (`startSource: "fallback:EventNPC (no non-festival PopRange in the LGB layers)"`). The rule applies to any territory without a PopRange, not only s1fa. PopRange territories are unchanged (`startSource: "PopRange"`).
- Result (1046, `--max-nodes 12000000`): 4 of 4 EventNPC starts snap, at (2.3, 0.0, 6.0), (-2.6, 0.0, 6.1), (0.5, 0.0, 5.9), (-1.3, 0.0, 6.2); one start group, 8,808 nodes, 2,202 m2, flood complete. The two LGB EventObjects at (0, 0, 24) and (0, 0, -10) and the 4 NPCs are reachable (6 of 6 rows), the QuestMarker row has a floor. No exits exist, so no exit result.
- This is an arena-sized area from the NPC positions, not proof that the trial arena is that size: the pack bounds are x -184..213, z -152..276, and only what the starts reach is flooded.

**139 s1f5: 4 of 4 exits are reached from the 25 starts of the main group; two starts are closed pockets.** Not a snapping failure: both starts snap.
- The 27 starts: 25 in the main group (2,819,198 nodes, all 4 exits) and two closed pockets. Start 4 at (378.7, -3.4, 55.9) has 244 nodes and nobody reaches it. Start 5 at (385.4, -3.4, 46.1) has 403 nodes: the main group reaches it (a one-way drop-in from higher ground, 26 starts reached in the report) but it cannot get out. The two regions are disjoint (244 + 403 = 647 nodes in a joint flood, 161.75 m2, x 376.3..393.3, z 41.3..69.8, floor y -3.1..-0.96).
- Source of the two PopRanges: planmap layer 90321 `LVD_MapRange_02`, `layerSetReferenceType: Include` (a conditionally included layer set), PopRange ids 8497938 and 8497939 (ids above 8.4 million are later content; the other 25 starts are in other layers). The floor around them is terrain tile `tr2216` (0x7004 and water-flag 0xb80d) with ruin collision meshes (`s1f5_r1_debr*`, `wal1a`, `wal2b`, `gate4`, `s1f5_b1_wlk*`, `ruin3`, `arch1`).
- Cause (measured by re-flooding only these two starts, which is cheap because they are closed; report `state/conversion-cache/runlogs/s1f5-iso-report.json`): dropping every analytic BgPart box releases them (2.83 M nodes, 4/4 exits). Dropping CollisionBoxes, ignoring 0x400 or raising the step to 0.6, 0.8 or 1.0 m does not. Step 1.3 m releases them. Dropping any single one of the analytic boxes `s1f5_b1_wall1.mdl` instances 3799361, 3799362, 3799363, 3799364 or 3799365 releases them on its own (flood past 40,000 nodes); dropping 3799354, 3799360, the `s1f5_r1_lamp1` cylinder or `s1f0_a0_oba19` box does not. Those five boxes form one diagonal wall on the west side of the pockets: AABBs from (386, 34) to (374, 65), floor of the pocket -3.1..-0.96, box tops at y +1.0, material 0x207005. With the rock and ruin meshes on the other sides they close the pockets.
- Reading: the two PopRanges sit in pockets closed by a chain of analytic-box colliders (five segments of one ruin wall). This is the collision the pack has. Whether the original game keeps the pocket closed, whether the analytic boxes are as large as the baked ones (they are built from LGB bounds and were never compared with the `s1f5_b1_wall1.mdl` model, see "Analytic (Box-type) BgParts" above), or whether the layer-set `Include` marks these starts as event arrival points that are not entered by walking, is not decided. The rule is **not** changed: perStartPass stays false for 139, because the main group is correct and the pocket is real geometry in the pack. The evidence now reports it: `gates.exits.mainGroupPass: true` and `gates.exits.isolatedPockets` with the two starts, node counts and coordinates, so the cause is a data fact in the evidence and not a vague "does not reach every exit".
- The same fields now exist for every collision evidence file written from now on (earlier territories keep their old files until rerun).

## Lighting (2026-12-05)

Local lights of the original towns, from the game's own LayLight instances; sun energy of the Ul'dah town from the ENVB noon record. Rendered engineering checks in standalone windows (`tests/client/TerritoryLightCheck.gd`, `LightLimitProbe.gd`, `TerritoryLightsClientWiring.gd`), not the game client under human play. No parity claim: the curve, radius and exposure of the original lights are not in the data (see "Gaps"). Frames: `evidence/territories/lighting/<bg>/{before,lights,...}-<view>.png` with `.json`, all sheets in `evidence/territories/lighting/sheet-before-after.png`.

### Survey: what lighting data exists

| Data | Where | Status |
|---|---|---|
| LayLight instances (point 2, spot 3, line 5, plane 4): colour bytes + Intensity (`DiffuseColorHDRI`), Attenuation (2 or 3), RangeRate (always 1), cone degree and cone coefficient, specular/BG-shadow/character-shadow flags, full native matrix (shared-group chain included), layer | `scene/layers/{bg,planmap,planlive,planevent}.json` `environments` (SceneBridge, already exported by `build_scene.py`; no change needed). Struct = Lumina `LightInstanceObject`; it has **no radius field**. | Parsed (Lumina). w1t1 968, w1t2 1,170, w1f1 494, f1r1 288 |
| EnvSet volumes (ENVB path, shape cuboid/cylinder/ellipsoid, priority) | same `environments` | Parsed. w1t1 36 (27 not seasonal), w1t2 50, w1f1 28, f1r1 9 |
| EnvLocation (SH ambient probe `.amb`, env map `.tex`) | same | Parsed. w1t1 2, w1t2 2, w1f1 9, f1r1 5 |
| ENVB, local (`lenv_w1t_indoor`, `_indoor_fog`, `lenv_w1_indoor`, `lenv_w1_cave`, `lenv_w1f1_down/gass`, `lenv_f1r1_cave01`) and global (`genv_*`, from the LVB, `town_daylight.py`) | AssetBridge `--raw`, one file each; `tools/asset_formats/inspect_environment.py` (own reader following Physis layouts) | Header, sections (owner id = weather: 1, 2, 3, 4, 7, 15, 101 in the indoor files) and timeline kinds 0 (sun/ambient scale), 6 (wind), 9, 10, 13 (fog) decoded. Kinds 1, 2, 8, 11, 12 are retained by offset only; first-frame bytes of `lenv_w1t_indoor` owner 1 (little endian, starting with the time float): kind 1 `00c028472000000028000000300000000000a0410000a0410000a04100000000e5f2ffffcdcc4c3e`, kind 2 `00e0444700000000020000006666663f0000803f1c00000024000000acb3bfff0000803facb3bfff`, kind 8 `00c02847000000009a99993ecdcc4c3d7b142e3e100000002c000000480000006400000000c0a846`, kind 11 `00c02847300000000200000038000000400000000000000000000040480000005000000000000000`, kind 12 `00207d470000000000000000000000000000000020000000cdcccc3d00002040cce0ff000000803f`; meaning not established) |
| AMB (SH ambient probe) | `bg/.../level/envl/evl<id>.amb` | Parsed (header 172 bytes, 32 keyframe counts, 112-byte frames = 27 SH floats + time). The L0 values and their normalisation are **not** verified as an ambient colour (see Gaps) |

The sidecar `state/conversion-cache/territories/<bg>/lighting/lights.json` keeps every light with its position, basis, scale, colour, intensity, attenuation, cone, flags, layer, root layer, gating, containing volumes, cell; the volumes with matrix and inverse; every EnvLocation; the ENVB keyframes of kinds 0 and 13 for each owner/weather of each local ENVB; the AMB L0 and noon-nearest keyframe per weather slot. A later weather driver can read them (`TerritoryLights.weather_id` is in place and not used; `time_seconds` is now set by WorldClock, and the time-of-day keyframes of the global ENVB are in `config/towns/daynight.json`, see "Time of day"). Raw files are in `lighting/raw/` (read-only copies fetched once).

### Export (`tools/territory/export_lights.py`)

`python tools/territory/export_lights.py w1t1 w1t2 w1f1 f1r1` (26 s for the four, 8 raw files fetched). Separate script; `build_scene.py`, SceneBridge and their outputs are unchanged. Reads the four layer files, `manifest.json` cell size.
- Gating mirrors `build_scene.py` (`visibleByDefault`): a root layer with a festival or temporary flag, or a bg-file `Include` layer-set, is `gatedOff`. w1t1 171 lights, w1t2 79, w1f1 0, f1r1 0. Festival/temporary flags that come from shared-group parents are not in the environment records (not applied).
- Interior rule: the light lies inside a non-seasonal EnvSet volume (volume = unit shape [-1,1]^3 x marker matrix, like the trigger volumes). Convention check: Momodi (21.07, 7.45, -78.78) and the dozing NPC (22.33, 7.77, -108.84) both fall in volume 1 (Quicksand, `lenv_w1t_indoor`, cylinder radius 21.8). The Steps of Nald arrival PopRange (-144.3, -3.15, -163.1) also falls inside a volume (cuboid, gate house); the convention was not confirmed against an independent boundary.
- Counts (active = not gated, any type): w1t1 797 (interior 382, exterior 415), w1t2 1,091 (832 / 259), w1f1 494 (185 / 309), f1r1 288 (87 / 201). Types: w1t1 716 point, 236 spot, 14 line, 2 plane. 86 w1t1 lights have a matrix scale other than 1 (not used). Lights per 64 m cell (active, any type): w1t1 max 104 (68 interior), 15 cells above 16; w1t2 max 130 (129 interior), 19 cells; w1f1 (128 m) max 62 (26); f1r1 (32 m) max 10. The Quicksand volume holds 68 lights: 46 point, 22 spot; 31 on layer BG_004, 37 on `sgbg_w1t0_a0_lamp*` shared groups (hanging lamps inside the room, so lamp groups are not an exterior/night marker by themselves).

### Client (`src/Reimagined.Client/TerritoryLights.gd`)

- **Hook.** `TerritoryTown._territory()` got one line after `add_child(stream)`: `preload("TerritoryLights.gd").attach(stream, project_root, bg)`. `TerritoryStream.gd` is untouched: `TerritoryLights` is a child of the stream node (native coordinates, follows the 130/131 visibility toggle), polls `stream.loaded_cells()` once per frame and registers the lights of attached cells and forgets those of unloaded ones (data only, no node per light). `attach()` only accepts `CLIENT_TERRITORIES = w1t1, w1t2, w1f1`. Nothing calls it for w1f1 in the client yet (the field stream is created in Main.gd's bound-territory path, not touched), and f1r1 keeps `NativeEnvironment`'s own 16 lights. Verified through the real class: `TerritoryLightsClientWiring.gd` builds `TerritoryTown` for w1t1 and the TerritoryLights child exists, 782 drawable lights registered from 43 loaded cells, 15 in range at the Quicksand seating, all drawn (client-wiring.json).
- **Engine limits (measured, `LightLimitProbe.gd` → `limit-probe.json`).** Godot 4.7.2 gl_compatibility: `max_lights_per_object` = 8, `max_renderable_lights` = 32, `max_renderable_elements` = 65,536. One mesh or one MultiMesh is lit by at most 8 omni **and** 8 spot lights at once (mixed 8+8 all contribute, 12+12 → 16). Which 8 of the overlapping ones is arbitrary (omni 12 → indices 0, 1, 10, 11 dropped; 24 → 8 dropped on each side), not the nearest. A cell-wide MultiMesh or terrain plate overlaps far more than 8 lights, so more real lights than 8+8 cannot be made to work.
- **Budget.** A fixed pool of 8 omni + 8 spot real lights (16 of 32 renderable) is re-ranked every 0.2 s. A light is a candidate when it is in a loaded cell, shares a volume with the focus (camera + 4 m along its view direction, or `focus_override`) and its radius reaches the focus; ranked by its estimated contribution at the focus, an active light keeps its slot unless a challenger is 25 % stronger; new lights ramp in over 0.3 s. Because only 16 lights exist, every object's limit holds. Nothing is dropped silently: `stats` counts candidates, in range, drawn and `notDrawnInRange`. Measured: Quicksand 68 lights, **15 in range** at both seating and counter cameras (8 omni + 7 spot), `notDrawnInRange` 0, maximum in range seen 15; refresh 0.5–1.0 ms. w1t2 interior1: 11 in range (4 + 7). With the focus in no volume (outdoors) the pool took no lights in the first version; since the time-of-day change it takes the exterior lights (see "Time of day"). Whether the budget is enough for the real game cannot be said: a room with more than 16 lights in range at the focus would drop the weaker ones (not seen in the frames below).
- **Shadows.** All local lights have shadows off. The data flags 417 of the 955 w1t1 bg lights as BG-shadow casters; the Toto-Rak measurement (`NativeEnvironment.gd`) was 13.2 ms with 12 shadowed lights against 1.96 ms without. `ShadowBudget` is not reused here.
- **Light types.** Point and spot are drawn. Line (14 in w1t1, 44 w1t2, 11 w1f1) and plane (2, 7) lights are not (the dungeon path skips them too). 
- **Spot direction.** The beam axis is the native +Z: 224 of 236 w1t1 spot lights, 344 of 348 w1t2 and 55 of 59 w1f1 have a +Z that points down (hanging and wall lamps), so the Godot node is turned half a turn about Y. `NativeEnvironment.add_local_lights` (dungeon view) does not turn them, and 76 of the 103 f1r1 spots have +Z down: those 16 dungeon lights may point up. Not changed here (dungeon path stays as it was); to be checked by whoever owns the dungeon look.

### Colour convention for the lights

`light_color = Color8(rgb bytes)`, `light_energy = Intensity`; no other conversion. Probe (`LightLimitProbe.gd` colour probe): a grey 0.5 quad, black background, zero ambient, one flat omni of (255, 210, 76) at energy 1 under it. Output 0.502 / 0.408 / 0.129; against a white light (0.502 on all channels) the linear ratios are 1.000 / 0.642 / 0.070. The engine's decode of the bytes predicts 1.000 / 0.644 / 0.072, treating the bytes as linear predicts 1.000 / 0.824 / 0.298. So Godot decodes `light_color` like ALBEDO (single decode), and passing the bytes as encoded values is the same convention as the textures, the fog and the sun record. What the probe cannot show: whether the game's own light bytes are sRGB-encoded; the data does not say. The assumption is the one the rest of the pipeline already makes.

### How Attenuation, Intensity and the radius become a Godot light (candidate, not data)

The struct has Attenuation (2 or 3), RangeRate (1) and Intensity only. The radius is the cut-off used by `NativeEnvironment` (energy / d^2 reaching 0.01): R = sqrt(Intensity / 0.01) x RangeRate (e.g. 2.2 → 14.8 m, 4.0 → 20 m); that is a labelled candidate, not game data. Three readings were rendered (`TerritoryLights.attenuation_mode`), same cameras, hand-set town rig:

| reading | meaning | Quicksand momodi / seating mean luma (before 0.161 / 0.173) | lights in range at the camera |
|---|---|---|---|
| `godot-decay` | Attenuation = Godot's inverse-power decay (what the dungeon path does) | 0.162 / 0.174 (lights invisible) | 15 / 15 |
| `normalised` | pow(1 - d/R, a) fitted to Godot's window at the half-power distance (R' = 0.40 R for a = 2, 0.28 R for a = 3) | 0.161 / 0.173 | 1 / 2 |
| `window` (**shipped default**) | decay 0 over R (constant energy, Godot's smooth edge) | 0.303 / 0.311 | 15 / 15 |

Why `window`: the data says the Quicksand's own ambient is about zero (AMB L0 = 0.013 / 0.008 / 0.003, sky visibility 0, all keyframes) and the indoor ENVB gives the same sun record as outdoors, which the building blocks; the 68 lights are the only interior light source in the data, so the reading under which they carry the room is the only one that does not leave it at the hand-set ambient. That is an argument from plausibility, not a measurement against the game, and the game may also be applying exposure adaptation (ENVB timeline kind 9, adapted luminance 1..3, not decoded) that makes the inverse-power reading look lit. Switching is one constant.

### Environment (sun) from data, ambient not

- Applied: sun **energy** of the Ul'dah town from `config/towns/daylight.json` (the ENVB noon record recovered by `town_daylight.py`, owner/weather 1, keys 36000 and 50400 s identical, colour 255/249/242, intensity 1.4) instead of the hand-set 0.94: `Main.gd` town block, one line, `TerritoryLights.apply_environment(town_environment, preview_light, path, "uldah", false)`, only when the town is a `TerritoryTown`. The colour is not applied in the client: `preview_light` is shared with the other pages and nothing resets it (the difference to white is 2–5 %). Weather: owner ids of the indoor ENVB are 1, 2, 3, 4, 7, 15, 101; that they are `Weather` row ids (1 clear skies) is inferred, `WeatherRate` of 130 was not read.
- Plaza (must not get worse): mean luma 0.312 → 0.321, near-white 0.000 → 0.000, near-black 0.000 → 0.000.
- Not applied: **ambient**. The ENVB sun/ambient record carries `ambient_light_scale` and saturation only; colour comes from the AMB SH probes, two per town. w1t1's outdoor probe (evl3854344, sky visibility 0.181) has L0 = 0.215 / 0.179 / 0.138 at noon, slot 1; the Quicksand probe is 0.013 / 0.008 / 0.003. How L0 maps to a Godot ambient (Y00 = 0.282 normalisation, convolution, scale) is unverified (`NativeEnvironment.configure` uses one candidate for the dungeon), so the hand-set `bcc5cf` x 0.42 stays. The sun direction (hand-set) is not in the record. Fog is unchanged.

### Evidence (same cameras, before = `TerritoryLightCheck.gd <bg> off hand`, after = `on hand` / `on data`)

| frame | before luma (black / white fraction) | lights | lights + sun energy from data | lights in range / drawn |
|---|---|---|---|---|
| w1t1 Quicksand counter (`momodi`) | 0.161 (0 / 0) | 0.303 (0 / 0) | 0.304 | 15 / 8 omni + 7 spot |
| w1t1 Quicksand seating (`seating`, as posed-doze-side-a) | 0.173 (0 / 0.002) | 0.311 (0 / 0.011) | 0.313 | 15 / 8 + 7 |
| w1t1 outdoor (`plaza`, gate house roof, no volume) | 0.312 (0 / 0) | 0.312 (0 / 0) | 0.321 (0 / 0) | 0 / 0 |
| w1t2 interior1 (volume 33, 82 lights) | 0.215 | 0.384 | – | 11 / 4 + 7 |
| w1t2 interior0 (volume 21, 134 lights) | 0.192 | 0.192 | – | 0 (focus out of the volume's lights' range; unchanged) |
| w1f1 gate | 0.369 (0 / 0.008) | 0.369 | – | 0 / 0 |
| f1r1 near / floor (NativeEnvironment, TerritoryLights not attached) | 0.082 / 0.120 | identical: largest pixel difference 1 level (near: 4 pixels up to 10) | – | – |

Frame time (average of 90 still frames per run, one run each, not repeated; `tasklist` saw only this run's own two Godot entries, so probably no overlap, but this is a single sample and not judged): w1t1 momodi camera 9.64 ms → 10.58 ms with the lights (+0.9 ms, 15 lights, no extra draw calls: 8,400 both); with the sun change 10.98 ms. w1t2 5.1 → 5.5, w1f1 3.12 → 3.24, f1r1 3.81 → 3.92. The `godot-decay` and `normalised` runs measured 10.27 and 10.26 ms.

The cameras are native coordinates in `TerritoryLightCheck.gd` (`views`): counter (24.5, 9.3, -94) looking at (21.07, 8.2, -79); seating (27.5, 9.2, -103) at the dozing NPC (22.3, 8.2, -108.8), close to but not the exact client camera of `posed-doze-side-a.png` (that one is not recorded). w1t2 views are generated from the volumes with the most lights and are not curated; the w1f1 interior views of an earlier attempt were unrepresentative and were dropped, so w1f1 has only the gate frame (outdoors, no lights drawn).

### Time of day (2026-12-05)

Rendered engineering checks in standalone windows (`tests/client/DayNightCheck.gd`, `WorldClockCheck.gd` data-level, `WorldClockTownWiring.gd` client path with a real TerritoryTown). Not the game client under human play; no parity claim. Frames and sheets: `evidence/territories/lighting/daynight/` (`sheet-w1t1-{plaza,street,aetheryte,quicksand}.png`, `sheet-w1f1-gate.png`, per-frame PNG + `w1t1-lampson.json`, `w1f1-lampson.json`).

**What makes a lamp time-dependent: the data says nothing does.** Verdict for w1t1: lamps are not switched by anything found; "always on" or "not determinable", never "on within hours X-Y".
- (a) LayLight instance and its layers. The instance carries only LightType, Attenuation, RangeRate, PointLightType, cone coefficient and degree, TexturePath, DiffuseColorHDRI (rgb + Intensity), FollowsDirectionalLight, SpecularEnabled, BGShadowEnabled, CharacterShadowEnabled, ShadowClipRange, plane rotation, MergeGroupID (all 955 w1t1 bg lights: identical key set). No hour, night or condition field. The 415 active exterior lights sit on layers `sgbg_w1t0_a0_lamp1/2/3/5/7` (shared-group lamp layers `SharedGroup_lmp1..`), `BG_012/013/010/003_Z/011/005_Z/004/009`, `LVD_townportal_01` (shard). Layer records have festivalId, festivalPhaseId, temporary, housing, bush, toolModeVisible, ps3Visible, versionMask, layerSetReferenceType, layerSets, obSetReferenced, obSetEnable: every lamp layer is `All`, festival 0, not temporary, no layer set, no object-set reference, version mask 0, ps3Visible true. Nothing conditional.
- (b) The lamp props. `sgbg_w1t0_a0_lamp1.sgb` (854 bytes, read raw via AssetBridge, cross-checked with the nj4h96 `scenes` JSON) holds one BgPart `w1t0_a0_lmp1.mdl` and one LayLight 2.24 m above it, layer festival 0; lamp7 has three BgParts and two lights. The SCN1 header slots at 0x20 and 0x24 point at `{8, 0}` records in lamp and door files alike, so they are not the evidence. Control: `sgbg_w1t0_a0_door4.sgb` (1,797 bytes, an animated door) additionally carries instance records of types 56 to 58 with their own blocks (0x228 to 0x3d0) and two sound paths (`wil_spot_w1t0_a0_door3_open/close.scd`); the lamp files have only instance types 1 (BG) and 3 (light) and no sound or timeline records. The block after the layer data in both lamp files (type 45, floats 1000.0, 1.0, 0.0, 150.0, 0.5, 1.0, then 43200.0) is byte-identical in door4, so it is a per-file default and not lamp hours (the possible link to the sun-orbit settings was not followed). Material: `w1t0_b0_lamp0_h.mtrl` (bg.shpk) carries the emissive constant `38a64362` = (4, 1.779, 0.387) (the constant `prepare_town_district.py` already reads as emission), identical in lmp1 to lmp6; the stone parts and `lmp1d` (a different mesh, 589 vertices, stone materials, 16 placements, no lamp glass) have 0. One material state per lamp, no "off" variant, no second mesh. Whether the shader scales that constant by a global time value is in compiled shaders and is not decoded (T06): not determinable.
- (c) ENVB kinds, owner 1 (fair) of `genv_w1t1.envb`; names from Physis (research-sources.md "ENVB timeline kinds"). Kind 0 GlobalLighting: `ambient_light_scale` 1.0 in every key; sun/moon swap at 05:57-06:01 and 17:57-18:03 (see below); `ambient_attenuation` 2.0 at 03:00 and 20:00, 1.0 at 05:00, 0.0 from 05:57 to 18:03 (the only decoded scalar with a night-on shape, and its meaning is unknown: Physis gives no doc; **candidate, not established**; and the indoor ENVB of the Quicksand carries the identical series, so a "scales every LayLight" reading would put the Quicksand's only light source out at noon). Kind 12 Starfield: non-zero 21:00-03:00, zero 05:00-18:00 (stars/moon, colour e5f2ff-like cool white, not lamp colours). Kind 2 Cloud: cloud ids 0 and 2 and two colours per key (dark at night, pale grey-blue by day, orange at 18:00). Kinds 1 (FakeSpecular), 8 (Wetness), 9 (ToneMapping, adapted luminance 2.0 flat and tonemap values by hour), 10, 11 (Effect): no lamp field. Raw frames of 1, 2, 8, 9, 11, 12 were dumped; none holds a lamp switch time or a point-light scale. Kinds 29-35 (object visibility, which would be the mechanism for switching placed objects) do not occur. Same owner-1 kind set (0, 1, 2, 6, 8, 9, 10, 12, 13) in w1t2 and w1f1, no kind 29-35 in any owner of the three.
- Verdict and choice: the data does not give lamp hours. Outdoor lights are therefore drawn at all hours (the data-neutral choice; `TerritoryLights.include_exterior = true`). The user's recollection (lamps lit at night, possibly by day) is compatible with that but is not shown by the data.

**Clock (`WorldClock.gd`).** One Eorzean day = 70 real minutes, 1 real second = 3600/175 Eorzean seconds (reference-derived, research-sources.md "Eorzea time and ENVB timeline kinds"); anchored to the Unix time, static state so a town and a field share it. Debug: F6 pause/resume, F7 / F8 hour -1 / +1 (a label shows the time for 3 s), `--hour=H` user argument or `REIMAGINED_HOUR` sets and pauses; `WorldClock.set_hour(h, pause)` for checks. Hooks (smallest possible): `Main.gd` town block, one line `WorldClock.attach_town(town, town_environment, preview_light, project_root)` after `apply_environment` (the clock follows `town.current()`, so w1t1 and w1t2 each use their own data and their own TerritoryLights node), and one line in the bound-territory path after `field_lights` is attached (`key == "world"`: `WorldClock.attach(scene_map, ...)` for w1f1). The clock owns the shared sun and `town_environment` only while its host is visible; hidden or freed, it restores the sun colour, ambient colour/energy and sky colours (hand-set base values are kept in metadata so a re-bind never captures a modified value) and re-takes over when shown again. Verified in `WorldClockTownWiring.gd` (bg w1t1 resolved, TerritoryLights found, night ambient (0.028, 0.026, 0.030), noon 0.737/0.773/0.812 equal to the hand-set value, restore after hide, re-take after show) and `WorldClockCheck.gd` (noon = ENVB noon key for w1t1, w1t2, w1f1; wrap over midnight; restore on exit_tree).

**Data (`config/towns/daynight.json`, `tools/territory/export_daynight.py w1t1 w1t2 w1f1`).** From the LVB's single global ENVB (as `town_daylight.py`; raw files cached under `<bg>/lighting/raw/{lvb,genv}-<bg>/`): kind 0 (sun and moon colour + intensity, ambient scale, saturation, attenuation), kind 13 fog colour, kind 2 cloud colours (decoded in the tool), kind 12 starfield raw, and the L0 keyframes (slot 1) of the AMB probe of the EnvLocation with the highest sky visibility (w1t1 evl3854344 0.181, w1t2 evl3870129 0.177, w1f1 evl3950643 0.486). Owners present: 1, 2, 3, 4, 7, 15 (+101 in w1t1); only owner 1 (clear, inferred) is exported. `export_lights.py` was not changed and not rerun.

**What drives what (candidates marked).**
| Output | Source | Status |
|---|---|---|
| directional light colour and energy | radiance = sun colour x intensity + moon colour x intensity from kind 0 (colour bytes as the engine decodes `light_color`, same convention as the noon record); energy = largest channel | data; noon = 1.4 x (255,249,242) (w1t*) / (255,243,229) (w1f1); night = 0.4 x (178,218,255) |
| ambient colour | hand-set `bcc5cf` x 0.42 times AMB L0(t) / L0(12:00) per channel, times ambient_light_scale | **candidate** (absolute AMB normalisation stays unverified; noon unchanged by construction); `ambient_follows_probe` switch; night ratio 0.03-0.08 |
| fog colour and energy | kind 13 | data; distance and density stay as `configure_town_fog` sets them |
| sky dome (procedural, hand-set colours) | x luminance(Cloud diffuse colour(t)) / its noon value (0.05 at 00:00) | **candidate**; `sky_follows_clock`; the env set names no sky texture per time (Cloud ids 0 and 2 only; the ENVB strings are weather avfx paths), so the dome stays the town sky, only darkened |
| interpolation | linear between keys, wrapping 20:00 to 03:00 | **candidate** (`town_daylight.py` refuses to interpolate unequal keys; the game's own blend is not documented) |
| unchanged | sun and moon direction (not in the data; the hand-set direction serves both, shadows keep it), ambient_attenuation, saturation, extra ambient, cloud ids/intensities, FakeSpecular, Wetness, ToneMapping, ColorFilter, Effect, Starfield (no stars drawn), weather other than owner 1 | gaps |

At 06:00 and 18:00 the keys sit on the sun/moon swap (sun 0.1 + moon 0.1, radiance 0.2 against 0.4 at midnight and 1.4 at noon), so those two hours are darker than midnight in the data; not tuned.

**Lamps in the client.** Exterior lights (outside every EnvSet volume) are candidates when the focus is outdoors; interior lights only when the focus shares their volume (a focus in a volume admits that volume's lights only, so street lamps never take Quicksand slots; the Quicksand frame at noon is 0.303, as before). Curve: the shipped `window` reading (constant energy over the candidate radius) is used for exterior lights too, unchanged; it is the same labelled candidate. Pool 8 omni + 8 spot, ranking by distance/contribution as before. Measured (focus = camera + 4 m): plaza view 13 street lights in range, 7 omni + 6 spot drawn, 0 not drawn; lamp-pole street 13 in range, 5 + 8 drawn, 0 not drawn; w1f1 gate 1 in range, 1 drawn; Quicksand 15 in range, 8 + 7 drawn. Registered in w1t1: 415 exterior lights of 797 active (all loaded cells: 764 candidates of 968 in the plaza run, both kinds). The lit look of the lamp prop (emissive glass) is not rendered: `TerritoryStream.gd` removes `emissiveTexture` and the constant is not applied; recorded as a gap (T06), not edited here.

**Evidence (same cameras at 06:00 / 12:00 / 18:00 / 00:00, standalone window, lamps on; mean luma, near-black, near-white fractions).**
| location | 06 | 12 | 18 | 00 |
|---|---|---|---|---|
| w1t1 aetheryte hall (inside a volume, 10 interior lights in range) | 0.314 | 0.699 (white 0.236) | 0.586 | 0.608 |
| w1t1 open plaza (-69.9, 5.7, -117.4) | 0.347 (black 0.21) | 0.531 | 0.369 | 0.378 |
| w1t1 lamp-pole street (67.4, 5.7, -124.7) | 0.219 (black 0.34) | 0.389 | 0.207 | 0.210 |
| w1t1 Quicksand counter | 0.235 | 0.303 | 0.230 | 0.230 |
| w1f1 gate | 0.324 | 0.483 | 0.285 | 0.292 |
What it looks like (viewed): no black night anywhere, no blown-out noon (the aetheryte hall at noon has 24 % near-white pixels from sunlit surfaces; the other noon frames have under 8 %). Night is blue-moonlit with deep shadow behind walls (near-black 20-35 % of the street frames), lamps give orange pools on the cobbles and facing walls; the 06:00 and 18:00 frames are as dark as midnight in the plaza and street because of the swap keys. The Quicksand stays lit at night (0.230, the 15 interior lights; 0.303 at noon equals the earlier noon frame). The aetheryte hall is lit by its interior lights at all hours, so its night frame is brighter than the open plaza's; that follows from the `window` reading. Problems seen plainly: (1) lamp glass and lamp poles do not glow (emissive gap), so lit surfaces have no visible source; (2) the moon shadow keeps the sun's direction and the sky has no stars or moon; (3) lights pass through walls (no shadows), e.g. orange fill on the plaza wall faces; (4) the aetheryte-hall view is not "plaza near the aetheryte" in the open: the only Aetheryte instance in w1t1 (LVD_aetheryte_01, -144.5, -1.35, -169.7) stands in the hall, which the volume convention puts inside an EnvSet cuboid (see "Export"); w1t2 was not rendered (data checked, wiring identical).

### Time of day, second pass (2026-12-05: dawn/dusk, sun path, emission, sky, all packs)

Rendered engineering checks (`tests/client/DayNightCheck.gd`, `BgEmissionEngineProbe.gd`), not human play, no parity claim. Evidence: `evidence/territories/lighting/daynight/` (`sheet-*.png`, `strip-w1t1-street-24h.png`, `*-strip*.json`, `export-report.json`), `evidence/territories/lighting/emission-probe.json`, `emissive-materials.json`.

**1. What carries dawn and dusk (w1t1 global ENVB, owner 1, 13 kind-0 keys; times are Eorzean).** Every field of every key; confidence in the last column.

| time | sun rgb x intensity | moon rgb x intensity | ambient scale / saturation / attenuation | extra ambient (rgb, weight), params | confidence |
|---|---|---|---|---|---|
| 03:00 | 0,0,0 x 0.1 | 178,218,255 x 0.4 | 1.0 / 0.7 / 2.0 | 0,0,0 w 0.5; 20, 0.05 | colours, intensities: high (verified as colours by cross-file template); attenuation: value read, meaning unknown |
| 05:00 | 0,0,0 x 0.1 | 153,193,255 x 0.4 | 1.0 / 0.7 / 1.0 | same | same |
| 05:57 | 0,0,0 x 0.1 | 178,218,255 x 0.4 | 1.0 / 0.7 / 0.0 | same | hand-over starts |
| 06:00 | 178,218,255 x 0.1 | 178,218,255 x 0.1 | 1.0 / 0.7 / 0.0 | same | the notch key (sun = moon colour and intensity) |
| 06:01 | 255,201,178 x 1.4 | 0,0,0 x 1.0 | same | same | sun on |
| 08:00 / 10:00-14:00 / 16:00 | 255,244,229 / 255,249,242 / 255,228,204 x 1.4 | 0 | same | same | high |
| 17:57 | 255,210,178 x 1.2 | 0 | same | same | high |
| 18:00 | 178,218,255 x 0.1 | 178,218,255 x 0.1 | same | same | notch key |
| 18:03 | 0,0,0 x 0.1 | 178,218,255 x 0.4 | same | same | moon on |
| 20:00 | 0,0,0 x 0.1 | 178,218,255 x 0.4 | 1.0 / 0.7 / 2.0 | same | wraps to 03:00 |

- Ambient scale (1.0), saturation (0.7), extra ambient (black, weight 0.5) and parameters (20, 0.05) are flat over 24 h in w1t1: **none carries twilight**. The notch is only the keys 05:57-06:01 and 17:57-18:03 (6 Eorzean minutes, about 17 real seconds); at 06:01 the sun is 1.4 warm and at 17:57 1.2 orange. The earlier "dawn is as dark as midnight" came from the four-hour sheets sampling exactly the notch key.
- Terms with 06:00/18:00 values: AMB L0 (luma-weighted, w1t1 probe evl3854344) 0.043 at 06:00, 0.036 at 08:00, 0.150 at 10:00, 0.184 at 12:00, 0.123 at 17:00, 0.018 at 18:00, 0.005 at night. **Hypothesis "AMB ambient carries dawn/dusk": rejected**; it is lowest at the hand-over (and w1t1's probe stays at 16 % of noon until 08:00 while another probe, w1t2 evl3870129, is 0.131 at 07:00). L1/L0 is about 0.9 for all hours and probes, with the same axis (component 1 negative) and no x/z component: the probe is a fixed sky-above gradient, not a sun direction (evl3854344, evl3950643, evl3870129 checked, `AMB L1` table in this doc's evidence). Kind 2 Cloud diffuse colour is (191,162,153) at 06:00, (181,187,191) at 07:00, (178,116,89) at 18:00, (12,34,51) at 19:00; fog colour (98,125,140) at 06:00, (68,73,76) at 18:00: the sky colours, not the ground lighting, carry the coloured dusk.
- **Kind 9 ToneMapping hypothesis ("exposure raises night/twilight"): not supported.** Across 45 ENVBs the outdoor template is identical (30 packs): `adapted_luminance_w` 0.18 (night) / 0.30 (06:00, 18:00) / 0.40 (day); x = 1.0; y 5/4/3 in most files but 4/3/5 in f1f2 (not a consistent shape); tonemap_y 0.95; tonemap_x 1.0 at night and 0.7 (0.5 in a2f1, l1f1) by day. Dungeons/indoor files have one key (f1r1 w 0.18, tonemap_x 0.2; f1d2 w 0.18, tonemap_x 0.1; f1d1 w 0.20, tonemap_x 0.8), so tonemap_x does not follow how dark the scene is. If `w` is a target-grey key the frame would be darker at night (0.45 : 0.75 : 1), the opposite of the hypothesis. Applied as a candidate only on request (`WorldClock.exposure_follows_kind9`, off): the street luma then falls to 0.135 at midnight (0.207 without).
- `ambient_attenuation`: 2.0 at night (1.5 in d2f1), 1.0 at 05:00, 0 by day in the outdoor template; 5.0 (f1d1), 1.0 (f1r1), 10.0/6.0 at night (f1e5) in single-key or indoor files whose sun intensity is 0. It is large where the directional light is absent: candidate meaning "ambient shaping when no sun", not applied.
- Cross-file template: 30 of 45 packs have owner 1 with the identical 13 keys (sun 1.4, saturation 0.7, same hand-over keys; ambient scale 1.0, 0.8 in a2f1/d2f1); 14 have owner 2 only (indoor/dungeon, one key), one has owner 29 (`export-report.json`).
- Decoded this pass: kind 12 Starfield fields a, b, c, unk5, unk7, procedural are floats (the first export read a, b, c as u32): a 2.5, b 5.0, c 1.7 / 0.7 / 1.0 by hour, procedural 2.5, moon colour (229,242,255) alpha 255 at night and (204,224,255) alpha 0 from 05:00 to 18:00. Kind 2 Cloud: ids 0 and 2, intensities 0.9 / 1.0, diffuse and ambient colours (ambient differs from diffuse at 17:00 and 18:00 only).

**What is applied (WorldClock.gd).** Data: sun/moon radiance per key (unchanged), kind 13 fog colour, Cloud diffuse colour ratio to noon as horizon tint, Cloud luminance as sky factor. Candidates: ambient = hand-set x AMB L0 ratio (unchanged). Project choices (labelled): east-west arc, `SUN_MIN_ELEVATION` 6 degrees, noon elevation = the host's hand-set pitch (35), yaw +-90 degrees about the hand-set azimuth; one light that flips to the other body at the 06:00/18:00 keys (energy there is the data's own minimum 0.2); `handover_blend_seconds` (0 = data exactly, default) and `exposure_follows_kind9` (off). The shared light's rotation, colour and energy and the environment's exposure are restored on release.

**Mean luma per Eorzean hour, w1t1 street camera (24 frames, `strip-w1t1-street-24h.png`)**

| hour | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| shipped (data-exact hand-over, sun path) | .207 | .208 | .202 | .206 | .206 | .200 | .226 | .313 | .365 | .389 | .412 | .393 | .389 | .389 | .377 | .379 | .365 | .304 | .214 | .232 | .250 | .252 | .230 | .217 |
| fixed direction (before) | .200 | .210 | .210 | .210 | .209 | .210 | .219 | .269 | .272 | .295 | .366 | .377 | .389 | .392 | .393 | .386 | .370 | .326 | .207 | .211 | .210 | .210 | .210 | .210 |
| blend 30 min | .199 | .208 | .202 | .206 | .206 | .200 | .271 | .313 | .365 | .389 | .412 | .393 | .389 | .389 | .377 | .379 | .365 | .304 | .257 | .232 | .250 | .252 | .230 | .217 |
| kind 9 exposure candidate | .135 | .138 | .134 | .136 | .136 | .154 | .192 | .292 | .365 | .389 | .412 | .393 | .389 | .389 | .377 | .379 | .365 | .283 | .184 | .178 | .162 | .164 | .152 | .143 |

Per minute (`w1t1-strip-minutes.json`): 05:50 .171, 05:55 .208, 05:57 .208, 06:00 .226, 06:01 .283, 06:10 .287, 06:30 .298; 17:30 .250, 17:50 .221, 17:57 .211, 18:00 .214, 18:03 .229, 18:30 .231. **Reported as data:** a small notch remains at 18:00 (0.214 between 0.304 at 17:00 and 0.232 at 19:00) and 06:00 is a step; the 06:00-06:01 jump (0.226 to 0.283) is the data's sun-on key. Noon is unchanged (0.389). The shadows now move (cobbles lit warm at 07:00-09:00 and 16:00-17:30, long shadows at 17:30) and midnight stays dark blue with lamp pools (0.207). Other cameras (hours 6 / 6:30 / 12 / 17:30 / 18 / 0, `w1t1-v2*.json`): plaza .304/.365/.531/.376/.347/.378; Quicksand .234/.234/.304/.256/.229/.230; aetheryte hall .258/.535/.716/.569/.551/.608 (hall is lit by interior lights at all hours); w1f1 gate .319/.425/.483/.293/.279/.292; w1t2 arrival .140/.174/.241/.153/.130/.113 and s1t1 arrival .245/.343/.291/.185/.126/.015 (both cameras are wall close-ups, not curated, only the trend is usable; s1t1 has no TerritoryLights attached).

**2. Sun path.** Not in the data: no directional LayLight in any of the 45 sidecars (types are point, spot, line, plane only); AMB L1 is time-constant in direction (above); the LVB (and the SGB lamp/door files) carry one `SCN1` block of six floats then a time value. Same struct in all 45 LVBs: first float 1000-8000 (far distance), 1.0, 0 or 20, 150-1000, 0.5-2.0, 0.1-1.0 (w1t1: 2000, 1, 20, 300, 0.5, 1.0), then a time in seconds: 43200 in 41 of 45; 68400 (a2f1), 75600 (w1d5), 25200 (w1fa), 0 (r1fa). a2f1 is an open field with a full 13-key cycle, so this is not a "fixed time" setting; no on/off hour pair exists. Meaning not established; it is not a sun path and does not settle the lamp question (still: lamps on at all hours). `ENVB` kind 6 Wind has azimuth-named fields but they are wind. So the arc is the labelled project choice above.

**3. Emissive (NativeBgMaterial.gd, no TerritoryStream change needed).** `bg-materials.json` already carries all constants, including `38a64362` (cbuffer offset 208 = cb0[13].xyz); no sidecar rewrite. The material adapter reads it: `EMISSION = colour x sqrt(constant)` (the native shader adds colour^2 x constant as linear emission and writes it sqrt-encoded; Godot compatibility writes EMISSION straight to the framebuffer, probe `emission-probe.json`: EMISSION 0.05 / 0.25 / 0.5 / 1.0 reads 0.027 / 0.247 / 0.502 / 1.0, values above 1 clip at 1, no tonemap). Evidence limits, from the installed DXBC (`evidence/territories/bg-variants/shpk/`): the constant goes through the vertex shader (vs 162/164/166: lerp with an instance colour by an instance weight, gated by "sum > 0") to the pixel shader's v6; the layered pixel shaders (1815-1818, 1833-1836, 1847-1850, 1859-1862) multiply the colour by v6.xyz and v6.w, while the default single-layer pixel shader (1813, what the lamp glass uses) was not seen reading v6.xyz; v6.w is a per-instance value a static scene does not have. So the reading "colour x constant" is the earlier pipeline's (`prepare_town_district.py` emissive) and **a candidate**, not a DXBC-proven rule. The specular map alpha, which gates the native default variant's own glow term, is 255 everywhere in the exported PNGs (DXT1 has no alpha), so it cannot gate.
- Result: with every constant applied, stone fences (w1f1 `mtst1a`, layered paint + height) and wall trims glow like lamps (`sheet-emission-w1f1.png`, right column). Project choice, labelled: layered-mode materials (key b616dc5a = 1df2985c or 941820be) are **not** emissive by default (`NativeBgMaterial.emission_layered`); single-layer materials (lamp glass, lanterns, lights, aetheryte crystal) are.
- Materials with a non-zero constant, per pack (`emissive-materials.json`; "applied" = single-layer, "layered" = counted, not applied): w1t1 5 / 1, w1t2 5 / 0, w1f1 5 / 8, f1r1 12 / 11, a2f1 17 / 2, d2f1 7 / 4, f1d1 3 / 2, f1d2 6 / 1, f1e4 1 / 2, f1e5 1 / 1, f1f1 9 / 7, f1f2 12 / 11, f1f3 4 / 2, f1f4 7 / 10, f1t1 2 / 5, f1t2 11 / 5, l1e1 9 / 5, l1f1 38 / 36, r1e2 0 / 4, r1f1 18 / 24, r1fa 3 / 1, r2e4 6 / 0, r2f1 23 / 17, r2t1 11 / 4, r2t2 11 / 4, s1d1 2 / 10, s1d2 6 / 15, s1e4 1 / 1, s1f1 6 / 4, s1f2 11 / 11, s1f3 35 / 15, s1f4 5 / 21, s1f5 9 / 7, s1fa 3 / 1, s1t1 1 / 9, s1t2 1 / 9, w1d1 1 / 0, w1d5 20 / 4, w1e4 1 / 0, w1e6 2 / 0, w1f2 7 / 4, w1f3 11 / 9, w1f4 10 / 4, w1f5 6 / 5, w1fa 0 / 0.
- Frames (hour 00, emission off / on / layered): `sheet-emission-w1t1.png` (lamp: the lamp glass gains an orange glow, the pole and the metal do not; window `ia1_lit1` and the aetheryte hall: no visible change), `sheet-emission-w1f1.png` (gate lantern glass lights; fence stays dark in "on", glows in "layered"; the tower window view `win01a` is layered, no change). Single-pixel measures: lamp frame 113 px changed, window 5,108, anvil 41. Honest limits: the window, anvil and crystal cameras were not curated and show little; no bloom, so a glowing lamp is a muted orange patch.

**4. Sky.** Per-hour sky colours exist only as Cloud diffuse/ambient colours and fog colour; no sky texture, star texture or cloud texture is named by any ENVB (strings are weather avfx paths: `we_fog/rain/snow/...`), and the Cloud ids 0 and 2 are indices into a table not found. Index checks (nj4h96, read-only): `%star%`, `%moon%`, `%sky%` give bg-specific models/vfx of other territories (e.g. `bg/ex1/.../star002bu.atex`, `d2a0_ac_sky01`), nothing linked to the global ENVB or the w1/s1 world; `bgcommon/nature/%` (393 rows) holds `vfx/eff/we_*.avfx` weather effects, among them `we_star01f_y.avfx`, and `vfx/texture/{as_sky1_o,as_sky2_o,sky_012_o,sky_013_o}.atex`; `bgcommon/env/%` (3,072 rows) holds global/local/obset ENVB and `*_start.envb` files. None of them is referenced by any ENVB or LVB of the served packs (the ENVB strings are only the `we_fog/rain/snow/bolt/wind/sand/mete/aetr/hina` avfx of weather sections), so a link from a territory or hour to `we_star01f_y.avfx` or the sky textures is unverified: candidates recorded, not used. Applied: horizon and ground-horizon colours x Cloud diffuse ratio to noon per channel (orange at 17:00-18:00 (1.03, .65, .47), dark blue from 19:00), top and ground x Cloud luminance. **Stars: gap recorded, none drawn**; the Starfield record (a 2.5, b 5.0, c 1.7-0.7, moon alpha 255 at night) is exported for a later decode.

**5. Export for every served pack.** `tools/territory/export_lights.py` (41 packs run in this pass, 4 existed) and `export_daynight.py --served` (45 packs, `export-report.json`, no failure; owner choice recorded per pack). Lights / volumes / parsed global ENVB per pack are in `evidence/territories/lighting/daynight/export-report.json` and the per-pack `lighting/lights.json` stats. Owner rule: owner 1 when it has a kind 0 timeline, else the lowest owner that has one (inferred weather id).

**Lights / EnvSet volumes per served pack** (`export_lights.py`; every global ENVB parsed, 45 of 45): a2f1 314/1, d2f1 573/31, f1d1 217/4, f1d2 320/5, f1e4 20/0, f1e5 57/0, f1f1 290/17, f1f2 378/21, f1f3 358/10, f1f4 416/42, f1r1 288/9, f1t1 264/7, f1t2 713/19, l1e1 157/2, l1f1 488/10, r1e2 10/0, r1f1 557/56, r1fa 42/0, r2e4 38/0, r2f1 269/21, r2t1 545/12, r2t2 859/10, s1d1 292/2, s1d2 95/10, s1e4 14/0, s1f1 255/4, s1f2 547/11, s1f3 812/6, s1f4 577/21, s1f5 166/3, s1fa 20/0, s1t1 856/54, s1t2 623/53, w1d1 207/0, w1d5 1,137/33, w1e4 16/0, w1e6 198/1, w1f1 494/28, w1f2 288/19, w1f3 479/27, w1f4 411/56, w1f5 128/4, w1fa 16/0, w1t1 968/36, w1t2 1,170/50 (lights/volumes).

### Gaps (kept open, WP06)

- The original light curve, radius and exposure: not in the data. `window` is a candidate; kinds 9/10 of the ENVB (adaptation, brightness/contrast 0.03) not applied.
- Outdoor ambient from AMB SH (normalisation unverified); sun direction; sun colour in the client (shared light).
- Day/night: lamps are on at all hours because the data has no lamp switch (see "Time of day": no field, layer condition, SGB record or ENVB kind found; `ambient_attenuation` is only a named candidate). 87 of the w1t1 BG_012 lights lie outside every volume and are treated as exterior lights.
- Lights bleed through walls and floors (no shadows); the volume rule limits it to the focus' volume only.
- Festival/temporary gating from shared-group parents, line and plane lights, matrix scale of lights, specular and character-shadow flags (specular follows the flag; character shadows unused).
- w1f1 and dungeon territories other than f1r1 are exported by the same script but the client does not attach them (w1f1 stream is created in Main.gd; not touched). The f1r1 sidecar exists for comparison with the dungeon path (288 lights, 87 interior; the dungeon path uses 16).
- No human playtest; no comparison with the original client.

### Packs built in this batch (generated from the evidence files; regenerated as packs finish)

Columns: base instances, terrain plates, models converted/total (all 0 failed), exits paired in the scene check and reached by the flood, Level gate (rows with a standable floor within 0.1 m of the gated types ENpc 8, BNpc 9, PopRange 40; the gate passes at 95 % with at least 20 rows), walkable area of the `final` rule, music ranges, spawns (groups / points / points with a floor under them), `build_scene` seconds (other work was running, so these are indicative), size of the folder under `state/conversion-cache/territories/<bg>` (outside Git). Packs share a bg with other territory ids; the first id is the one checked.

<!-- fourth-batch-table:start -->

| Territory | base inst. | plates | models | exits | Level gate | walkable area | music ranges | spawns (groups / points / floor) | build s | folder |
|---|---|---|---|---|---|---|---|---|---|---|
| 331 r1fa r1fa | 362 | 215 | 242/242 | 0 paired; 0/0 reached | insufficient rows (3) | 1,115 m2 (complete, 4,463 nodes) | 0 (base 0) | 5 / 8 / 8/8 | 129 | 7 MB |
| 1053 w1d5 w1d5 | 4,423 | 14 | 370/370 | 0 paired; 0/0 reached | insufficient rows (4) | 52,602 m2 (complete, 294,900 nodes) | 0 (base 0) | 58 / 112 / 108/112 | 174 | 28 MB |
| 205 f1e5 f1e5 | 484 | 4 | 49/49 | 0 paired; 0/0 reached | 96.67 % of 30 | 1,070 m2 (complete, 4,281 nodes) | 0 (base 0) | no reference | 19 | 2 MB |
| 351 l1e1 l1e1 | 1,512 | 0 | 197/197 | 0 paired; 0/0 reached | 98.07 % of 570 | 2,190 m2 (complete, 8,762 nodes) | 2 (base 2) | no reference | 44 | 10 MB |
| 198 s1e4 s1e4 | 70 | 0 | 53/53 | 0 paired; 0/0 reached | insufficient rows (17) | 142 m2 (complete, 567 nodes) | 0 (base 0) | no reference | 32 | 1 MB |
| 395 r1e2 r1e2 | 57 | 0 | 17/17 | 0 paired; 0/0 reached | insufficient rows (10) | 224 m2 (complete, 896 nodes) | 2 (base 2) | no reference | 8 | 0 MB |
| 204 f1e4 f1e4 | 161 | 0 | 39/39 | 0 paired; 0/0 reached | insufficient rows (6) | 172 m2 (complete, 687 nodes) | 0 (base 0) | no reference | 24 | 1 MB |
| 418 r2t1 r2t1 | 3,194 | 12 | 502/502 | 5 paired; 5/5 reached | 98.24 % of 397 | 36,926 m2 (complete, 153,220 nodes) | 1 (base 1) | no reference | 227 | 24 MB |
| 419 r2t2 r2t2 | 3,939 | 13 | 531/531 | 6 paired; 6/6 reached | 95.71 % of 350 | 49,490 m2 (complete, 202,181 nodes) | 1 (base 1) | no reference | 198 | 24 MB |
| 433 r2e4 r2e4 | 124 | 0 | 35/35 | 0 paired; 0/0 reached | 100.0 % of 50 | 412 m2 (complete, 1,654 nodes) | 0 (base 0) | no reference | 20 | 1 MB |
| 397 r2f1 r2f1 | 5,844 | 207 | 852/852 | 4 paired; 3/4 reached (not from every start) | 95.04 % of 705 | 1,788,044 m2 (complete, 9,312,335 nodes) | 10 (base 10) | no reference | 1206 | 106 MB |
| 401 a2f1 a2f1 | 6,181 | 187 | 518/518 | 3 paired; 3/3 reached (not from every start) | 89.46 % of 541 | 1,334,734 m2 (complete, 5,998,512 nodes) | 33 (base 33) | no reference | 1118 | 74 MB |
| 398 d2f1 d2f1 | 6,079 | 408 | 930/930 | 2 paired; 2/2 reached | 94.52 % of 693 | 1,498,156 m2 (complete, 7,190,818 nodes) | 23 (base 23) | no reference | 1369 | 79 MB |
| 400 d2f3 d2f3 | 7,385 | 195 | 749/749 | 0 paired; 0/0 reached | 83.21 % of 679 | 737,816 m2 (complete, 4,335,408 nodes) | 18 (base 18) | no reference | 2310 | 80 MB |
| 428 r2e3 r2e3 | 74 | 0 | 47/47 | 0 paired; 0/0 reached | insufficient rows (11) | 156 m2 (complete, 624 nodes) | 0 (base 0) | no reference | 23 | 0 MB |
| 478 d2t1 d2t1 | 4,871 | 30 | 766/766 | 2 paired; 1/2 reached (not from every start) | 97.26 % of 146 | 38,415 m2 (complete, 155,658 nodes) | 0 (base 0) | no reference | 514 | 21 MB |
| 399 d2f2 d2f2 | 8,568 | 207 | 775/775 | 4 paired; 4/4 reached (not from every start) | 95.98 % of 398 | 1,366,241 m2 (complete, 6,548,949 nodes) | 1 (base 1) | no reference | 1489 | 84 MB |
| 463 d2e3 d2e3 | 507 | 7 | 89/89 | 0 paired; 0/0 reached | 96.0 % of 25 | 2,296 m2 (complete, 9,196 nodes) | 0 (base 0) | no reference | 50 | 2 MB |
| 402 a2f2 a2f2 | 9,876 | 171 | 683/683 | 0 paired; 0/0 reached | 94.17 % of 223 | 1,110,036 m2 (complete, 5,700,586 nodes) | 20 (base 20) | no reference | 821 | 88 MB |
| 180 s1f6 s1f6 | 7,024 | 432 | 967/967 | 2 paired; 2/2 reached | 93.54 % of 480 | 2,952,745 m2 (complete, 18,152,652 nodes) | 4 (base 4) | 95 / 365 / 360/365 | 697 | 89 MB |
| 636 l1e3 l1e3 | 136 | 3 | 30/30 | 0 paired; 0/0 reached | insufficient rows (7) | 793 m2 (complete, 3,171 nodes) | 0 (base 0) | no reference | 24 | 1 MB |
| 1042 r1d1 r1d1 | 5,166 | 58 | 557/557 | 0 paired; 0/0 reached | insufficient rows (0) | 754,970 m2 (complete, 3,071,749 nodes) | 0 (base 0) | 14 / 74 / 67/74 | 295 | 26 MB |
| 1043 w1d4 w1d4 | 3,574 | 134 | 320/320 | 0 paired; 0/0 reached | insufficient rows (0) | 56,691 m2 (complete, 228,612 nodes) | 0 (base 0) | 64 / 180 / 169/180 | 158 | 25 MB |
| 136 s1h1 s1h1 | 5,195 | 36 | 182/182 | 2 paired; 2/2 reached (not from every start) | insufficient rows (10) | 178,258 m2 (complete, 722,309 nodes) | 262 (base 0) | no reference | 109 | 153 MB |
| 177 s1ti s1ti | 83 | 2 | 54/54 | 0 paired; 0/0 reached | insufficient rows (2) | 138 m2 (complete, 552 nodes) | 0 (base 0) | no reference | 35 | 1 MB |
| 178 w1ti w1ti | 47 | 4 | 40/40 | 0 paired; 0/0 reached | insufficient rows (3) | 139 m2 (complete, 557 nodes) | 0 (base 0) | no reference | 18 | 1 MB |
| 179 f1ti f1ti | 54 | 4 | 43/43 | 0 paired; 0/0 reached | insufficient rows (2) | 124 m2 (complete, 495 nodes) | 0 (base 0) | no reference | 23 | 1 MB |

Notes to the table (engineering checks only; nothing here was seen or walked in the client):

- Order: the six first packs, 204 f1e4 (first 20 of a route), the Heavensward set, then the dropped duties from `chain.json` and the inns. Every pack ran `build_scene`, `check_scene`, `bake_height_normals` (now called at the end of `build_scene.py`), `bake_collision`, the three-variant flood, `build_music` and `build_spawns`; the Godot cell bake (`TerritoryStreamCheck.gd --bake`) ran headless.
- Heavensward layouts (r2*, a2*, d2*) parsed without errors on all 12 packs (LGB, PCB tile and mesh, materials; 0 conversion failures). That is a parse result only: the Level-gate misses of 400 (83.21 %) and 401 (89.46 %) are unclassified, so no statement is made that the layouts are free of problems. Notes: some `bg.shpk` surfaces have no map0 (recorded as `bg.shpk-no-map0` in the scene evidence) and the layers contain a ClickableRange marker type that is counted but not used.
- 180 s1f6 hit the 12,000,000-node cap (2,695,087 m2 lower bound). It was rerun with `flood_bound.py` (Map extent [-1024, 1024] both axes, only 264 of 660,058 triangles outside) and `--max-nodes 24000000`: 18,152,652 nodes, 2,952,745 m2, complete, exits 2/2, Level gate unchanged at 93.54 %. The extent did not shorten the flood; the field is simply larger than 12 M nodes (water-only share 8.9 %). `final-require-0x2000` gives the same area; ledge blocking 100,460 m2.
- Level gate "insufficient rows" means fewer than 20 gated rows, no percentage is claimed. 1042 and 1043 show 0 rows (cause not investigated). Packs below 95 %: 401 a2f1 89.46 %, 400 d2f3 83.21 %, 180 s1f6 93.54 %, 402 a2f2 94.17 %, 398 d2f1 94.52 %. Misses are not classified yet (same hovering-marker class as the ARR fields is likely, not verified).
- Exits: 0 paired for 400 d2f3 and 402 a2f2 means the scene check found no ExitRange with a destination PopRange in the layers read; not investigated whether their exits sit in a layer this pipeline does not process. Unreached exits (strict trigger test, `nearestReachableToCentreM`): 478 d2t1 exit 5865672 (to 399, trigger centre (62.66, 205, 161.76)) 21.56 m; the `--diagnose` variants show `diag-ignore-0x400` reaches 2/2 (157,635 nodes), while no-closed-door-sgb, no-analytic-bgparts and no-collisionbox stay 1/2, so a material-0x400 surface blocks the way to it (meaning of the bit not decided; the `final` rule is unchanged). 397 r2f1 exit 5866048 (to 399) 18.52 m, cause not investigated (the flood is 7+ min per variant, `--diagnose` not run). Starts not reaching every exit (`mainGroupPass` false): 397, 401, 399, 478, 136; pockets: 401 1, 399 2, 1042 2, 136 none (see `startGroups` and `isolatedPockets` in each collision.json).
- 400 d2f3 and 402 a2f2: the layers hold 0 ExitRange markers (`markers.json` counts exits 0; 89 and 41 eventRanges exist). That is zero markers, not a failed pairing; whether their exits are another marker type is not investigated.
- 1042 r1d1: 754,970 m2 for a duty is out of line with 1043 and 1053 (about 55k); `startSource` PopRange, 2 isolated pockets, 0 ExitRange markers, no Level rows. Anomaly, cause not investigated (the flood may have run onto backdrop terrain).
- Area support (land versus water-only 0.5 m cells): 180 s1f6 land 2,689,368 / water-only 263,378 m2; 397 1,784,385 / 3,660; 401 1,160,951 / 173,783; 399 1,109,962 / 256,280; 402 1,062,099 / 47,937; 136 133,195 / 45,064; 400 707,357 / 30,459.
- Shared bgs: one scene serves several ids, so gates of 1047 (r1fa) and 1044, 1048, 1052 (w1d5) were run per id (`collision-<id>.json`, not in the table); 1046 and 139 are covered in the start-snapping section above. 136 s1h1 music ranges are all festival ranges.
- Not reached: `chain.json` uldahTerritoryOrder entries beyond this list (f1fa, o1fa, r1d3 and others) and the per-id spawn build for 1044, 1048, 1052 and 1047.

<!-- fourth-batch-table:end -->

### Coastal flood bound: 135 s1f2 and 138 s1f4 (defect 1, 2026-12-05)

Engineering checks of baked PCB data and the C# mover; nothing walked in a client.

**What the flood was walking on.** In both coastal fields the default (`Drop`) flood walks off cliffs onto flat collision at sea level, not onto separate sea floors. Measured from the packs (`collision.rcol`):
- 135: two LGB CollisionBox planes (`collisionbox-plane`, kind 3) of 2,880,000 m2 in total at y -0.6 (material 0x20700d), plus 415 water-flag terrain-tile triangles (0xb80d: 0x800 and 0x8000 set), about 1.0 M m2 of horizontal area of them at y -1..1. A third plane at y 150 (0x2011) is a ceiling.
- 138: planes at y -42.3 and -42.1 (0x20200d, 0x20300d; x -945..1055, z -726..1070 in several pieces) of 1.43 M and 0.80 M m2, terrain tile `tr3131` (water flags, 1.79 M m2 as 49 triangles, y -42.0) and deeper water-flag tiles at -130..-140. A ceiling plane sits at y 75.
- Thirteen of 138's PopRanges lie at y -42.1..-40.2, on this plane.

**Rule 1, depth below the nearest shoreline (not adopted, measured).** Wading depth per support surface (water-flag triangle or sea plane) = height of the nearest non-water standable surface in XZ (8 m raster, nearest-source propagation) minus the surface's height. Share of water/plane support area deeper than 0.5 / 1.8 / 5 / 20 m: 135: 7.3 % / 7.2 % / 6.4 % / 3.0 % of 2.89 M m2; 138: 38.4 % / 38.3 % / 37.6 % / 19 % of 6.41 M m2. A threshold at the character height (1.8 m) would remove about 0.2 M m2 in 135 and 2.45 M m2 in 138, leaving 2.7 M and 3.95 M m2 of flat water support that lies at the height of the nearest beach. The rule cannot bound a sea plane that sits at sea level (the depth is about 0 by construction), so it was not implemented. The median distance of that surface to the nearest land is 19 m (135, maximum 665 m) and 178 m (138, maximum 1,095 m).

**Rule 2, the playable rectangle of the Map sheet (adopted).** `tools/territory/flood_bound.py`: the Map row most of the territory's Level rows use gives the extent. Map columns by physical EXH layout: Column3 SizeFactor, Column8/Column9 OffsetX/OffsetY; the image is 2048 px, c = SizeFactor / 100, world in [-1024 / c - offset, 1024 / c - offset] on X and Z.
- Verified: for 11 territories (135, 138, 130, 131, 140, 128, 1039, 152, 418, 397, 155) no Level row lies outside the rectangle (0 of 8,500). For the offset sign it was checked on Map rows with non-zero offsets (51, 192-194, 198, 217; scale 100, 200, 400): with `-offset` 0 Level rows fall outside, with `+offset` 10/25/20/296/22 of them do. 397 uses scale 95 (extent +-1,078). All coastal rows used here have scale 100 and offset 0, so they only test the 1,024 half-width.
- Both coastal territories have extent x, z in [-1024, 1024]. Clipping removes (standable projected area of the whole pack, including the ceiling planes): 135 268,927 m2 (3.2 % of 8.45 M; 641 of 467,784 triangles removed or clipped), 138 3,311,156 m2 (23 % of 14.18 M; 3,769 of 472,009 triangles).
- Use: `check_collision.py <id> --extent --max-nodes 24000000`. The clipped pack (`collision/collision-extent.rcol`, every triangle clipped to the rectangle, material and source unchanged) is used for the flood only (`floodPack` in the variant); Level points and standability stay on the full pack. The original pack is untouched.

**Result (24,000,000 node cap, three variants, single thread):**

| | before (12 M cap) | after, `final` | land / water-only cells | exits, starts |
|---|---|---|---|---|
| 135 s1f2 | 2,091,091 m2, cap hit | 2,280,771 m2, 12,772,732 nodes, **complete**, 1,798 s | 378,547 m2 land, 1,902,224 m2 water only | 5/5, every start |
| 138 s1f4 | 2,752,942 m2, cap hit | 2,326,293 m2, 10,336,976 nodes, **complete**, 1,761 s | 317,339 m2 land, 2,008,954 m2 water only | 2/2; the main group (39 starts) reaches both; six other start groups (one of 5 starts, five single starts) reach no exit |

- Land / water-only: per 0.5 m flood cell, "land" = at least one node of the cell has a non-water floor triangle, "water only" = every node's floor is a water-flag (0x800/0x8000) triangle or an LGB CollisionBox plane. The walkable sea surface is still included in `areaM2`: 82 % (135) and 86 % (138) of the area is sea plane or water-flag floor. The `land` figure is the number to read for walkable ground. The meaning of 0x800 is from external references (see "Material flags"), not proven.
- What ended each flood: in 135 the extent clip removes only 3 % and the flood needs 12.77 M nodes, just above the 12 M cap used before, so a larger cap completes it; the bound itself did not decide the result. In 138 the clip removes a quarter of the standable surface and the `final` flood completes at 10.3 M nodes, below the 12 M cap that it hit before (the earlier 2.75 M m2 was a lower bound of a larger unbounded area). The unbounded 138 flood was not run to completion at 24 M, so how large it is without the bound is not known.
- Correction of the older statement in "Flood cap" above: "raising the cap further will not make the default variant complete there" was wrong for 135 (complete at 12.8 M nodes) and, with the rectangle, for 138.
- `final-ledge-block` is complete in both: 135 5,849,569 nodes, 869,342 m2; 138 885,644 nodes, 220,252 m2.
- Remaining limits: the sea plane is walked as if standable; wading, swimming and the real water level are not modelled; the rectangle is the playable map image, not a measured coastline.

**Fields rerun with the 12 M cap (no longer lower bounds):**

| Field | before (3 M cap) | after | nodes | complete | exits |
|---|---|---|---|---|---|
| 148 f1f1 | 615,232 m2 | 901,999 m2 | 4,863,495 | yes | 4/4, every start |
| 132 f1t1 | 638,856 m2 | 1,003,165 m2 | 4,773,334 | yes | 4/4, every start |
| 146 w1f4 | 709,606 m2 | 788,735 m2 | 3,323,982 | yes | 2/2; not every start: 3 isolated starts (36, 2 and 1 starts in groups) |
| 155 r1f1 | 661,077 m2 | 911,334 m2 | 4,335,605 | yes | 2/2, every start |
| 156 l1f1 | 567,820 m2 | 1,743,291 m2 | 8,667,798 | yes | 2/2; start groups of 51, 8 and 1 |

The 12 M-cap runs took 321-788 s each. Their `final` rule and Level gates are unchanged (148 84.16 %, 132 99.61 %, 146 90.5 %, 155 88.65 %, 156 94.13 %). The `areaWaterOrPlaneSupportM2` field that appears in some of these evidence files was an earlier version of the support metric (any water node in the cell) and counts a cell as water even when land is also in it; use `areaSupport` (below), present from the 135/138 and later runs.
