# Native material correction and remaining scene gap

2026-12-04. This is scoped engineering/render evidence, not original-shader or final visual acceptance.

## Starter appearance: corrected

The original e0004 c0101 cowl uses `characterlegacy.shpk`, a deliberately pale diffuse, native Index sampler and 1024 half values of colorset data. The earlier diffuse-only export omitted that colorset and made the clothes white. `tools/engine_route/AssetBridge/NativeMaterialAdapter.cs` now uses the pinned xivModdingFramework pure material mapper, without global game transactions, to evaluate undyed native colorsets and export albedo, reconstructed tangent normal, ORM and emissive maps. This restores tan cloth and brown leather from source data without an invented tint.

Five derivative caches are under `state/conversion-cache/c0101/material-v2`: cowl, trousers, shoes, gloves and Item2055 THM scepter (material variant9). `source-config-starter-materials.json` preserves current attachments, appearance_items and all13 clips. Rebuilt `player-starter.scn` has187 merged bones and13 clips including separate Blizzard/Thunder releases. Actual GPU capture reloaded that scene and played idle plus five caster clips, producing17 samples at `tools/engine_route/evidence/material-fidelity/actor/`; the conversion command/source hashes and scene build are recorded alongside it.

The material bridge still approximates the native shader. It retains the upstream square/square-root color transfer, nearest source map resampling and positive normal Z reconstruction. Original customization, anisotropy, native tile materials and full lighting remain unverified.

## Toto-Rak boss room: exact offending mesh identified, unresolved

`tools/asset_formats/trace_scene_materials.py` reads existing scene and model caches without touching the source installation. `arena-material-trace.json` records18 current-client selected instances around native(224,-39.29175,-144), original matrices, transformed model bounds and texture/material dependencies.

The surrounding web walls in `evidence/client/run-stage-3.png` include `f1r1_k2_boss3.mdl`, native origin(224,-32,-144), local bounds(-31.59375,3.933594,-27.46875), size(58.3125,21.76953,55.07813). Its `f1r1_p1_ito8a/b.mtrl` use `bg.shpk` with Color/Normal/Specular Map0 **and Map1**. Native Map0 is the pale web strip `f1r1_p1_ito8_d.tex`; Map1 is respectively `f1r1_a1_muco2_d.tex` and `f1r1_p1_ito1_d.tex`. Their native UV2 and vertex blend controls were omitted by the old export. Source vertex RGB averages131.385/255 and alpha8.736/255 across this model. Alpha is not valid global transparency.

The bridge preserves UV2. `--bg-layer-inputs` additionally exports native COLOR alpha and a `bg-materials.json` sidecar. `NativeBgMaterial.gd` applies only supported `bg.shpk` variants: UV0/UV2 times native common and per-map UV scales, saturated native vertex alpha as blend, native ColorMap0/1 multipliers, square transfer into linear albedo, native normal and roughness-mask blending. Default native vertex-paint key ignores vertex RGB; the adapter does so too. The third boss3 opacity material is explicitly unsupported and retains its original diffuse fallback without treating blend alpha as opacity. Normal tangent basis and native specular/detail behavior remain approximation gates.

This formula was verified against actual installed `shader/sm5/shpk/bg.shpk` DXBC using Windows D3DDisassemble, not inferred from appearance. `tools/asset_formats/inspect_bg_shader.py` validates the current0x0d01 package layout against primary Penumbra.GameData, including exact metadata/alias boundary. The package contains308VS,3853PS and36964nodes.768nodes match the boss3 material keys; the tool selects the maximum-texture node for inspection while native scene-key selection remains unproven. The same albedo/alpha/UV operations appear in simpler material-matching PS4 and full PS1815. Current local VFXEditor ShPk node layout is outdated for this package version, so it was not reused blindly. Native shader payload and disassembly remain under `work/asset_formats/native-shaders`; source/blob hashes are retained.

