namespace Reimagined.Runs;

/// <summary>
/// Persistent career and run authority. Reward/experience/unlock methods are server-only
/// entry points; a network adapter must not expose them as arbitrary client commands.
/// </summary>
public sealed partial class RunService : IDisposable
{
    private readonly SkillCatalog catalog;
    private readonly SaveStore store;
    private readonly Func<AbilityDefinition, bool> draftSupported;
    private readonly TimeProvider clock;
    private readonly CharacterAppearanceOptions? appearanceOptions;
    public SkillCatalog Catalog => catalog;

    /// <summary>
    /// 2026-12-08 owner design change (AGENTS.md): the Roguelike draft is cancelled on the original-client route. When set, every
    /// Roguelike/Field run created by this service carries the original kit instead of a draft: all job actions the original gives at
    /// the character's level and completed job quests (Active/Evolution rows with an Action sheet source, plus the existing core and
    /// role grants); no offers, no automatic picks, no draft passives or enhancements. Off by default so the historical draft tests
    /// and the browser server keep their behaviour. FixedChallenge runs are unchanged.
    /// </summary>
    public bool OriginalKitRuns { get; set; }

    public RunService(SkillCatalog catalog, string savePath, Func<AbilityDefinition, bool>? draftSupported = null, TimeProvider? clock = null,
        CharacterAppearanceOptions? appearanceOptions = null, SaveMode saveMode = SaveMode.WriteThrough)
    {
        catalog.Validate();
        this.catalog = catalog;
        this.draftSupported = draftSupported ?? (_ => true);
        this.clock = clock ?? TimeProvider.System;
        this.appearanceOptions = appearanceOptions;
        var enrollments=catalog.JobQuests.Where(q=>q.EnrollsJobId!=null).ToArray();
        var promotions=catalog.JobQuests.Where(q=>q.Kind=="promotion" && !q.QualificationOnly).ToArray();
        store = new SaveStore(savePath,career=>
        {
            catalog.RememberPassiveVisitor(career.SelectedJobId);
            if (career.ActiveRunId!=null && !career.Equipment.ContainsKey("weapon") &&
                career.OwnerId.StartsWith("companions-",StringComparison.Ordinal) && career.CharacterId.StartsWith("companion-",StringComparison.Ordinal) &&
                catalog.Job(catalog.ProgressionTrack(career.SelectedJobId)).CompanionWeapon is { } companionWeapon)
            {
                career.OwnedEquipment.Add(companionWeapon);
                career.Equipment["weapon"]=companionWeapon;
                career.PreferredWeapons.TryAdd(catalog.ProgressionTrack(career.SelectedJobId),companionWeapon);
            }
            foreach (var quest in promotions)
            {
                var progress=career.JobQuests.GetValueOrDefault(quest.QuestId);
                if (progress is {Status:"completed"} && career.QualifiedJobs.Contains(quest.TargetJobId))
                    career.UnlockedJobs.Add(quest.TargetJobId);
                else if (progress is {Status:"ready"} && quest.ObjectiveSteps is {Count:>0} steps && progress.StepIndex<steps.Count)
                    progress.Status="active";
            }
            // An earlier catalogue recorded secondary classes as studies before their battle kits were playable.
            foreach (var quest in enrollments)
            {
                var job=quest.EnrollsJobId!;
                if (career.JobQuests.GetValueOrDefault(quest.QuestId)?.Status!="completed" || !career.UnlockedJobs.Add(job)) continue;
                career.Progress.TryAdd(job,new JobProgress());
                if (catalog.Job(job).StarterEquipmentId is { } weapon)
                {
                    career.OwnedEquipment.Add(weapon);
                    career.PreferredWeapons.TryAdd(job,weapon);
                }
                if (career.StudyJobId==job) career.StudyJobId=null;
            }
        }, saveMode, (state, operation) => View(state, Own(state, operation), writing: false), MigrateActiveRun);
    }

    /// <summary>
    /// Save migration for the level rule (skills open by level, 2026-12-05): an active run saved under the older catalog may hold
    /// skills above the character's level (early Defiance, Rampart, Tomahawk or Cure). Those skills are removed from the run
    /// (the career keeps its levels, gear and unlocks; the skills return once the level is reached). Ability ids did not change.
    /// </summary>
    private void MigrateActiveRun(RunState run)
    {
        if (!catalog.Jobs.Any(job => job.Id == run.JobId)) return;
        foreach (var id in run.Abilities.Keys.ToArray())
        {
            var ability = catalog.Abilities.FirstOrDefault(a => a.Id == id);
            if (ability is null || ability.MinPermanentLevel > run.PermanentLevelAtEntry) run.Abilities.Remove(id);
        }
    }

    /// <summary>Revision of the authoritative state (Deferred mode: in memory, possibly not yet on disk).</summary>
    public long Revision => store.Revision;
    /// <summary>Completes once every change up to <paramref name="revision"/> is durable. Immediate in WriteThrough mode.</summary>
    public Task WhenDurable(long revision) => store.WhenDurable(revision);
    /// <summary>Blocks until every committed change is on disk.</summary>
    public void Flush() => store.Flush();
    /// <summary>Flushes pending changes and releases the save (Deferred mode).</summary>
    public void Dispose() => store.Dispose();

    /// <summary>One consistent read of a character view and its latest settlement.</summary>
    public CharacterWithSettlement GetCharacterWithSettlement(string ownerId, string characterId) => store.Read(state =>
    {
        var career = Own(state, ownerId, characterId);
        return new CharacterWithSettlement(View(state, career, writing: false), LatestSettlement(state, career));
    });

    public CharacterView GetCharacter(string ownerId, string characterId) => store.Read(state =>
        View(state, Own(state, ownerId, characterId), writing: false));

    public IReadOnlyDictionary<string,SortedDictionary<string,int>> PreviewStartingBuilds(string ownerId,
        string characterId, DungeonDefinition dungeon) => store.Read(state =>
    {
        var career = Own(state,ownerId,characterId);
        RequireOutsideRun(career);
        var level = Level(career,career.SelectedJobId);
        return catalog.Builds.Where(build=>build.JobIds.Contains(career.SelectedJobId)).ToDictionary(build=>build.Id,build=>
        {
            var preview = new RunState { JobId=career.SelectedJobId, PermanentLevelAtEntry=level,
                AbilityQuestsAtEntry=CompletedAbilityQuests(career), ActiveSlots=dungeon.ActiveSlots, PassiveSlots=dungeon.PassiveSlots };
            SetStartingAbilities(preview,build.StartingAbilityIds);
            return preview.Abilities;
        });
    });

    public IReadOnlyList<Career> ListCharacters(string ownerId) => store.Read(state =>
        state.Careers.Values.Where(career => career.OwnerId == ownerId).ToList());

    public bool HasEnteredHorde(Operation op,string buildId) => store.Read(state =>
    {
        Own(state,op.OwnerId,op.CharacterId);
        if(!state.Runs.TryGetValue(op.CharacterId+":"+op.Id,out var run)) return false;
        if(!run.DungeonId.StartsWith("field-horde.",StringComparison.Ordinal) || run.BuildId!=buildId)
            throw Error("request-id-conflict");
        return true;
    });

    public Settlement? LastSettlement(string ownerId, string characterId) => store.Read(state =>
        LatestSettlement(state, Own(state, ownerId, characterId)));

    private static Settlement? LatestSettlement(SaveState state, Career career)
    {
        if (career.LastSettlementRunId is { } last && state.Settlements.TryGetValue(last, out var latest)) return latest;
        return state.Settlements.Values.LastOrDefault(settlement => settlement.CharacterId == career.CharacterId);
    }

    public CharacterView CreateCharacter(Operation operation, string startingJobId,
        string? displayName = null, CharacterAppearance? appearance = null)
    {
        var presentation = ValidatePresentation(displayName ?? "冒險者", appearance ?? new CharacterAppearance());
        return store.Mutate(operation,
        new { kind = "create", operation.CharacterId, startingJobId, displayName, appearance=appearance?.RequestFingerprint() }, state =>
        {
            if (state.Careers.ContainsKey(operation.CharacterId)) throw Error("character-exists");
            var job = catalog.Job(startingJobId);
            if (job.BaseJobId is not null || job.PromotionLevel > 1 || job.RequiredUnlocks.Count != 0)
                throw Error("starting-job-locked");
            var career = new Career { CharacterId = operation.CharacterId, OwnerId = operation.OwnerId,
                SelectedJobId = startingJobId, StartingJobId = startingJobId, OriginTownId = job.StartingTownId,
                DisplayName = presentation.Name, Appearance = presentation.Appearance };
            career.UnlockedJobs.Add(startingJobId);
            career.Progress.Add(catalog.ProgressionTrack(startingJobId), new JobProgress());
            state.Careers.Add(career.CharacterId, career);
            return View(state, career);
        });
    }

