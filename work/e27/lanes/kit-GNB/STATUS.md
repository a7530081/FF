# kit-GNB STATUS (2026-12-13)

Scope: complete GNB kit data Lv1-100 from the local sheet export (data/jobs/generated/gnb: 48 actions, 16 traits, 66 statuses) + automatic rotation specs + engine rules + checker. Patch: kit-GNB.patch (git apply --check passed from the repo root; nothing in the main tree was touched outside this folder).

## MEASURED
- Sheet rows: data/jobs/generated/gnb/actions.json (ids, unlock level, recast, cost, potency per level bracket, UnlockLink 68802 for 續劍 16155 + 16156-16158, 25759, 36936), traits.json (257-258, 259, 320, 424-427, 507, 574-576, 639-640, 666-667), statuses.json. All ability ids/levels/recasts/casts/potencies in gnb-catalog.json are read from these by build_gnb_kit.py (no number typed by hand except engine-only values: radius 5, range 3, internal 30 s windows, shield/secondary multipliers listed below as INFERRED).
- Loader: JobData.LoadManifest accepts the kit (curated reviewed, 48 dispositions, pool, E-grant-level/E-cast/E-recast/E-value, spec-rotations schema) in the scratch copy.
- Checker results (scratch build of src + hooks H1-H4; levels 1,4,10,18,26,30,40,50,54,60,70,72,76,80,86,88,90,96,100; 60 s, Lv100 ST 150 s; per level: player ST interim, player AoE (4 dummies), AI companion ST, player ST with quest-lock interim OFF; each run twice for determinism): GNB KIT 76/76 PASS. Asserts K1 ownership == sheet (unlock level, UnlockLink, evolutions replace predecessor, no extra), K2 only owned/unlocked actions, no limit break, quest-locked action unused when open, K3 cartridge 0/2/3 caps (Lv<30/30/88) and MP/HP/resource bounds, K4 GCD and oGCD recast, own-cooldown GCDs (烈牙, 倍攻), K5 gauge deltas (spenders -1, 血壤 fills to max, 迅連斬/惡魔殺 0..1), K6 follow-ups never exceed their parent, K7 no refused confirm/cancel, K8 oGCD damage in the spec bracket + determinism, K9 Lv100 150 s uses all 20 damage actions. Path: RunService{OriginalKitRuns} + CombatRules(SpecRotations,...) + client-timed ConfirmIntent (as tools/suite/tests/route_rotation) and AI path.
- Observed Lv100 ST loop (results-all-levels.json): Bloodfest, No Mercy, Blasting Zone, Double Down, Bow Shock, Reign->Noble Blood->Lion Heart, Sonic Break, Gnashing Fang chain with Jugular Rip/Abdomen Tear/Eye Gouge, Burst Strike + Hypervelocity; 烈牙 30 s and 倍攻 60 s cadence held.

## INFERRED
- Rotation ORDER is web-informed (data/jobs/rotations/gnb.json S2 The Balance leveling guide, S3 basic guide, S4 official job guide; not re-fetched by this lane). Priority: finishers > Double Down/Reign/Sonic Break under No Mercy > Gnashing Fang > Fated Circle (2+ targets) > Burst Strike (under No Mercy or at cap) > 3-hit combo.
- Brutal Shell shield (shieldPotency 200 from the sheet heal value) scale vs client: unverified.
- Hidden combo-state statuses gnb_chain_* (30 s) approximate the chain windows; Reign chain consumes 心有靈獅 at Reign (display gap vs real game).
- GNB starts at Lv60 (job-promotions 68797) so brackets Lv1-59 only matter under level sync; the engine starts a new job track at Lv1 (checker raises it by experience).

## OPEN
- 倍攻 cost: sheet 1 cartridge vs web guide 2 (sheet used). Duplicate status ids 2686/3041, 4293/3839 (3041/3839 used).
- Client display of ready statuses/Continuation button swap not verified (no client run by this lane).
- Traits 320 (防護精通) and 639 (鐵壁 +15% healing received): no engine key.
- Sheet 彈道 has no potency; dash implemented as a utility via H4.
- Opener sequencing (pre-pull) not expressible.

## Engine gaps (what the rules engine lacks for GNB)
Two parallel combo tracks (worked around with hidden statuses); caster-centred AoE with "first target full, others reduced" (Double Down/Reign secondaryTargetMultiplier approximates); Nebula counter damage; Camouflage parry; Heart of Corundum delayed heal; physical/magic split mitigation (Heart of Light magic 10% kept as metadata); AI tank ladder reads only self statuses, so Heart of Light/Aurora/Heart of Stone are never aimed at allies; Brutal Shell shield to an ally; start-level-60 for base-less advanced jobs; GNB starter weapon/equipment (硬鋼槍刃 27357 from the quest); crit/direct hit; pre-pull opener hold. No pets/ground targets/positionals needed.