Actual GPU comparison `boss3-dual.png/json` applied two materials to62surfaces. White webs remain pale under the old bright probe lighting, proving material blending alone does not reproduce native cave presentation. Only the boss3 cache was promoted in model-lookup.json to `models/material-v2/boss3`; original cache is retained and promotion evidence records before/after paths. The unrelated p0_wal2 before/after probe remains historical primary-layer evidence only.

## Source cave environment: candidate adapter integrated separately

SceneBridge now retains301native environment/light records (287lights,5EnvLocation,9EnvSet), preserving all3324model instances and11shared sources with zero parse errors. The boss EnvLocation9155437 is1.79m from the arena center, binding `evl9155437.amb` and native envmap. The matching EnvSet binds `lenv_f1r1_cave01.envb` at priority101. `inspect_environment.py` checks binary bounds using primary Physis layout documentation and retains source hashes. AMB payload length is exactly172+8*112=1068bytes, with8SH keyframes in slots1/4. ENVB version6 has owner2/19sections. Both explicitly store black sunlight and moonlight with intensity0, contradicting the client's previous generic directional1.8.

`state/conversion-cache/totorak/arena-source-environment.json` retains these originals and16nearby native point/spot light positions, matrices, RGB, intensity, attenuation and RangeRate. `NativeEnvironment.gd.configure(environment,parent,center,source_path)` disables source-zero directional light and creates a Godot candidate using those values. It uses only the native ambient L0 coefficient and conventional real SH Y00=.2820947918 times source ambient scale1.2, producing energy.03655for the selected keyframe. Higher SH bands and original postprocess are preserved but not evaluated. Weather selection defaults slot1, closest keyframe to43200seconds. Exact native SH convolution/normalization, intensity units and runtime weather selection remain unverified.

The LGB does not serialize an explicit final radius: exact_native_radius stays null. Godot candidate range is explicitly sqrt(nativeIntensity/.01)*RangeRate, using an engineering irradiance cutoff, not a claimed native radius. Native attenuation is mapped to Godot's exponent as a candidate; spot angle/direction, shadows and renderer light limits also require parity checks. This preserves source colors without recoloring textures. `boss3-environment.png/json` is an actual GPU probe with two directionals disabled and16source lights instantiated. Its outside-room view is very dark; inside-client visual acceptance remains pending. No original installation/archive was modified.

## Reproduction and primary code references

Run AssetBridge with `<sqpack-directory> <native-model-path> <output-directory> --material-audit` for sampler/constants/keys/colorset evidence. Normal export evaluates characterlegacy automatically; `--diffuse-only` retains a comparison baseline. BG primary experiments require `--bg-primary`; the supported runtime dual-layer subset instead uses `--bg-layer-inputs` and NativeBgMaterial.gd. Build with the existing .NET10 SDK and pinned parser sources. Existing `--uld`, `--texture-batch` and `--material-variant` interfaces remain available.

`--texture-batch` additionally reports the original texture format; actual Fire hit `glow001at.atex` returned A8,64x64 with the original decoded channels unchanged. A8 alpha masks require VFX runtime interpretation, not palette replacement.

- [xivModdingFramework native mapper](https://github.com/TexTools/xivModdingFramework/blob/master/xivModdingFramework/Models/ModelTextures/ModelTexture.cs)
- [xivModdingFramework sampler/usage definitions](https://github.com/TexTools/xivModdingFramework/blob/master/xivModdingFramework/Materials/DataContainers/ShaderHelpers.cs)
- [VFXEditor ShPk parser](https://github.com/0ceal0t/Dalamud-VFXEditor/blob/main/VFXEditor/Formats/ShpkFormat/ShpkFile.cs)
- [FFXIV Model Viewer shader disassembly route](https://github.com/nohbdy/ffxivmodelviewer)

Original installation and extracted archives remain read-only. Large conversion caches and screenshots remain local.

- [Current Penumbra ShPk parser](https://github.com/Ottermandias/Penumbra.GameData/blob/main/Files/ShpkFile.cs)
- [Physis ambient format](https://github.com/redstrate/Physis/blob/main/src/amb.rs)
- [Physis environment format](https://github.com/redstrate/Physis/blob/main/src/envs/environment.rs)