    /// <summary>
    /// Store the server-authoritative town position. Receipt-less (a position is state, not an operation) and only
    /// persisted when it changed; never during a run.
    /// </summary>
    public bool SaveTownLocation(string ownerId, string characterId, TownLocation location) =>
        store.UpdateUntracked(characterId, state =>
        {
            var career = Own(state, ownerId, characterId);
            ValidateTownLocation(location);
            if (career.ActiveRunId is not null && !InFieldRun(state, career) || career.TownLocation == location) return false;
            career.TownLocation = location;
            return true;
        });

    public CharacterView SetFieldCompanions(Operation operation, bool enabled) =>
        store.Mutate(operation, new { kind = "field-companions", operation.CharacterId, enabled }, state =>
        {
            var career = Own(state, operation);
            career.FieldCompanions = enabled;
            return View(state, career);
        });

    public CharacterView SetAutoBattle(Operation operation, bool enabled) =>
        store.Mutate(operation, new { kind = "auto-battle", operation.CharacterId, enabled }, state =>
        {
            var career = Own(state, operation);
            career.AutoBattle = enabled;
            return View(state, career);
        });

    public CharacterView AttuneFieldCurrent(Operation operation,int currentId) =>
        store.Mutate(operation,new { kind="field-attune", operation.CharacterId, currentId },state =>
        {
            var career=Own(state,operation);
            RequireOutsideRunOrField(state, career);
            career.AttunedAetherCurrentIds.Add(currentId);
            return View(state,career);
        });

    public CharacterView SetAppearance(Operation operation, string displayName, CharacterAppearance appearance)
    {
        var presentation = ValidatePresentation(displayName, appearance);
        return store.Mutate(operation,
        new { kind = "appearance", operation.CharacterId, displayName, appearance=appearance.RequestFingerprint() }, state =>
        {
            var career = Own(state, operation);
            RequireOutsideRunOrField(state, career);
            career.DisplayName = presentation.Name;
            career.Appearance = presentation.Appearance;
            return View(state, career);
        });
    }

    public CharacterView GrantCareerExperience(Operation operation, string jobId, long amount) => store.Mutate(operation,
        new { kind = "career-experience", operation.CharacterId, jobId, amount }, state =>
        {
            var career = Own(state, operation);
            RequireOutsideRun(career);
            if (amount < 0) throw Error("negative-experience");
            if (!career.UnlockedJobs.Contains(jobId)) throw Error("job-locked");
            AddCareerExperience(career, jobId, amount);
            return View(state, career);
        });

    /// <summary>E22 original-duty-clear-exp-v1: InstanceContent clear EXP to the selected job. The original route keeps a field run open while the
    /// player is in a duty (the field world is frozen), so this is allowed outside a run or in a field run; a level-up refreshes the original kit.</summary>
    /// <remarks>E24 (owner frame e24-dsas-71: Lv44 -> 49 from one Sastasha clear): with <paramref name="originalUnits"/> the amount is TC
    /// InstanceContent EXP and is converted like quest EXP (original-front-quest-exp-v1): round(amount x CareerToNext(Lp) / ParamGrow
    /// ExpToNext(Lp)), the same share of the player's level as in the original; before, the raw TC amount went onto the project curve.</remarks>
    public CharacterView GrantDutyClearExperience(Operation operation, long amount, bool originalUnits = false) => store.Mutate(operation,
        new { kind = "duty-clear-experience", operation.CharacterId, amount, originalUnits }, state =>
        {
            var career = Own(state, operation);
            RequireOutsideRunOrField(state, career);
            ApplyDutyExperience(state, career, amount, originalUnits);
            return View(state, career);
        });

    private void ApplyDutyExperience(SaveState state, Career career, long amount, bool originalUnits)
    {
        if (amount < 0) throw Error("negative-experience");
        if (originalUnits && questRules?.Catalog.QuestExp is { } qx)
        {
            var lvl = Level(career, career.SelectedJobId);
            amount = (long)Math.Round(amount * (double)CareerExperienceToNext(lvl) / qx.ExpToNext[Math.Clamp(lvl, 1, qx.ExpToNext.Length) - 1]);
        }
        AddCareerExperience(career, career.SelectedJobId, amount);
        if (career.ActiveRunId is { } id && state.Runs.TryGetValue(id, out var run)) RefreshOriginalKit(career, run);
    }

    public CharacterView GrantUnlockFlag(Operation operation, string flag) => store.Mutate(operation,
        new { kind = "unlock-flag", operation.CharacterId, flag }, state =>
        {
            var career = Own(state, operation);
            RequireOutsideRunOrField(state, career);
            if (string.IsNullOrWhiteSpace(flag)) throw Error("invalid-unlock-flag");
            career.UnlockFlags.Add(flag);
            return View(state, career);
        });

    public CharacterView UnlockJob(Operation operation, string jobId) => store.Mutate(operation,
        new { kind = "unlock-job", operation.CharacterId, jobId }, state =>
        {
            var career = Own(state, operation);
            RequireOutsideRun(career);
            var job = catalog.Job(jobId);
            // A standalone optional kit also has no base class. Its first level
            // must never be created by the generic unlock path, even with a flag.
            if (EntryJob(job.Id)) throw Error("hw-entry-mainhand-only");
            if (job.IsArtisan) throw Error("artisan-enrollment-required");
            if (job.BaseJobId is not null && !career.UnlockedJobs.Contains(job.BaseJobId)) throw Error("base-job-locked");
            var level = job.BaseJobId is null ? career.Progress.Values.Max(progress => progress.Level) : Level(career, job.BaseJobId);
            if (level < job.PromotionLevel || !job.RequiredUnlocks.All(career.UnlockFlags.Contains) ||
                !job.RequiredJobLevels.All(required => career.UnlockedJobs.Contains(required.Key) && Level(career, required.Key) >= required.Value))
                throw Error("job-requirements-unmet");
            career.UnlockedJobs.Add(jobId);
            career.Progress.TryAdd(catalog.ProgressionTrack(jobId), new JobProgress());
            return View(state, career);
        });

    public CharacterView SelectJob(Operation operation, string jobId) => store.Mutate(operation,
        new { kind = "select-job", operation.CharacterId, jobId }, state =>
        {
            var career = Own(state, operation);
            RequireOutsideRun(career);
            if (!career.UnlockedJobs.Contains(jobId)) throw Error("job-locked");
            if (MustChangeSoulFirst(career, jobId)) throw Error("soul-change-required");
            if (RequiresArtisanTool(career, jobId)) throw Error("artisan-tool-required");
            SelectJobEquipment(career,jobId);
            return View(state, career);
        });

    public CharacterView GrantEquipment(Operation operation, string itemId) => store.Mutate(operation,
        new { kind = "equipment-grant", operation.CharacterId, itemId }, state =>
        {
            var career = Own(state, operation);
            if (string.IsNullOrWhiteSpace(itemId)) throw Error("invalid-item");
            career.OwnedEquipment.Add(itemId);
            return View(state, career);
        });

    public CharacterView Equip(Operation operation, string slot, string itemId)
    {
        var native=catalog.NativeItems.FirstOrDefault(i=>i.Id==itemId);
        if (native!=null)
        {
            if (native.Slot!=slot || native.Slot==null) throw Error("equipment-slot-mismatch");
            return Equip(operation,native.AsEquipment());
        }
        return store.Mutate(operation,
        new { kind = "equip", operation.CharacterId, slot, itemId }, state =>
        {
            var career = Own(state, operation);
            RequireOutsideRunOrField(state, career);
            if (string.IsNullOrWhiteSpace(slot) || !career.OwnedEquipment.Contains(itemId)) throw Error("equipment-unavailable");
            career.Equipment[slot] = itemId;
            if (slot=="weapon") career.PreferredWeapons[catalog.ProgressionTrack(career.SelectedJobId)]=itemId;
            return View(state, career);
        });
    }

    public CharacterView Equip(Operation operation, EquipmentDefinition item) => store.Mutate(operation,
        new { kind = "equip", operation.CharacterId, slot = item.Slot, itemId = item.Id }, state =>
        {
            var career = Own(state, operation);
            RequireOutsideRunOrField(state, career);
            if (!career.OwnedEquipment.Contains(item.Id)) throw Error("equipment-unavailable");
            if (Level(career, career.SelectedJobId) < item.RequiredLevel) throw Error("equipment-level-required");
            if (item.Slot!="weapon" && !item.SupportsJob(career.SelectedJobId)) throw Error("equipment-job-required");
            if (item.Slot=="soul") throw Error("select-job-for-soul-crystal");
            foreach (var occupied in item.OccupiedSlots ?? []) career.Equipment.Remove(occupied);
            foreach (var slot in career.Equipment.Keys.ToArray())
                if (catalog.NativeItems.Any(i=>i.Id==career.Equipment[slot] && i.OccupiedSlots.Contains(item.Slot)))
                    career.Equipment.Remove(slot);
            career.Equipment[item.Slot] = item.Id;
            if (item.Slot=="weapon") career.PreferredWeapons[catalog.ProgressionTrack(career.SelectedJobId)]=item.Id;
            return View(state, career);
        });

