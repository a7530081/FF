# Original Toto-Rak audio integration

## Main-scenario, job and Copperbell music

The duty player resolves the actual route ID before selecting music. The TC TerritoryType BGM field can refer directly to a BGM or to a BGMSituation with separate field and battle music. For five original trials, ContentFinderCondition confirms the territory and links to the InstanceContent row that declares the battle and victory music. BGM 1 is the native silence asset. An unverified quest victory cue leaves the track stopped. [Installed records, native hashes and loop metadata](../data/jobs/duty-audio-sources.json)

| Playable route | TC source | Battle BGM | Post-clear BGM |
| --- | --- | --- | --- |
| 不戰自勝的熟人 | Territory 485 and QuestBattle 112, script LOC_BGM0 | 113 | Unverified |
| 美神吉祥天女 | Territory 719, InstanceContent 20048 | 467 | 18 |
| 漆黑反叛者 | Territory 847, InstanceContent 20066 | 685 | 18 |
| 曉月之終途 | Territory 997, InstanceContent 20079 | 872 | 18 |
| 黃金遺產 | Territory 1202, InstanceContent 20095 | 20074 | 1, silence |
| 約定之刻 | Territory 1295, InstanceContent 20104 | 20200 | 18 |
| 黑魔法師轉職 | Territory 145, BGMSituation 1036 | 52, the territory's field battle music | Unverified |
| 戰士轉職 | Territory 310, QuestBattle 66 | 37 | Unverified |
| 白魔法師轉職 | Territory 319, QuestBattle 75 | 37 | Unverified |
| 風切採石場 | Copperbell Mines territory 1038, InstanceContent 3 | Exploration 53, ordinary enemies 16, first boss 37, final boss 38 | 18 |

Windcut uses the original Copperbell Mines mid-boss and final boss recordings for its own two bosses. Its current-stage boss cue starts when the party engages that boss, persists when old combat events are evicted, and releases when the boss dies. The six adapted quest battles currently have one boss stage each. Later-phase theme changes seen in the original games require the corresponding encounter event before they can be placed. The Black Mage's original quest takes place in the field. Its specific event override and the original promotion quest victory jingles remain unverified. [Copperbell Mines mid-boss gameplay recording](https://www.youtube.com/watch?v=nSSPqzuT_rI) · [Final boss gameplay recording](https://www.youtube.com/watch?v=r_CQmx5Qc5g) · [Track index in OrchestrionPlugin](https://raw.githubusercontent.com/ff-meli/OrchestrionPlugin/master/Data/xiv_bgm.csv)

Run `python tools/job_audit/build_duty_audio.py` to rebuild the bindings. The conversion reuses an existing decoded file when its source path and output hash match. `python tools/engine_route/check_duty_audio.py --server <release-server-dll>` exercises individual routes with disposable careers and the Godot client. `MusicPlaybackCheck.gd` verifies the original loop sample positions and stream endings. [Game-client transitions](../evidence/client/duty-music.json) · [Vorbis decoding and loop boundaries](../evidence/client/native-music-playback.json)

## Toto-Rak music assignments

The immutable TC source supplies TerritoryType1039 (`f1r1_re`) BGM reference1016. BGMSituation1016 names BGM42 for both day/night and BGM16 for battle. ContentFinderCondition1 links InstanceContent1, whose BGM override is0 and WinBGM is18.

| Cue | Original path | Native duration | Source loop |
|---|---|---|---|
| Exploration42 | music/ffxiv/BGM_Dungeon_Gri_03.scd |56.755964s|No Vorbis loop comments; plays once|
| Battle16 | music/ffxiv/BGM_Battle_Dungeon_01.scd |110.488889s|LoopStart168560 / LoopEnd4872559 samples at44100Hz|
| Victory18 | music/ffxiv/BGM_System_WinLoop.scd |39.502948s|LoopStart387328 / LoopEnd1742079 samples at44100Hz|

`tools/job_audit/build_dungeon_audio.py` retains original EXH column IDs/types/byte offsets, source EXH/EXD hashes, native SCD hashes, converted OGG hashes and original Vorbis comments in `data/jobs/totorak-audio-sources.json`. Runtime metadata is cached locally under `state/conversion-cache/audio/totorak/music-bindings.json`; large source/converted media remain local.

Full modern TerritoryType and ContentFinderCondition schemas do not match TC column counts. The modern InstanceContent schema has the same count but produces wrong shifted fields. Do not accept equal counts as alignment proof. This adapter uses the explicitly documented original column IDs for only the necessary fields, validates types and cross-references the native territory/content names and IDs. BGM and BGMSituation schemas match their complete local layout.

Primary format references: [SaintCoinach original column definitions](https://github.com/xivapi/SaintCoinach/tree/master/SaintCoinach/Definitions), [pinned EXDSchema](https://github.com/xivdev/EXDSchema/tree/83e965d091116f895d5b17573cc5d12909a5f407), and [vgmstream SCD decoder](https://github.com/vgmstream/vgmstream/blob/master/src/meta/sqex_scd.c). The latter explicitly distinguishes SCD byte offsets from playable Vorbis comment sample positions. These source loop ends are one sample before Ogg EOS, so the Godot end-of-stream loop adapter uses the native start offset with at most one-sample end difference. Interior loop ends are explicitly unsupported.

`NativeMusic.gd` reuses loaded streams, avoids restarting on repeated snapshots, crossfades on cue/run changes, stops after leaving the run and persists a user-controlled volume. Crossfade duration0.4s is a local presentation choice. The current reconstructed encounter uses the territory battle cue, not a claimed recovery of exact original per-boss event music. InstanceContent's zero BGM override does not prove the absence of boss-specific event commands. Native exploration silence/restart scheduling and original spatial/event sound mixing are still unverified.

## Actual verification

- `MusicPlaybackCheck.gd`: all three original OGGs load and mix8192 nonzero frames each. Actual duration differs from native granule count by less than0.000003s. Starting near each loop boundary crosses once to3.980884s (battle) and8.941610s (victory); the nonlooping exploration track terminates. Evidence: `evidence/client/native-music-playback.json`.
- `tools/Check-Client.ps1 -Render -FullRun`: actual Godot/HTTP run, five legal choices, three reconstructed stages, settlement/new run;24.441s engineering route. The actual mixer captured1,227,776 frames, peak0.993774, RMS0.237134 while its output bus was muted. Transitions were battle -> victory -> stop -> fresh-run battle, without missing streams. Evidence: `evidence/client/full-run.json`.
- Audio capture is before user volume/output muting. These are decoder/mixer/routing checks, not human listening or original boss music acceptance.

Rebuild bindings with the bundled Python and arguments `--source "D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd" --schemas work/asset_formats/audio-schemas`. Conversion remains the existing AudioBridge SCD/Vorbis tool. Run the standalone check with Godot `--headless --path outputs/FFXIVReimagined/src/Reimagined.Client --script res://MusicPlaybackCheck.gd`.
