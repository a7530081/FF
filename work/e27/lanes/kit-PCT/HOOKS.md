# kit-PCT: hooks for the integrator

The patch (`kit-PCT.patch`, 11 NEW files) changes nothing until the steps below are run. Two commands do all of it; the second is idempotent and exits non-zero (writing nothing) when an anchor is missing or not unique:

```
git apply work/e27/lanes/kit-PCT/kit-PCT.patch
python tools/e28/pct_install.py <repo-root>            # = --data --hooks   (--check: verify anchors only)
```

## 1. Data install (4 copies + 1 manifest line)

| from `data/jobs/e28-kits/PCT/` | to `data/jobs/` |
|---|---|
| `pct.curated.json` | `curated/pct.json` |
| `pct.kit.json` | `curated/pct.kit.json` |
| `pct.strategy.json` | `strategies/pct.json` |
| `pct.spec-rotation.json` | `spec-rotations/pct.json` |

plus one entry in `data/jobs/catalog-manifest.json` `files`: `"e28-kits/PCT/pct-catalog.json"` (job `PCT`, 42 abilities, build `pct.foundation`). `kit-inventory.json` stays in place (the checker reads it).

## 2. Engine hooks: 10 INSERT-ONLY lines in 4 existing files

Every anchor line stays untouched; one new line goes directly before or after it, marked `// E28 kit-PCT hook`. All rules live in the new `src/Reimagined.Combat/PictomancerGauges.cs` (members prefixed `Pct`), and each hook is a no-op for an ability without the new `pct*` gameplay keys. Other kit lanes that insert at the same anchors (DRG/VPR/WAR after the GapCloserRestriction line; MCH after the TraitEffects gcdSeconds line and at GameplayKeys) should not conflict with an insert; order between inserted lines does not matter. Measured with kit-MCH in both install orders; INFERRED for the other lanes.

### 1. `src/Reimagined.Combat/Kit.cs` — insert AFTER
ANCHOR (exactly once):
```
        if (GapCloserRestriction(actor, ability) is { } gap) return gap;
```
INSERTED LINE:
```
        if (PctRestriction(actor, ability) is { } pctRefusal) return pctRefusal;   // E28 kit-PCT hook (PictomancerGauges.cs): canvases, hues, stacks, palette
```

### 2. `src/Reimagined.Combat/Kit.cs` — insert BEFORE
ANCHOR (exactly once):
```
        foreach (var (id, amount) in GaugeMap(ability, "gaugeGain")) AddGauge(actor, id, amount);
```
INSERTED LINE:
```
        PctUse(actor, ability);   // E28 kit-PCT hook: palette/stack spend, canvas set, level statuses, 繪靈幻景, party heal
```

### 3. `src/Reimagined.Combat/Kit.cs` — insert AFTER
ANCHOR (exactly once):
```
        foreach (var effect in TraitEffects(actor, ability, "gcdSeconds")) seconds = effect.Value;
```
INSERTED LINE:
```
        seconds = PctGcdSeconds(actor, ability, seconds);   // E28 kit-PCT hook: 繪靈幻景 -25% recast
```

### 4. `src/Reimagined.Combat/Casting.cs` — insert AFTER
ANCHOR (exactly once):
```
        var naturallyInstant = NaturallyInstant(actor, ability);
```
INSERTED LINE:
```
        naturallyInstant |= PctInstant(actor, ability);   // E28 kit-PCT hook: motifs out of combat, 彩虹點滴效果提高
```

### 5. `src/Reimagined.Combat/Casting.cs` — insert BEFORE
ANCHOR (exactly once):
```
        seconds=SpeedScaled(actor,seconds);
```
INSERTED LINE:
```
        seconds=PctCastSeconds(actor,ability,seconds);   // E28 kit-PCT hook: 繪靈幻景 -25% cast
```

### 6. `src/Reimagined.Combat/Casting.cs` — insert BEFORE
ANCHOR (exactly once):
```
        Gameplay.Text(ability, "roleEffect") == "sleep" && Gameplay.Number(ability, "castSeconds") > 0;
```
INSERTED LINE:
```
        Gameplay.Flag(ability, "pctCastUtility") ||   // E28 kit-PCT hook: motifs take the cast path (|| binds looser than the && below)
```

### 7. `src/Reimagined.Combat/Casting.cs` — insert BEFORE
ANCHOR (exactly once):
```
        if (CastRole(ability))
```
INSERTED LINE:
```
        if (PctResolveUtilityCast(actor, cast)) return;   // E28 kit-PCT hook: a motif resolves to its canvas
```

### 8. `src/Reimagined.Combat/Casting.cs` — insert AFTER
ANCHOR (exactly once):
```
        if (UseRole(actor, ability, targetId) is { } role) return role;
```
INSERTED LINE:
```
        if (PctUtility(actor, ability, targetId) is { } pctMove) return pctMove;   // E28 kit-PCT hook: 速塗
```

### 9. `src/Reimagined.Combat/RoleRotation.cs` — insert BEFORE
ANCHOR (exactly once):
```
        PlanDamageLoop(actor, config, owned, enemy);
```
INSERTED LINE:
```
        if (PctOutlineMotif(actor, owned)) return;   // E28 kit-PCT hook: outline fallback paints motifs (no-op for kits without pctCastUtility)
```

### 10. `src/Reimagined.Runs/GameplayKeys.cs` — insert AFTER
ANCHOR (exactly once):
```
        ["damageReduction"] = Kind.Behaviour, ["mitigationDurationMultiplier"] = Kind.Behaviour,
```
INSERTED LINE:
```
        ["pctForbidsStatus"] = Kind.Parameter, ["pctRequiresStatuses"] = Kind.Parameter, ["pctRequiresGauge"] = Kind.Parameter, ["pctRequiresStacks"] = Kind.Parameter, ["pctPaletteCost"] = Kind.Parameter, ["pctSpendsStack"] = Kind.Parameter, ["pctClearsStatuses"] = Kind.Parameter, ["pctSetsGauge"] = Kind.Parameter, ["pctLevelStatuses"] = Kind.Parameter, ["pctHyperphantasia"] = Kind.Parameter, ["pctInstantOutOfCombat"] = Kind.Parameter, ["pctInstantWithStatus"] = Kind.Parameter, ["pctPartyHeal"] = Kind.Parameter, ["pctCastUtility"] = Kind.Behaviour, ["pctDashMeters"] = Kind.Behaviour,   // E28 kit-PCT hook (PictomancerGauges.cs)
```

## 3. Checker

```
dotnet run --project tests/Reimagined.PctKit.Checks -c Release -- <repo-root>      # env PCT_SECONDS (default 60), PCT_ONLY=name,substrings
```
106 checks; expected `PCT KIT 106/106`. Takes ~9 min at 60 s per case (50 legality runs). Engineering check only.

## 4. Regenerating the data

`python tools/e28/build_pct_kit.py <repo-root> <out-dir>` rebuilds the six data files from `data/jobs/generated/pct/*.json`; it aborts if any copied number disagrees with the sheet export.