    public CharacterView AcceptFieldQuest(Operation operation, FieldQuest quest) => store.Mutate(operation,
        new { kind = "field-quest-accept", operation.CharacterId, quest.Id }, state =>
        {
            var career = Own(state, operation);
            RequireOutsideRunOrField(state, career);
            if (Level(career, career.SelectedJobId) < quest.RequiredLevel) throw Error("quest-level-required");
            career.UnlockFlags.Add("quest.accepted." + quest.Id);
            return View(state, career);
        });

    public CharacterView CompleteFieldQuest(Operation operation, FieldQuest quest) => store.Mutate(operation,
        new { kind = "field-quest-turn-in", operation.CharacterId, quest.Id }, state =>
        {
            var career = Own(state, operation);
            RequireOutsideRunOrField(state, career);
            if (Level(career, career.SelectedJobId) < quest.RequiredLevel) throw Error("quest-level-required");
            var flag = "quest." + quest.Id;
            if (career.UnlockFlags.Contains(flag)) return View(state, career);
            if (!career.UnlockFlags.Contains("quest.accepted." + quest.Id)) throw Error("quest-not-accepted");
            var count = career.QuestItems.GetValueOrDefault(quest.ItemId);
            if (count < quest.Quantity) throw Error("quest-items-missing");
            if (count == quest.Quantity) career.QuestItems.Remove(quest.ItemId);
            else career.QuestItems[quest.ItemId] = count - quest.Quantity;
            career.OwnedEquipment.Add(quest.RewardEquipmentId);
            career.UnlockFlags.Add(flag);
            return View(state, career);
        });

    public CharacterView EnterRun(Operation operation, DungeonDefinition dungeon, string buildId, ulong seed,
        RunMode mode = RunMode.Roguelike, IReadOnlyList<string>? fixedAbilityIds = null) => store.Mutate(operation,
        new { kind = "enter-run", operation.CharacterId, dungeon, buildId, seed, mode, fixedAbilityIds }, state =>
        {
            var career = Own(state, operation);
            RequireOutsideRun(career);
            var job = catalog.Job(career.SelectedJobId);
            var build = catalog.Build(buildId);
            if (GuardedEntryJob(job.Id)) throw Error("hw-entry-field-only");
            var permanentLevel = Level(career, job.Id);
            if (!build.JobIds.Contains(job.Id)) throw Error("build-job-mismatch");
            if (permanentLevel < dungeon.MinimumPermanentLevel) throw Error("dungeon-locked");
            if (string.IsNullOrWhiteSpace(dungeon.Id) || dungeon.RequiredBossIds.Count == 0 ||
                dungeon.RequiredBossIds.Any(string.IsNullOrWhiteSpace) ||
                dungeon.RequiredBossIds.Distinct(StringComparer.Ordinal).Count() != dungeon.RequiredBossIds.Count ||
                dungeon.ActiveSlots is < 1 or > 12 || dungeon.PassiveSlots is < 1 or > 12 || dungeon.ClearCareerExperience < 0)
                throw Error("invalid-dungeon-definition");
            var run = new RunState { Id = operation.CharacterId + ":" + operation.Id,
                CharacterId = career.CharacterId, JobId = job.Id, BuildId = buildId, DungeonId = dungeon.Id,
                PermanentLevelAtEntry = permanentLevel, AbilityQuestsAtEntry = CompletedAbilityQuests(career),
                Mode = mode, RandomState = seed == 0 ? 0x9e3779b97f4a7c15UL : seed,
                ActiveSlots = dungeon.ActiveSlots, PassiveSlots = dungeon.PassiveSlots,
                RequiredBossIds = dungeon.RequiredBossIds.ToList(), ClearCareerExperience = dungeon.ClearCareerExperience,
                AutoLimitBreak = career.AutoLimitBreak };
            var starting = mode == RunMode.FixedChallenge ? fixedAbilityIds ?? throw Error("fixed-loadout-required") : build.StartingAbilityIds;
            if (OriginalKitRuns && mode == RunMode.Roguelike) { run.OriginalKit = true; GrantOriginalKit(run); }
            else SetStartingAbilities(run,starting);
            if (state.Runs.ContainsKey(run.Id)) throw Error("run-id-already-used");
            state.Runs.Add(run.Id, run);
            career.ActiveRunId = run.Id;
            career.LastBuildId = buildId;
            career.BuildByJob[job.Id] = buildId;
            career.RouteByJob[job.Id] = dungeon.Id;
            return View(state, career);
        });

    /// <summary>
    /// Start an open-field visit run (RunMode.Field): the build's starting loadout, drafts on run level-ups like a
    /// Roguelike run, no bosses, no clear reward and no settlement record. Career experience is credited per kill
    /// (<see cref="AwardRunExperience"/>), so leaving the field never loses permanent progress.
    /// </summary>
    /// <param name="levelCap">E24 level sync (ContentFinderCondition ClassJobLevelSync of a duty): above it the run plays at the cap
    /// (kit, gear rule, HP); 0 = none. The career level is untouched.</param>
    public CharacterView EnterFieldRun(Operation operation, string fieldId, string buildId, ulong seed, int levelCap = 0) => store.Mutate(operation,
        EntryReviewed is null ? (object)new { kind = "enter-field-run", operation.CharacterId, fieldId, buildId, seed } :
            new { kind = "enter-field-run", operation.CharacterId, fieldId, buildId, seed, levelCap }, state =>
        {
            var career = Own(state, operation);
            RequireOutsideRun(career);
            if (GuardedEntryJob(career.SelectedJobId)) GuardEntryField(career,levelCap);
            if (string.IsNullOrWhiteSpace(fieldId)) throw Error("invalid-field");
            if (ArtisanCatalog.IsClass(career.SelectedJobId))
                return StartArtisanVisit(state, operation, career, fieldId, buildId, seed, levelCap);
            var job = catalog.Job(career.SelectedJobId);
            var build = catalog.Build(buildId);
            if (!build.JobIds.Contains(job.Id)) throw Error("build-job-mismatch");
            var run = new RunState { Id = operation.CharacterId + ":" + operation.Id,
                CharacterId = career.CharacterId, JobId = job.Id, BuildId = buildId, DungeonId = fieldId,
                PermanentLevelAtEntry = levelCap > 0 ? Math.Min(Level(career, job.Id), levelCap) : Level(career, job.Id), LevelCap = Math.Max(0, levelCap), AbilityQuestsAtEntry = CompletedAbilityQuests(career),
                Mode = RunMode.Field, RandomState = seed == 0 ? 0x9e3779b97f4a7c15UL : seed,
                AutoLimitBreak = career.AutoLimitBreak };
            if (OriginalKitRuns) { run.OriginalKit = true; GrantOriginalKit(run); }
            else SetStartingAbilities(run, build.StartingAbilityIds);
            if (state.Runs.ContainsKey(run.Id)) throw Error("run-id-already-used");
            state.Runs.Add(run.Id, run);
            career.ActiveRunId = run.Id;
            career.LastBuildId = buildId;
            career.BuildByJob[job.Id] = buildId;
            return View(state, career);
        });

    /// <summary>End the active field visit (leaving the territory, entering an instance, changing job). Idempotent.</summary>
    public CharacterView EndFieldRun(Operation operation, string runId) => store.Mutate(operation,
        new { kind = "end-field-run", operation.CharacterId, runId }, state =>
        {
            var career = Own(state, operation);
            if (!state.Runs.TryGetValue(runId, out var run) || run.CharacterId != career.CharacterId || run.Mode != RunMode.Field)
                throw Error("field-run-unknown");
            if (career.ActiveRunId == runId)
            {
                run.Phase = RunPhase.Settled;
                run.Offers = null;
                run.Abilities.Clear();
                run.ExcludedAbilities.Clear();
                run.PendingChoices = 0;
                career.ActiveRunId = null;
            }
            return View(state, career);
        });

    private void CreditFieldCareerExperience(Career career, RunState run, long experience)
    {
        if (experience <= 0) return;
        AddEarnedExperienceToTrack(career, catalog.ProgressionTrack(run.JobId), experience);
        if (career.StudyJobId is { } study && study != catalog.ProgressionTrack(run.JobId)) AddExperienceToTrack(career, study, experience);
        RefreshOriginalKit(career, run);
    }

