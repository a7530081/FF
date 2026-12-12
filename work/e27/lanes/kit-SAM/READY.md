# kit-SAM READY

Verdict: READY WITH HOOKS (engineering level). Data + rules + checker are complete for SAM Lv50-100; 47/47 checks pass in a clean-room replay (fresh copies, `git apply` of the patch file, hooks H1-H8); nothing was played or seen in the client.
Switch: apply `kit-SAM.patch` (NEW files only; `git apply --check` OK), apply HOOKS.md H1-H8 + the manifest/data registration, then run `dotnet run --project tests/Reimagined.SamKit.Checks -- <repo root>`. SAM only exists for a run whose JobId is "SAM", so every hook is a no-op for other jobs.
Unblocks: SAM as a selectable job (once RunService grants it via quest 68095), automatic combat for SAM and SAM AI companions (spec rotation + gauge rules), a template for the other kenki/sen style gauges.
Not unblocked: the 武士之路 job-grant quest (c5-sb-jobs), role actions 浴血/牽制/親疏自行/真北 (shared melee role lane), client animation/VFX.

Conflicts with other lanes
- Shared gameplay-key names: kit-NIN also uses `comboGaugeGainByLevel` (shape {gauge:{level:extra}}) and `statusPotency` (+`statusPotencyStatus`); kit-RPR uses `statusPotencyBonus`. SAM therefore uses its own names `samGaugeByLevel`, `samComboGaugeByLevel`, `samStatusPotency`, and every `Samurai*` hook returns at once for non-SAM actors, so neither lane's code reads the other's keys. `comboPositionalPotency` is the one deliberately shared key (kit-DRG H8/H9: flat potency when combo and positional are both met): add the GameplayKeys row ONCE; with DRG's `ComboPositionalPotency` hook present, my H4 half for it is redundant but identical. The GameplayKeys dictionary uses indexer initialisers: a duplicate row overwrites silently, it does not throw.
- Casting.cs: kit-DRG H8 and my H4 both insert a line before `potency += ... potencyPerRank`; order independent.
- Kit.cs `GaugeTransactions`/`GaugeRestriction`/`ComboReady`/`UpdateKit` lines are shared with rotation-PGL, kit-NIN and others: adjacent one-line calls; `ComboReady` H5 appends `|| SamuraiMeikyo(...)` to the same expression other lanes may extend, apply them in sequence.
- Helper names `SamuraiHasKey`, `SamuraiAtLevel`, `SenGauges`, `Samurai*` are SAM-prefixed in the shared partial class.
- Role ids: no new `melee.*` ids; SAM references only `melee.second_wind` and `melee.leg_sweep` (kit-NIN/kit-MNK may define bloodbath/true-north; 浴血 牽制 親疏自行 真北 stay unserved).
- Manifest: one catalogue file `e28-sam-catalog.json` appended to data/jobs/catalog-manifest.json.
- Test project name `tests/Reimagined.SamKit.Checks` is unique to this lane.
