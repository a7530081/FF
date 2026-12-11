# Starter districts and residents

Prepare the connection between the bounded city street and each native field exit using `prepare_town_passages.py <gridania|uldah|limsa>`. This resolves the city planmap's ExitRange and its return PopRange, including Limsa lower decks territory 129, and samples the floor along the original passage. Once the three outdoor scenes exist, run Godot with the client project, a 16:10 GPU viewport and `--script tools/engine_route/prepare_town_gate_vistas.gd` (absolute script path). The generated PNGs provide views into the destination zones. `tests/client/TownPassageCheck.gd` takes the URL of an isolated running authority after `--` and walks all three origins through the interactive crystal and the actual doorways.

From the project root, generate a local city district with the bundled Python runtime.

```powershell
python tools/engine_route/prepare_town_district.py gridania --sqpack "D:/Download/FINAL FANTASY XIV TC/game/sqpack"
python tools/engine_route/prepare_town_district.py uldah --sqpack "D:/Download/FINAL FANTASY XIV TC/game/sqpack"
python tools/engine_route/prepare_town_district.py limsa --sqpack "D:/Download/FINAL FANTASY XIV TC/game/sqpack"
```

The recipes in `config/towns` select original local models and materials. Each district uses the city's LGB placements and TERA plate positions. Gridania also uses the original interactive LGB placements for its aetheryte. Preparation retains cached conversions and checks the selected native paths. Supply `--dotnet`, `--bridge` and `--scene-bridge` for a toolchain in another directory. Preparation requires the local .NET 10 AssetBridge and SceneBridge builds, NumPy and Pillow.

The generated glTF shares meshes and native textures between street objects. The metal engraving on Gridania's aetheryte uses the normal map's RG channels and reconstructed Z. Its light uses the material's emissive constant. Limsa's sea uses the original sea geometry, wave maps and colour constants with an approximate surface shader. The native models keep their LGB transforms. Height samples used for walking come from the static native triangles. Original collision PCB shapes, dynamic layer conditions, complete native shaders, weather and time-of-day lighting need further verification.

For resident research, export each city's `level/planevent.lgb` with SceneBridge to `state/conversion-cache/towns/<city>/npc-planevent.json`. Run the resident extractor against the supplied tables.

```powershell
python tools/engine_route/town_residents.py "D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd"
```

The output `evidence/towns/resident-sources.json` records the nine residents, their original placement or local Level object row, appearance, equipment and source table hashes. Layered equipment references use the native ENpcBase equipment when body or legs are present. The referenced NpcEquip supplies gear for rows without both slots. The city's new quest, gear and travel station assignments belong to this game. [EXDSchema source revision](https://github.com/xivdev/EXDSchema/tree/83e965d091116f895d5b17573cc5d12909a5f407) · [Glamourer equipment selection](https://github.com/Ottermandias/Glamourer/blob/testing/Glamourer/GameData/NpcCustomizeSet.cs)

## Exterior daylight

Each city's LVB links to its own global ENVB. Recover the three LVBs and the three ENVBs from the installation using the existing bridge and manifest reader.

```powershell
python tools/engine_route/town_daylight.py --sqpack "D:/Download/FINAL FANTASY XIV TC/game/sqpack"
```

`config/towns/daylight.json` records the native path, source hashes, owner 1, the noon wind and the identical sun and fog keys bracketing noon (10:00 and 14:00). All three marked 7.x fog records enable the height update, start it at 300 units and retain a legacy fade distance of 1,000. The client maps those to a distance gradient. A faithful height profile, weather selection, SH lighting and exposure calibration remain open. The cleared street-level view preserves the existing directional and ambient energies. [Physis environment layouts](https://github.com/redstrate/Physis/blob/main/src/envs/environment.rs) · [Godot Environment fog modes](https://docs.godotengine.org/en/stable/classes/class_environment.html)

The exterior wind track is shared by residents in each district. At noon its two layers have azimuths 0° and 30°, wavelengths 512 and 128, and maximum strengths 8 and 1. These native weather fields do not establish each resident's clothing or hair response. The preview still needs native character physics to reproduce that response.

`tools/engine_route/check_town_daylight.gd` invokes the client's town entry, origin camera and starter model and can capture any city's frame with arguments `-- <city> <absolute-png>`. Use `--fixed-fps 30 --resolution 960x600` for comparable shots. The headless check `-- --check-transitions` switches between all three towns, the dungeon and the character preview. `evidence/client/town-daylight-comparison.jpg` shows the matched before and after frames. The adjacent JSON records the original PNG hashes, sampling rectangles and pixel measurements.