    /// <summary>Original kit (owner 2026-12-08): a level-up or a completed job quest during a field visit teaches the new actions at
    /// once, as in the original. Raises the run's permanent level / quest set and re-grants the kit; never lowers anything.</summary>
    private void RefreshOriginalKit(Career career, RunState run)
    {
        if (!run.OriginalKit || run.Phase != RunPhase.Active) return;
        var level = Level(career, run.JobId);
        if (run.LevelCap > 0) level = Math.Min(level, run.LevelCap);   // E24 (e24-dsas6, MEASURED): a kill's EXP lifted a synced run back to Lv44
        var quests = CompletedAbilityQuests(career);
        if (level <= run.PermanentLevelAtEntry && quests.IsSubsetOf(run.AbilityQuestsAtEntry)) return;
        run.PermanentLevelAtEntry = Math.Max(run.PermanentLevelAtEntry, level);
        run.AbilityQuestsAtEntry.UnionWith(quests);
        GrantOriginalKit(run);
    }

    /// <summary>Public refresh for hosts (e.g. after a quest completion outside the EXP path). Idempotent.</summary>
    public CharacterView RefreshOriginalKit(Operation operation) => store.Mutate(operation,
        new { kind = "refresh-original-kit", operation.CharacterId }, state =>
        {
            var career = Own(state, operation);
            if (career.ActiveRunId is { } id && state.Runs.TryGetValue(id, out var run)) RefreshOriginalKit(career, run);
            return View(state, career);
        });

    /// <summary>
    /// The original kit: core and role grants (ReconcileGrantedAbilities) plus every Active / Evolution ability of the job that has an
    /// Action sheet source and is permanently eligible (ClassJobLevel via MinPermanentLevel, the unlock quest via RequiredQuestId).
    /// An Evolution replaces its predecessors only when the original does (trait upgrades such as Thunder -> Thunder III); the
    /// ability's gameplay flag "originalKeepsReplaced": true marks the draft-only replacements (Fire IV / Blizzard IV coexist with
    /// Fire / Blizzard in the original). No Passive / Relic / Enhancement (draft-only), every rank 1, no slot limits.
    /// </summary>
    private void GrantOriginalKit(RunState run)
    {
        run.Offers = null;
        run.PendingChoices = 0;
        ReconcileGrantedAbilities(run);
        foreach (var ability in catalog.Abilities.Where(a => a.Category is AbilityCategory.Active or AbilityCategory.Evolution &&
                     a.SourceActionIds.Count > 0 && PermanentlyEligible(run, a))
                     .OrderBy(a => a.MinPermanentLevel).ThenBy(a => a.Id, StringComparer.Ordinal))
        {
            if (!OriginalUpgradeUnlocked(run, ability))
            {
                run.Abilities.Remove(ability.Id);
                continue;
            }
            run.Abilities.TryAdd(ability.Id, 1);
        }
        foreach (var ability in catalog.Abilities.Where(a => ReplacesOriginal(a) && run.Abilities.ContainsKey(a.Id)).ToArray())
            foreach (var replaced in ability.Replaces) run.Abilities.Remove(replaced);
        ReconcileGrantedAbilities(run);
    }

    public CharacterView AwardRunExperience(Operation operation, long amount, long careerExperience = 0) => store.Mutate(operation,
        new { kind = "run-experience", operation.CharacterId, amount, careerExperience }, state =>
        {
            var career = Own(state, operation);
            var run = ActiveRun(state, career);
            if (run.BuildId == ArtisanField.VisitId) throw Error("artisan-no-battle-reward");
            AwardExperience(run, amount, careerExperience);
            CollapseChoices(career, run);
            if (run.Mode == RunMode.Field) CreditFieldCareerExperience(career, run, careerExperience);
            return View(state, career);
        });

    public CharacterView AwardEnemyLoot(Operation operation, IReadOnlyList<EnemyLoot> loot) =>
        store.Mutate(operation, new { kind = "enemy-loot", operation.CharacterId, loot }, state =>
        {
            var career = Own(state, operation);
            var run = ActiveRun(state, career);
            if (run.BuildId == ArtisanField.VisitId) throw Error("artisan-no-battle-reward");
            foreach (var item in loot)
            {
                if (string.IsNullOrWhiteSpace(item.ItemId) || item.Quantity < 1 || item.Equipment && item.Quantity != 1)
                    throw Error("invalid-enemy-loot");
                if (item.Equipment)
                {
                    if (!career.OwnedEquipment.Add(item.ItemId)) continue;
                    if (catalog.NativeItems.Any(native=>native.Id==item.ItemId))
                        ReceiveItem(career,new(item.ItemId,item.Quantity));
                }
                else if (catalog.NativeItems.Any(native=>native.Id==item.ItemId))
                    ReceiveItem(career,new(item.ItemId,item.Quantity));
                else career.QuestItems[item.ItemId] = checked(career.QuestItems.GetValueOrDefault(item.ItemId) + item.Quantity);
                run.ObtainedLoot[item.ItemId] = checked(run.ObtainedLoot.GetValueOrDefault(item.ItemId) + item.Quantity);
            }
            return View(state, career);
        });

    private void AwardExperience(RunState run, long amount, long careerExperience)
    {
        if (amount < 0 || careerExperience < 0) throw Error("negative-experience");
        // Field visits credit career experience per kill (CreditFieldCareerExperience), never again at a settlement.
        if (run.Mode != RunMode.Field) run.EarnedCareerExperience = checked(run.EarnedCareerExperience + careerExperience);
        if (run.Mode is not (RunMode.Roguelike or RunMode.Field)) return;
        run.Experience = checked(run.Experience + amount);
        while (run.Level < 100 && run.Experience >= RunExperienceToNext(run.Level))
        {
            run.Experience -= RunExperienceToNext(run.Level);
            run.Level++;
            if (!run.OriginalKit) run.PendingChoices++;   // owner 2026-12-08: no draft offers for original-kit runs
        }
        EnsureOffers(run);
    }

    public OfferSet? GetOffers(string ownerId, string characterId) => store.Read(state =>
        RunForChoices(state, Own(state, ownerId, characterId)).Offers);

    public CharacterView Reroll(Operation operation, string offerId) => store.Mutate(operation,
        new { kind = "reroll", operation.CharacterId, offerId }, state =>
        {
            var career = Own(state, operation);
            var run = RunForChoices(state, career);
            var previous = RequireOffer(run, offerId);
            if (run.RerollsRemaining == 0) throw Error("no-rerolls");
            GenerateOffers(run, previous);
            if (run.Offers != previous) run.RerollsRemaining--;
            return View(state, career);
        });

    public CharacterView ExcludeAbility(Operation operation, string offerId, string abilityId) => store.Mutate(operation,
        new { kind = "exclude", operation.CharacterId, offerId, abilityId }, state =>
        {
            var career = Own(state, operation);
            var run = RunForChoices(state, career);
            var offers = RequireOffer(run, offerId);
            if (run.ExclusionsRemaining == 0) throw Error("no-exclusions");
            if (!offers.Options.Any(option => option.AbilityId == abilityId)) throw Error("ability-not-offered");
            if (run.Abilities.ContainsKey(abilityId)) throw Error("owned-ability-cannot-be-excluded");
            run.ExclusionsRemaining--;
            run.ExcludedAbilities.Add(abilityId);
            run.Offers = null;
            GenerateOffers(run);
            return View(state, career);
        });

    public CharacterView SelectAbility(Operation operation, string offerId, string abilityId,
        string? replacementAbilityId = null) => store.Mutate(operation,
        new { kind = "select-ability", operation.CharacterId, offerId, abilityId, replacementAbilityId }, state =>
        {
            var career = Own(state, operation);
            var run = RunForChoices(state, career);
            ApplyChoice(run, RequireOffer(run, offerId), abilityId, replacementAbilityId);
            CollapseChoices(career, run);
            return View(state, career);
        });

    /// <summary>
    /// No-chore defaults: with <see cref="Career.AutoPickChoices"/> on (the default) every pending choice except the newest is
    /// resolved at once by <see cref="ChoicePolicy"/> (the recommended build), so choices never stack up; the newest stays open
    /// for a one-key override until <see cref="ResolvePendingChoices"/> takes it (the client calls it after its countdown).
    /// Choices never pause combat.
    /// </summary>
    public CharacterView ResolvePendingChoices(Operation operation, bool includeNewest = true) => store.Mutate(operation,
        new { kind = "resolve-choices", operation.CharacterId, includeNewest }, state =>
        {
            var career = Own(state, operation);
            var run = RunForChoices(state, career);
            while (run.Offers is { } offer && run.PendingChoices > (includeNewest ? 0 : 1))
            {
                var pick = ChoicePolicy.Pick(catalog, catalog.Build(run.BuildId), offer);
                ApplyChoice(run, offer, pick.AbilityId, pick.ReplacementRequired ? pick.ReplaceableAbilityIds[0] : null);
            }
            return View(state, career);
        });

