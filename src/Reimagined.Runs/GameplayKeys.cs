namespace Reimagined.Runs;

/// <summary>
/// Every gameplay key the engine understands. Catalog abilities and curated adaptations may only use these keys; a key the
/// engine has no handler for refuses to load (E-handler). Kind: behaviour keys make an ability usable on their own;
/// parameter keys tune a behaviour; metadata keys document a rule implemented by a resource/trait handler or are descriptive.
/// </summary>
public static class GameplayKeys
{
    public enum Kind { Behaviour, Parameter, Metadata }

    public static readonly IReadOnlyDictionary<string, Kind> All = new Dictionary<string, Kind>(StringComparer.Ordinal)
    {
        // Damage and healing.
        ["potency"] = Kind.Behaviour, ["healPotency"] = Kind.Behaviour, ["comboPotency"] = Kind.Parameter,
        ["comboHeal"] = Kind.Parameter, ["potencyPerRank"] = Kind.Parameter, ["dotPotency"] = Kind.Parameter,
        ["dotSeconds"] = Kind.Parameter, ["radiusMeters"] = Kind.Parameter, ["rangeMeters"] = Kind.Parameter,
        ["secondaryTargetMultiplier"] = Kind.Parameter, ["areaCenteredOnCaster"] = Kind.Parameter, ["element"] = Kind.Parameter,
        ["enmityMultiplier"] = Kind.Parameter, ["filler"] = Kind.Parameter, ["weaponskill"] = Kind.Parameter,
        ["healArea"] = Kind.Parameter, ["positional"] = Kind.Parameter, ["positionalPotency"] = Kind.Parameter,
        // Timing: GCD, oGCD, charges, shared cooldown groups, animation lock.
        ["castSelfUtility"] = Kind.Parameter, ["castSeconds"] = Kind.Parameter, ["gcdSeconds"] = Kind.Parameter, ["ogcd"] = Kind.Parameter,
        ["animationLockSeconds"] = Kind.Parameter, ["maxCharges"] = Kind.Parameter, ["cooldownGroup"] = Kind.Parameter,
        ["cooldownSeconds"] = Kind.Parameter, ["cooldownByPermanentLevel"] = Kind.Parameter, ["durationSeconds"] = Kind.Parameter,
        ["durationByPermanentLevel"] = Kind.Parameter, ["instantAtPermanentLevel"] = Kind.Parameter,
        ["useWhileMoving"] = Kind.Parameter, ["requiresStationaryCast"] = Kind.Parameter,
        ["originalKeepsReplaced"] = Kind.Metadata,   // owner 2026-12-08 original kit: this evolution coexists with its predecessors (RunService.GrantOriginalKit)
        // Combo chains.
        ["comboAfter"] = Kind.Parameter, ["comboSeconds"] = Kind.Parameter, ["preservesCombo"] = Kind.Parameter,
        // Generic gauges and statuses.
        ["gaugeGain"] = Kind.Behaviour, ["comboGaugeGain"] = Kind.Parameter, ["comboGaugeGainFromLevel"] = Kind.Parameter, ["gaugeCost"] = Kind.Parameter,
        ["applyStatus"] = Kind.Behaviour, ["comboApplyStatus"] = Kind.Parameter, ["requiresStatus"] = Kind.Parameter,
        ["consumesStatus"] = Kind.Parameter, ["procStatus"] = Kind.Parameter, ["requiresGauge"] = Kind.Parameter,
        ["extendsStatus"] = Kind.Behaviour, ["requiresCombat"] = Kind.Parameter,
        // Tank, healer and party duties.
        ["stanceEnmityMultiplier"] = Kind.Behaviour, ["provoke"] = Kind.Behaviour, ["shirk"] = Kind.Behaviour,
        ["interrupt"] = Kind.Behaviour, ["stunSeconds"] = Kind.Behaviour, ["raise"] = Kind.Behaviour, ["healFullHealth"] = Kind.Behaviour, ["grantsHawksEyeSeconds"] = Kind.Behaviour,
        ["songPriority"] = Kind.Parameter, ["repertoireGaugeGain"] = Kind.Parameter,
        ["raiseHealthFraction"] = Kind.Parameter, ["requiresAllyTarget"] = Kind.Behaviour,
        // Plan item B (docs/auto-rotation-design.md 4.2): gap closer movement, heal granted by an attack, MP returned by an attack, mitigation class for the tank ladder.
        ["gapCloser"] = Kind.Behaviour, ["gapCloserStopMeters"] = Kind.Parameter, ["attackHealPotency"] = Kind.Parameter,
        ["attackRestoreManaFraction"] = Kind.Parameter, ["mitigationTier"] = Kind.Parameter,
        // Caster role effects (Swiftcast, Lucid Dreaming, Surecast, Addle, Sleep) selected by value instead of ability id.
        ["roleEffect"] = Kind.Behaviour, ["manualIntervention"] = Kind.Metadata,
        // Mana.
        ["manaCost"] = Kind.Parameter, ["manaCostMode"] = Kind.Parameter, ["minimumMana"] = Kind.Parameter,
        ["allHeartsManaCostPercent"] = Kind.Parameter, ["manaCostMultiplier"] = Kind.Behaviour, ["restoreManaFraction"] = Kind.Behaviour,
        ["manaMax"] = Kind.Behaviour,
        // Black Mage element engine (expressed on the generic resource store).
        ["grantsAstralFire"] = Kind.Parameter, ["grantsUmbralIce"] = Kind.Parameter, ["grantsUmbralHearts"] = Kind.Parameter,
        ["grantsUmbralHeart"] = Kind.Parameter, ["grantsAstralSoul"] = Kind.Parameter, ["grantsPolyglot"] = Kind.Behaviour,
        ["polyglotCost"] = Kind.Parameter, ["astralSoulCost"] = Kind.Parameter, ["requiresAstralFire"] = Kind.Parameter,
        ["requiresUmbralIce"] = Kind.Parameter, ["requiresThunderhead"] = Kind.Parameter, ["requiresParadoxMarker"] = Kind.Parameter,
        ["useWhenEnteringAstralFire"] = Kind.Parameter, ["useWhenEnteringUmbralIce"] = Kind.Parameter, ["oppositeElementOnlyClears"] = Kind.Parameter,
        ["swapElement"] = Kind.Behaviour, ["useOutsideCombat"] = Kind.Behaviour, ["instantSpellCharges"] = Kind.Behaviour,
        ["castTimeMultiplier"] = Kind.Behaviour, ["potencyMultiplier"] = Kind.Behaviour, ["elementFilter"] = Kind.Parameter,
        ["stationaryFirePotencyMultiplier"] = Kind.Behaviour, ["brittleAfterIceHits"] = Kind.Behaviour,
        ["conductOnDottedTargets"] = Kind.Behaviour, ["maximumSecondaryTargets"] = Kind.Parameter,
        ["convertExcessHeartsToBarrier"] = Kind.Behaviour, ["instantSpellsGrantMovementGrace"] = Kind.Behaviour,
        ["chancePreserveHeart"] = Kind.Behaviour, ["barrierFraction"] = Kind.Behaviour,
        ["requiresOwnedLeyLines"] = Kind.Behaviour, ["relocateOwnedLeyLines"] = Kind.Behaviour, ["maximumDistanceMeters"] = Kind.Parameter,
        ["sourceBonusByPermanentLevel"] = Kind.Behaviour, ["maximumByLevel"] = Kind.Behaviour, ["fireCostBonusSuppression"] = Kind.Behaviour,
        ["requiresAnyElementalAspect"] = Kind.Behaviour, ["nextFireShiftInstantAndFree"] = Kind.Behaviour,
        ["lostWhenLeavingAstralFire"] = Kind.Behaviour, ["elementalMaximumByLevel"] = Kind.Parameter, ["maximum"] = Kind.Parameter,
        ["triggerActionIds"] = Kind.Parameter, ["sourceTriggerChance"] = Kind.Parameter, ["resource"] = Kind.Parameter,
        ["generationSeconds"] = Kind.Parameter, ["requiresEnochian"] = Kind.Parameter,
        ["astralFireManaMultiplier"] = Kind.Metadata, ["astralFireMaxStacks"] = Kind.Metadata, ["umbralIceMaxStacks"] = Kind.Metadata,
        ["iceManaRecoveryByStacks"] = Kind.Metadata, ["oppositeElementTransitionEnabled"] = Kind.Metadata,
        ["suppressPassiveManaRegenerationInAstralFire"] = Kind.Metadata, ["castingMovementMultiplier"] = Kind.Metadata,
        ["movementPolicy"] = Kind.Metadata, ["resultingStacks"] = Kind.Metadata, ["temporaryReplaces"] = Kind.Metadata,
        ["notIndependentRandomAbility"] = Kind.Metadata, ["notIndependentCooldown"] = Kind.Metadata, ["notRandomPool"] = Kind.Metadata,
        ["notAnUpgradeOfFoul"] = Kind.Metadata, ["notAnUpgradeOfXenoglossy"] = Kind.Metadata,
        ["notEquivalentToFillerUpgrade"] = Kind.Metadata, ["distinctFromIceAreaFiller"] = Kind.Metadata,
        ["shatterOnHeavyHit"] = Kind.Metadata, ["deployOnlyWhenSafe"] = Kind.Metadata, ["minimumEnemies"] = Kind.Metadata,
        ["movementBreaksFocus"] = Kind.Metadata, ["refreshOnlyWhenRemainingBelow"] = Kind.Metadata, ["role"] = Kind.Metadata,
        ["partyLimitLevel"] = Kind.Metadata,
        // Bard: Hawk's Eye, songs, charged arrows, Paean, Raging Strikes, haste.
        ["hawksEyeChance"] = Kind.Parameter, ["hawksEyeSeconds"] = Kind.Parameter, ["hawksEyeFromLevel"] = Kind.Parameter, ["requiresHawksEye"] = Kind.Parameter,
        ["songDamageMultiplier"] = Kind.Behaviour, ["repertoireIntervalSeconds"] = Kind.Parameter, ["repertoireChance"] = Kind.Parameter,
        ["arrowRecastReductionSeconds"] = Kind.Parameter, ["arrowChargeGroup"] = Kind.Behaviour, ["chargeSeconds"] = Kind.Parameter,
        ["baseCharges"] = Kind.Parameter, ["chargesByPermanentLevel"] = Kind.Parameter, ["chargesByJobLevel"] = Kind.Parameter, ["cleanseOrWard"] = Kind.Behaviour,
        ["sourceStatusId"] = Kind.Parameter, ["outgoingDamageMultiplier"] = Kind.Behaviour, ["hasteMultiplier"] = Kind.Behaviour,
        ["damageReduction"] = Kind.Behaviour, ["mitigationDurationMultiplier"] = Kind.Behaviour,
        ["gaugePotencyBonus"] = Kind.Parameter, ["gaugeGainInStatus"] = Kind.Parameter, ["outOfCombatGaugeGain"] = Kind.Behaviour,   // E27 rotation-PGL (PugilistGauges.cs)
    };

    public static bool Known(string key) => All.ContainsKey(key);
}