    /// <summary>
    /// AI companion setup from <see cref="CompanionPlanner"/>: the companion plays the planned job at the planned level
    /// (level sync to the leader, up or down; experience on that track restarts at 0 when the level changes). Companions need
    /// no job quest, so the planned job is unlocked directly. Only the server calls this, and only for companion careers.
    /// Skills then follow the same level rule as the player because the run reads this permanent level.
    /// </summary>
    public CharacterView ApplyCompanionPlan(Operation operation, CompanionPlan plan) => store.Mutate(operation,
        new { kind = "companion-plan", operation.CharacterId, plan.JobId, plan.Level, plan.GearRule }, state =>
        {
            var career = Own(state, operation);
            RequireOutsideRun(career);
            var job = catalog.Job(plan.JobId);
            if (hwProjected && (EntryJob(job.Id) || EntryJob(career.SelectedJobId))) throw Error("hw-entry-no-companion");
            if (job.IsArtisan || ArtisanCatalog.IsClass(career.SelectedJobId)) throw Error("artisan-no-companion");
            var level = Math.Clamp(plan.Level, 1, 100);
            if (job.BaseJobId is { } baseJob) career.UnlockedJobs.Add(baseJob);
            career.UnlockedJobs.Add(job.Id);
            var track = catalog.ProgressionTrack(job.Id);
            // Level sync raises a companion to the leader's level; it never takes away levels or experience the companion
            // earned itself (a companion above the leader keeps its own level).
            if (!career.Progress.TryGetValue(track, out var progress) || progress.Level < level)
                career.Progress[track] = new JobProgress { Level = level };
            // Visible weapon: the track's starter weapon (combat power comes from the leader under "mirror-leader").
            if (catalog.Job(track).CompanionWeapon is { } starter) career.OwnedEquipment.Add(starter);
            SelectJobEquipment(career, job.Id);
            return View(state, career);
        });

    public CharacterView SetAutoPickChoices(Operation operation, bool enabled) => store.Mutate(operation,
        new { kind = "auto-pick", operation.CharacterId, enabled }, state =>
        {
            var career = Own(state, operation);
            career.AutoPickChoices = enabled;
            return View(state, career);
        });

    /// <summary>Auto limit break (default on): the career setting and the active run's copy (the combat actor reads the run).</summary>
    public CharacterView SetAutoLimitBreak(Operation operation, bool enabled) => store.Mutate(operation,
        new { kind = "auto-limit-break", operation.CharacterId, enabled }, state =>
        {
            var career = Own(state, operation);
            career.AutoLimitBreak = enabled;
            if (career.ActiveRunId is { } runId && state.Runs.TryGetValue(runId, out var run)) run.AutoLimitBreak = enabled;
            return View(state, career);
        });

    private void CollapseChoices(Career career, RunState run)
    {
        if (!career.AutoPickChoices) return;
        while (run.Offers is { } offer && run.PendingChoices > 1)
        {
            var pick = ChoicePolicy.Pick(catalog, catalog.Build(run.BuildId), offer);
            ApplyChoice(run, offer, pick.AbilityId, pick.ReplacementRequired ? pick.ReplaceableAbilityIds[0] : null);
        }
    }

    private void ApplyChoice(RunState run, OfferSet offers, string abilityId, string? replacementAbilityId)
    {
        {
            var option = offers.Options.SingleOrDefault(option => option.AbilityId == abilityId)
                ?? throw Error("ability-not-offered");
            var ability = catalog.Ability(abilityId);
            if (!Eligible(run, ability)) throw Error("ability-no-longer-eligible");
            if (option.ReplacementRequired)
            {
                if (replacementAbilityId is null || !option.ReplaceableAbilityIds.Contains(replacementAbilityId))
                    throw Error("replacement-required");
                run.Abilities.Remove(replacementAbilityId);
            }
            else if (replacementAbilityId is not null) throw Error("replacement-not-required");
            ApplySelection(run, ability);
            ReconcileGrantedAbilities(run);
            if (ActiveSlotUsage(run) > run.ActiveSlots || PassiveSlotUsage(run) > run.PassiveSlots)
                throw Error("slot-overflow");
            run.PendingChoices--;
            run.ChoiceNumber++;
            run.Offers = null;
            EnsureOffers(run);
        }
    }

    public CharacterView RecordBossDefeat(Operation operation, string bossId, long careerExperience = 0,
        string? nextEncounterId = null, bool nextIsFinal = false) => store.Mutate(operation,
        new { kind = "boss-defeat", operation.CharacterId, bossId, careerExperience }, state =>
        {
            var career = Own(state, operation);
            var run = ActiveRun(state, career);
            if (!run.RequiredBossIds.Contains(bossId) || careerExperience < 0) throw Error("invalid-boss-reward");
            if (run.DefeatedBosses.Add(bossId))
            {
                run.EarnedCareerExperience = checked(run.EarnedCareerExperience + careerExperience);
                if (run.Mode == RunMode.Roguelike)
                {
                    if (!run.OriginalKit) run.PendingChoices++;   // owner 2026-12-08: no boss draft for original-kit runs
                    EnsureOffers(run);
                    if (run.DefeatedBosses.Count == 1 && run.RequiredBossIds.Count > 1 && nextEncounterId is { Length: > 0 })
                    {
                        run.Intermission = new(run.Id + ":intermission", "pending", nextEncounterId,
                            clock.GetUtcNow().AddSeconds(12).ToUnixTimeMilliseconds());
                        if (nextIsFinal) SetFinalIntermissionReward(run);
                    }
                }
            }
            if (run.RequiredBossIds.All(run.DefeatedBosses.Contains)) run.Phase = RunPhase.Completed;
            return View(state, career);
        });

    public CharacterView RestoreFinalIntermission(Operation operation, string finalEncounterId) => store.Mutate(operation,
        new { kind = "restore-final-intermission", operation.CharacterId, finalEncounterId }, state =>
        {
            var career = Own(state, operation);
            var run = ActiveRun(state,career);
            if (run.Intermission is {FinalEncounter:false, Status:"pending" or "trial"} choice &&
                choice.NextEncounterId == finalEncounterId) SetFinalIntermissionReward(run);
            return View(state,career);
        });

    private static void SetFinalIntermissionReward(RunState run)
    {
        var baseXp = run.ClearCareerExperience;
        run.Intermission = run.Intermission! with { FinalEncounter = true,
            FinalBonusCareerXp = baseXp / 4 + (baseXp % 4 == 0 ? 0 : 1) };
    }

    public CharacterView ChooseIntermission(Operation operation, string choiceId, string option) => store.Mutate(operation,
        new { kind = "intermission", operation.CharacterId, choiceId, option }, state =>
        {
            var career = Own(state, operation);
            var run = ActiveRun(state, career);
            var choice = run.Intermission;
            if (option is not ("safe" or "trial")) throw Error("invalid-intermission-option");
            if (run.Mode != RunMode.Roguelike || choice?.Id != choiceId) throw Error("intermission-unavailable");
            if (choice.Status != "pending") throw Error("intermission-closed");
            ApplyIntermission(run, option == "safe" || clock.GetUtcNow().ToUnixTimeMilliseconds() >= choice.DeadlineUtcMs ? "safe" : "trial");
            return View(state, career);
        });

    // Only the authority may send a timeout, qualifying hit/down, or encounter clear.
    public CharacterView ResolveIntermission(Operation operation, string encounterId, string outcome) => store.Mutate(operation,
        new { kind = "resolve-intermission", operation.CharacterId, encounterId, outcome }, state =>
        {
            var career = Own(state, operation);
            var run = ActiveRun(state, career);
            var choice = run.Intermission;
            if (choice?.NextEncounterId != encounterId || run.Mode != RunMode.Roguelike) throw Error("intermission-unavailable");
            if (outcome is not ("timeout" or "hit" or "clear")) throw Error("invalid-intermission-outcome");
            if (outcome == "timeout" && clock.GetUtcNow().ToUnixTimeMilliseconds() < choice.DeadlineUtcMs)
                throw Error("intermission-still-open");
            if (choice.Status == "pending") ApplyIntermission(run, "safe");
            else if (choice.Status == "trial" && outcome != "timeout")
                ApplyIntermission(run, outcome == "clear" ? "succeeded" : "failed");
            return View(state, career);
        });

    private void ApplyIntermission(RunState run, string status)
    {
        run.Intermission = run.Intermission! with { Status = status };
        if (status == "safe") run.RerollsRemaining++;
        if (status == "succeeded" && !run.Intermission.FinalEncounter && !run.OriginalKit)
        {
            run.PendingChoices++;
            EnsureOffers(run);
        }
    }

    public CharacterView FailRun(Operation operation) => store.Mutate(operation,
        new { kind = "fail-run", operation.CharacterId }, state =>
        {
            var career = Own(state, operation);
            var run = ActiveRun(state, career);
            run.Phase = RunPhase.Failed;
            if (run.Intermission is {Status:"trial"}) ApplyIntermission(run,"failed");
            if (run.Intermission is {Status:"pending"}) ApplyIntermission(run,"safe");
            return View(state, career);
        });

    public Settlement SettleRun(Operation operation, string runId) => store.Mutate(operation,
        new { kind = "settle-run", operation.CharacterId, runId }, state =>
        {
            var career = Own(state, operation);
            if (state.Settlements.TryGetValue(runId, out var existing))
            {
                if (existing.CharacterId != career.CharacterId) throw Error("run-owner-mismatch");
                return existing;
            }
            if (career.ActiveRunId != runId || !state.Runs.TryGetValue(runId, out var run)) throw Error("run-not-active");
            if (run.Phase is not (RunPhase.Completed or RunPhase.Failed)) throw Error("run-not-finished");
            var cleared = run.Phase == RunPhase.Completed;
            var bonus = cleared && run.Intermission is { Status:"succeeded", FinalEncounter:true } final ? final.FinalBonusCareerXp : 0;
            var experience = checked(run.EarnedCareerExperience + (cleared ? run.ClearCareerExperience : 0) + bonus);
            var previousLevel = Level(career, run.JobId);
            AddCareerExperience(career, run.JobId, experience);
            var permanentLevel = Level(career, run.JobId);
            var job = catalog.Job(run.JobId);
            var newlyEligible = catalog.Abilities.Where(a => a.MinPermanentLevel > previousLevel &&
                    PermanentlyEligible(job, permanentLevel, run.AbilityQuestsAtEntry, a) && a.IsPoolAbility && draftSupported(a) &&
                    (job.DraftPoolIds is null || job.DraftPoolIds.Contains(a.Id)))
                .OrderBy(a => a.MinPermanentLevel).ThenBy(a => a.Id, StringComparer.Ordinal).Select(a => a.Id).ToArray();
            if (career.StudyJobId is { } study && study!=catalog.ProgressionTrack(run.JobId))
                AddExperienceToTrack(career,study,experience);
            if (cleared) career.DungeonClears[run.DungeonId] = career.DungeonClears.GetValueOrDefault(run.DungeonId) + 1;
            if (cleared)
                foreach (var quest in catalog.JobQuests.Where(q => q.RequiredRouteId==run.DungeonId && q.BaseJobId==run.JobId))
                    if (career.JobQuests.GetValueOrDefault(quest.QuestId) is {Status:"active"} progress)
                        progress.Status = "ready";
            var result = new Settlement(run.Id, career.CharacterId, run.JobId, run.DungeonId, cleared,
                experience, permanentLevel, run.Level, run.ChoiceNumber,
                run.ObtainedLoot.Count == 0 ? null : new SortedDictionary<string, int>(run.ObtainedLoot,StringComparer.Ordinal),bonus,
                newlyEligible.Length == 0 ? null : newlyEligible);
            state.Settlements.Add(run.Id, result);
            career.LastSettlementRunId = run.Id;
            run.Phase = RunPhase.Settled;
            run.Offers = null;
            run.Abilities.Clear();
            run.ExcludedAbilities.Clear();
            run.PendingChoices = 0;
            career.ActiveRunId = null;
            return result;
        });

    public static long CareerExperienceToNext(int level) => checked(100L * level);
    public static long RunExperienceToNext(int level) => checked(20L + (level - 1) * 10L);
    public int PermanentLevel(Career career, string jobId) => Level(career, jobId);

    private void AddCareerExperience(Career career, string jobId, long amount)
    {
        var track = catalog.ProgressionTrack(jobId);
        AddExperienceToTrack(career,track,amount);
    }

    private void AddExperienceToTrack(Career career,string track,long amount)
    {
        if (!career.Progress.TryGetValue(track, out var progress)) career.Progress.Add(track, progress = new JobProgress());
        progress.Experience = checked(progress.Experience + amount);
        // Keep earned XP on the track. Do not promote a projected job beyond its verified stat band.
        var reviewedCap = hwProjected && EntryJob(track) ? 50 : 100;
        while (progress.Level < reviewedCap && progress.Experience >= CareerExperienceToNext(progress.Level))
        {
            progress.Experience -= CareerExperienceToNext(progress.Level);
            progress.Level++;
        }
    }

    private int Level(Career career, string jobId) => career.Progress.GetValueOrDefault(catalog.ProgressionTrack(jobId))?.Level ?? 1;
    private (string Name, CharacterAppearance Appearance) ValidatePresentation(string displayName, CharacterAppearance appearance)
    {
        if (displayName is null) throw Error("invalid-character-name");
        if (appearance is null) throw Error("invalid-appearance");
        var name = displayName.Trim();
        if (name.Length is < 1 or > 32 || name.Any(char.IsControl)) throw Error("invalid-character-name");
        if (appearanceOptions!=null && !appearanceOptions.Supports(appearance))
            throw Error("appearance-asset-unavailable");
        if (!System.Text.RegularExpressions.Regex.IsMatch(appearance.ModelRaceCode ?? "", @"\Ac[0-9]{4}\z") ||
            appearance.FaceId is <1 or >9999 || appearance.HairId is <1 or >9999 ||
            !double.IsFinite(appearance.Height) || appearance.Height is < 0 or > 1)
            throw Error("invalid-appearance");
        foreach (var color in new[] { appearance.SkinTone, appearance.HairColor, appearance.EyeColor })
            if (!System.Text.RegularExpressions.Regex.IsMatch(color ?? "", @"\A#[0-9a-fA-F]{6}\z")) throw Error("invalid-appearance-color");
        if (appearance.HairHighlightColor is { } highlight &&
            (!System.Text.RegularExpressions.Regex.IsMatch(highlight, @"\A#[0-9a-fA-F]{6}\z") ||
             (appearanceOptions!=null && appearanceOptions.HairHighlightColors?.Contains(highlight,StringComparer.OrdinalIgnoreCase)!=true)))
            throw Error("invalid-appearance-color");
        return (name, appearance);
    }
    private static RuleException Error(string code) => new(code, code.Replace('-', ' '));
    private static Career Own(SaveState state, Operation operation) => Own(state, operation.OwnerId, operation.CharacterId);
    private static Career Own(SaveState state, string ownerId, string characterId)
    {
        if (!state.Careers.TryGetValue(characterId, out var career)) throw Error("unknown-character");
        if (career.OwnerId != ownerId) throw Error("character-owner-mismatch");
        return career;
    }
    private static void RequireOutsideRun(Career career)
    {
        if (career.ActiveRunId is not null) throw Error("career-change-during-run");
    }
    /// <summary>Non-identity career operations (equipment, quests, appearance, wind currents) stay available on a field visit.</summary>
    private static void RequireOutsideRunOrField(SaveState state, Career career)
    {
        if (career.ActiveRunId is not null && !InFieldRun(state, career)) throw Error("career-change-during-run");
    }
    private static bool InFieldRun(SaveState state, Career career) =>
        career.ActiveRunId is { } id && state.Runs.TryGetValue(id, out var run) && run.Mode == RunMode.Field && run.Phase == RunPhase.Active;
    internal static bool FieldVisit(SaveState state, Career career) => InFieldRun(state, career);
    private static RunState ActiveRun(SaveState state, Career career)
    {
        if (career.ActiveRunId is null || !state.Runs.TryGetValue(career.ActiveRunId, out var run)) throw Error("no-active-run");
        if (run.Phase != RunPhase.Active) throw Error("run-not-active");
        return run;
    }
    private static RunState RunForChoices(SaveState state, Career career)
    {
        if (career.ActiveRunId is null || !state.Runs.TryGetValue(career.ActiveRunId, out var run)) throw Error("no-active-run");
        if (run.Phase is not (RunPhase.Active or RunPhase.Completed)) throw Error("run-not-active");
        return run;
    }
    private static CharacterView View(SaveState state, Career career, bool writing = true) => new(career,
        career.ActiveRunId is null ? null : state.Runs[career.ActiveRunId], state.Revision + (writing ? 1 : 0));
    private static OfferSet RequireOffer(RunState run, string offerId)
    {
        if (run.Mode is not (RunMode.Roguelike or RunMode.Field) || run.PendingChoices <= 0 || run.Offers is null || run.Offers.Id != offerId)
            throw Error("stale-or-missing-offer");
        return run.Offers;
    }

    // AI companions are exempt from class/job quests (not from levels): every quest gate counts as done for them.
    // A quest counts as done from either quest path: the rules job-quest chain (UnlockFlags jobquest.N) or the original client route (ClientQuests.Completed).
    // A passive may be the only reward of its quest. Include the currently loaded kits even when no action shares that gate.
    private IEnumerable<int> SkillGateQuestIds() => catalog.Abilities.Select(a => a.RequiredQuestId)
        .Concat(catalog.Kits.Values.SelectMany(kit => kit.Traits).Select(t => t.RequiredQuestId))
        .Where(id => id > 0).Distinct();

    private HashSet<int> CompletedAbilityQuests(Career career)
    {
        var verifiedOnly = GuardedEntryJob(career.SelectedJobId);
        return SkillGateQuestIds().Where(id => verifiedOnly ? EntryPaid(career,id) :
            IsCompanion(career) || AbilityQuestDone(career, id) || InterimSatisfied(id)).ToHashSet();
    }

    /// <summary>A gate quest is done from either quest path: the rules job-quest chain (UnlockFlags jobquest.N) or the original client route (ClientQuests.Completed).</summary>
    internal static bool AbilityQuestDone(Career career, int questId) =>
        career.UnlockFlags.Contains("jobquest." + questId) || career.ClientQuests?.Completed.Contains(questId) == true;

    /// <summary>
    /// E23 OF_QUEST_LOCK_INTERIM (改編 / implementation_choice, default on, original-kit runs only): a gate quest that is NOT yet playable on the
    /// original route (absent from the attached quest data, data/original-client/quests/playable.json) counts as satisfied, so the owner is not left
    /// without a skill that the route cannot teach yet. It switches off per quest by itself once that quest is in the playable data. Every use is
    /// listed in evidence/jobs/quest-lock-interim.json (RunService.QuestLockInterimList). Remove when every gate quest is playable.
    /// </summary>
    public bool QuestLockInterim { get; set; } = Environment.GetEnvironmentVariable("OF_QUEST_LOCK_INTERIM") != "0";
    internal bool InterimSatisfied(int questId) => QuestLockInterim && OriginalKitRuns && !QuestPlayable(questId);
    /// <summary>E24: "playable" for the interim lock = reachable on this route (QuestCatalog.Reachable: listed, capabilities served, chain
    /// reachable), no longer bare playable.json membership: the E24 general list holds quests the front does not offer yet.</summary>
    public bool QuestPlayable(int questId) => questRules?.Catalog.Reachable(questId) ?? false;

    /// <summary>Gate quests unreachable on the original route. Trait-only gates have an empty ability list.</summary>
    public List<(int QuestId, List<string> AbilityIds)> QuestLockInterimList()
    {
        var skills = catalog.Abilities.Where(a => a.RequiredQuestId > 0).ToLookup(a => a.RequiredQuestId, a => a.Id);
        return SkillGateQuestIds().Where(id => !QuestPlayable(id)).OrderBy(id => id)
            .Select(id => (id, skills[id].OrderBy(x => x, StringComparer.Ordinal).ToList())).ToList();
    }
    internal static bool IsCompanion(Career career) =>
        career.OwnerId.StartsWith("companions-", StringComparison.Ordinal) && career.CharacterId.StartsWith("companion-", StringComparison.Ordinal);

    private bool PermanentlyEligible(RunState run, AbilityDefinition ability) =>
        PermanentlyEligible(catalog.Job(run.JobId), run.PermanentLevelAtEntry, run.AbilityQuestsAtEntry, ability);

    /// <summary>The permanent eligibility rule (level, quest gate, job kit) shared by draft, loadout and checks.</summary>
    public static bool PermanentlyEligible(JobDefinition job, int level, IReadOnlySet<int> quests, AbilityDefinition ability)
    {
        return (ability.RequiredQuestId == 0 || quests.Contains(ability.RequiredQuestId)) && ability.MinPermanentLevel <= level &&
            job.CanUseClassSkill(ability) &&
            // An empty allowed list never means "allow everything"; the catalog validation rejects such jobs.
            (job.AllowedSkillIds.Contains(ability.Id) ||
             job.CoreAbilityIds.Contains(ability.Id) || job.RequiredRoleAbilityIds.Contains(ability.Id));
    }

    private void SetStartingAbilities(RunState run, IEnumerable<string> starting)
    {
        ReconcileGrantedAbilities(run);
        var requested = starting.Distinct(StringComparer.Ordinal).ToArray();
        var fixedIds = run.Mode==RunMode.FixedChallenge ? requested.ToHashSet(StringComparer.Ordinal) : null;
        foreach (var id in requested)
        {
            // Skills open by level: a build's recommended starting skill that the character has not reached yet is skipped,
            // never granted early. Fixed challenges keep failing loudly.
            if (fixedIds is null && !PermanentlyEligible(run, catalog.Ability(id))) continue;
            if (fixedIds is null) AddStartingAbility(run,catalog.Ability(id));
            else AddFixedAbility(run,catalog.Ability(id),fixedIds);
        }
        ReconcileGrantedAbilities(run);
        if (ActiveSlotUsage(run)>run.ActiveSlots || PassiveSlotUsage(run)>run.PassiveSlots)
            throw Error("starting-loadout-overflow");
    }

    private void AddStartingAbility(RunState run, AbilityDefinition ability)
    {
        if (!PermanentlyEligible(run, ability)) throw Error("starting-ability-locked");
        if (run.Abilities.ContainsKey(ability.Id)) return;
        if (!PrerequisitesSatisfied(run, ability))
            throw Error("starting-ability-prerequisite");
        foreach (var replaced in ability.Replaces)
            if (!run.Abilities.ContainsKey(replaced)) throw Error("starting-evolution-prerequisite");
        ApplySelection(run, ability);
    }

    private void AddFixedAbility(RunState run, AbilityDefinition ability, HashSet<string> requestedIds)
    {
        if (run.Abilities.ContainsKey(ability.Id)) return;
        if (run.Abilities.Keys.Select(catalog.Ability).Any(owned => owned.Family == ability.Family && owned.Rank > ability.Rank)) return;
        foreach (var required in ability.RequiresAll.Concat(ability.RequiredRanks.Keys).Concat(ability.Replaces).Distinct(StringComparer.Ordinal))
        {
            if (run.Abilities.ContainsKey(required)) continue;
            if (!ability.Replaces.Contains(required) && !requestedIds.Contains(required)) throw Error("fixed-ability-prerequisite");
            AddFixedAbility(run, catalog.Ability(required), requestedIds);
        }
        if (ability.RequiresAny.Count > 0 && !ability.RequiresAny.Any(run.Abilities.ContainsKey))
        {
            var required = ability.RequiresAny.FirstOrDefault(requestedIds.Contains) ?? throw Error("fixed-ability-prerequisite");
            AddFixedAbility(run, catalog.Ability(required), requestedIds);
        }
        foreach (var required in ability.RequiredRanks)
        {
            var prerequisite = catalog.Ability(required.Key);
            if (required.Value > prerequisite.MaxRank) throw Error("fixed-ability-prerequisite-rank");
            run.Abilities[required.Key] = Math.Max(run.Abilities[required.Key], required.Value);
        }
        AddStartingAbility(run, ability);
    }

    private void ApplySelection(RunState run, AbilityDefinition ability)
    {
        if (ability.Category == AbilityCategory.Enhancement)
        {
            if (ability.Enhances is null) throw Error("enhancement-target-missing");
            var target = catalog.Ability(ability.Enhances);
            if (!run.Abilities.ContainsKey(target.Id) || run.Abilities[target.Id] >= target.MaxRank) throw Error("enhancement-target-invalid");
            run.Abilities[target.Id]++;
            return;
        }
        foreach (var replaced in ability.Replaces) run.Abilities.Remove(replaced);
        run.Abilities[ability.Id] = run.Abilities.GetValueOrDefault(ability.Id) + 1;
    }

    private int ActiveSlotUsage(RunState run) => run.Abilities.Sum(pair => catalog.Ability(pair.Key).UsesActiveSlot ? catalog.Ability(pair.Key).EffectiveSlotCost : 0);
    private int PassiveSlotUsage(RunState run) => run.Abilities.Sum(pair => catalog.Ability(pair.Key).UsesPassiveSlot ? catalog.Ability(pair.Key).EffectiveSlotCost : 0);

    private bool Eligible(RunState run, AbilityDefinition ability)
    {
        if (!ability.IsPoolAbility || !draftSupported(ability) || !PermanentlyEligible(run, ability) || run.ExcludedAbilities.Contains(ability.Id)) return false;
        // With curated job data applied, only the reviewed draft pool is offered.
        if (catalog.Job(run.JobId).DraftPoolIds is { } pool && !pool.Contains(ability.Id)) return false;
        if (!PrerequisitesSatisfied(run, ability)) return false;
        if (ability.Replaces.Any(id => !run.Abilities.ContainsKey(id))) return false;
        if (run.Abilities.GetValueOrDefault(ability.Id) >= ability.MaxRank) return false;
        if (run.Abilities.Keys.Select(catalog.Ability).Any(owned => owned.Family == ability.Family && owned.Rank > ability.Rank)) return false;
        if (ability.Category == AbilityCategory.Enhancement)
            return ability.Enhances is not null && run.Abilities.TryGetValue(ability.Enhances, out var rank) && rank < catalog.Ability(ability.Enhances).MaxRank;
        return Option(run, ability) is not null;
    }

    private OfferOption? Option(RunState run, AbilityDefinition ability)
    {
        var usage = ability.UsesActiveSlot ? ActiveSlotUsage(run) : PassiveSlotUsage(run);
        var capacity = ability.UsesActiveSlot ? run.ActiveSlots : run.PassiveSlots;
        var added = run.Abilities.ContainsKey(ability.Id) ? 0 : ability.EffectiveSlotCost;
        var recovered = ability.Replaces.Sum(id => catalog.Ability(id).EffectiveSlotCost);
        if (usage + added - recovered <= capacity)
            return TransitionPreservesDependencies(run, ability, null) ? new OfferOption(ability.Id, false, []) : null;
        var protectedIds = catalog.Job(run.JobId).CoreAbilityIds.Concat(catalog.Job(run.JobId).RequiredRoleAbilityIds).ToHashSet(StringComparer.Ordinal);
        var replaceable = run.Abilities.Keys.Where(id => !protectedIds.Contains(id) && !ability.Replaces.Contains(id))
            .Where(id => ability.UsesActiveSlot ? catalog.Ability(id).UsesActiveSlot : catalog.Ability(id).UsesPassiveSlot)
            .Where(id => usage + added - recovered - catalog.Ability(id).EffectiveSlotCost <= capacity)
            .Where(id => !ability.RequiresAll.Contains(id) && !ability.RequiredRanks.ContainsKey(id))
            .Where(id => ability.RequiresAny.Count == 0 || ability.RequiresAny.Any(other => other != id && run.Abilities.ContainsKey(other)))
            .Where(id => TransitionPreservesDependencies(run, ability, id)).ToList();
        return replaceable.Count == 0 ? null : new OfferOption(ability.Id, true, replaceable);
    }

    private void EnsureOffers(RunState run)
    {
        if (run.PendingChoices > 0 && run.Offers is null) GenerateOffers(run);
    }

    private static bool PrerequisitesSatisfied(RunState run, AbilityDefinition ability) =>
        ability.RequiresAll.All(run.Abilities.ContainsKey) &&
        (ability.RequiresAny.Count == 0 || ability.RequiresAny.Any(run.Abilities.ContainsKey)) &&
        ability.RequiredRanks.All(pair => run.Abilities.GetValueOrDefault(pair.Key) >= pair.Value);

    private bool TransitionPreservesDependencies(RunState run, AbilityDefinition selected, string? replacement)
    {
        var future = new Dictionary<string, int>(run.Abilities, StringComparer.Ordinal);
        foreach (var id in selected.Replaces) future.Remove(id);
        if (replacement is not null) future.Remove(replacement);
        future[selected.Id] = future.GetValueOrDefault(selected.Id) + 1;
        var conditionalGrants = catalog.Job(run.JobId).CoreAbilityIds
            .Concat(catalog.Job(run.JobId).RequiredRoleAbilityIds).ToHashSet(StringComparer.Ordinal);
        foreach (var id in future.Keys)
        {
            if (conditionalGrants.Contains(id)) continue;
            var ability = catalog.Ability(id);
            if (!ability.RequiresAll.Where(required => !ability.Replaces.Contains(required)).All(future.ContainsKey)) return false;
            if (ability.RequiresAny.Count > 0 && !ability.RequiresAny.Any(required => future.ContainsKey(required) || ability.Replaces.Contains(required))) return false;
            if (!ability.RequiredRanks.Where(pair => !ability.Replaces.Contains(pair.Key)).All(pair => future.GetValueOrDefault(pair.Key) >= pair.Value)) return false;
        }
        return true;
    }

    private void ReconcileGrantedAbilities(RunState run)
    {
        var job = catalog.Job(run.JobId);
        var granted = job.CoreAbilityIds.Concat(job.RequiredRoleAbilityIds).Distinct(StringComparer.Ordinal).ToList();
        // The catalog is acyclic. Iterate to a fixed point so authored ordering
        // cannot grant an unusable dependent tactical or hide a valid one.
        for (var pass = 0; pass <= granted.Count; pass++)
        {
            var changed = false;
            foreach (var id in granted)
            {
                var ability = catalog.Ability(id);
                var eligible = PermanentlyEligible(run, ability) && PrerequisitesSatisfied(run, ability);
                if (eligible && !run.Abilities.ContainsKey(id)) { run.Abilities[id] = 1; changed = true; }
                if (!eligible && run.Abilities.Remove(id)) changed = true;
            }
            if (!changed) return;
        }
        throw Error("granted-ability-cycle");
    }

    private void GenerateOffers(RunState run, OfferSet? previous = null)
    {
        var candidates = catalog.Abilities.Where(ability => Eligible(run, ability)).OrderBy(ability => ability.Id, StringComparer.Ordinal).ToList();
        var previousIds = previous?.Options.Select(option => option.AbilityId).ToHashSet(StringComparer.Ordinal);
        if (previous != null && candidates.All(ability => previousIds!.Contains(ability.Id)))
        {
            previous.HasRerollAlternatives = false;
            return;
        }
        if (candidates.Count == 0)
        {
            // Exhausted pools do not create unusable choices or block the adventure.
            run.PendingChoices = 0;
            run.Offers = null;
            return;
        }
        var build = catalog.Build(run.BuildId);
        var chosen = new List<AbilityDefinition>();
        List<AbilityDefinition> PreferFresh(List<AbilityDefinition> available)
        {
            if (previousIds == null) return available;
            var fresh = available.Where(ability => !previousIds.Contains(ability.Id)).ToList();
            return fresh.Count > 0 ? fresh : available;
        }
        if (run.OffersWithoutPreferred >= 2)
        {
            var preferred = candidates.Where(build.Prefers).ToList();
            // Do not let a repeated pity card occupy the only family with a new alternative.
            if (previousIds != null)
                preferred.RemoveAll(ability => previousIds.Contains(ability.Id) &&
                    !candidates.Any(other => !previousIds.Contains(other.Id) && other.Family != ability.Family));
            if (preferred.Count > 0) chosen.Add(Pick(run, PreferFresh(preferred), build));
        }
        while (chosen.Count < 3)
        {
            var available = candidates.Where(candidate => chosen.All(selected => selected.Family != candidate.Family)).ToList();
            if (available.Count == 0) break;
            chosen.Add(Pick(run, PreferFresh(available), build));
        }
        run.OffersWithoutPreferred = chosen.Any(build.Prefers) ? 0 : run.OffersWithoutPreferred + 1;
        run.Offers = new OfferSet { Id = run.Id + ":offers:" + run.ChoiceNumber + ":" + run.RandomState,
            HasRerollAlternatives = candidates.Any(candidate => chosen.All(selected => selected.Id != candidate.Id)),
            RunLevel = run.Level, Options = chosen.Select(ability => Option(run, ability)!).ToList() };
    }

    private static AbilityDefinition Pick(RunState run, List<AbilityDefinition> candidates, BuildDefinition build)
    {
        // Choose a family before its members so extra unlocked variants in one
        // family cannot crowd every offer out of the pool at high career levels.
        var families = candidates.GroupBy(ability => ability.Family).ToList();
        var total = families.Sum(group => group.Max(ability => ability.Weight * (build.Prefers(ability) ? 4.0 : 1.0)));
        var choice = NextRandom(run) * total;
        var selected = families[^1];
        foreach (var group in families)
        {
            choice -= group.Max(ability => ability.Weight * (build.Prefers(ability) ? 4.0 : 1.0));
            if (choice < 0) { selected = group; break; }
        }
        var members = selected.ToList();
        return members[(int)(NextRandom(run) * members.Count)];
    }

    private static double NextRandom(RunState run)
    {
        var value = run.RandomState;
        value ^= value >> 12;
        value ^= value << 25;
        value ^= value >> 27;
        run.RandomState = value;
        var product = unchecked(value * 2685821657736338717UL);
        return (product >> 11) * (1.0 / (1UL << 53));
    }
}
