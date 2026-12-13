        // Validate against an isolated job and detached brackets. ValidateSpec mutates
        // entry.Parsed even for retained brackets; a shallow copy would leak on failure.
        static T Copy<T>(T value) => JsonSerializer.SerializeToElement(value, Json.Options).Deserialize<T>(Json.Options)!;
        var current = catalog.Job("WHM");
        var job = Copy(current);
        var staged = new SkillCatalog
        {
            SchemaVersion = catalog.SchemaVersion,
            Jobs = catalog.Jobs.Select(j => j == current ? job : j).ToList(),
            Abilities = [.. catalog.Abilities],
            Builds = catalog.Builds, JobQuests = catalog.JobQuests, JobQuestIndex = catalog.JobQuestIndex,
            QuestRewards = catalog.QuestRewards, NativeItems = catalog.NativeItems
        };
        var errors = new List<string>();
        var used = new HashSet<string>();
        foreach (var a in fragment.ReplaceAbilities)
        {
            var index = staged.Abilities.FindIndex(x => x.Id == a.Id);
            if (index < 0 || !used.Add(a.Id) || !a.Id.StartsWith("whm.", StringComparison.Ordinal))
                errors.Add("E-e28-whm-replace " + a.Id);
            else staged.Abilities[index] = a;
        }
        foreach (var a in fragment.Abilities)
        {
            if (staged.Abilities.Any(x => x.Id == a.Id)) errors.Add("E-e28-whm-dup " + a.Id);
            else staged.Abilities.Add(a);
        }
        if (errors.Count != 0) throw new JobDataException(errors);
        foreach (var id in fragment.AllowedAdd)
            if (!job.AllowedSkillIds.Contains(id)) job.AllowedSkillIds.Add(id);
        var resources = new List<ResourceDefinition>(kit.Resources);
        foreach (var r in fragment.Resources)
            if (resources.All(x => x.Id != r.Id)) resources.Add(r);
        foreach (var v in fragment.LevelValues)
        {
            var levels = new SortedList<int, double>();
            foreach (var (level, value) in v.ByLevel)
                if (!int.TryParse(level, out var n) || n is < 1 or > 100 || !double.IsFinite(value) || !levels.TryAdd(n, value))
                    errors.Add("E-e28-whm-level " + level);
            if (string.IsNullOrWhiteSpace(v.Key) || !staged.Abilities.Any(a => a.Id == v.AbilityId))
                errors.Add("E-e28-whm-binding " + v.AbilityId);
            else staged.SetLevelValues("WHM", v.AbilityId, v.Key, levels);
        }
        if (overlay.OverlayRange is not [30, 100]) errors.Add("E-e28-whm-range");
        var expect = 30;
        foreach (var b in overlay.Brackets.OrderBy(b => b.FromLevel))
        {
            if (b.FromLevel != expect || b.ToLevel < b.FromLevel || b.ToLevel > 100)
                errors.Add("E-e28-whm-bracket " + b.FromLevel);
            expect = b.ToLevel + 1;
        }
        if (expect != 101) errors.Add("E-e28-whm-bracket missing Lv100");
        if (errors.Count > 0) throw new JobDataException(errors);
        var kept = Copy((kit.Spec?.Brackets ?? []).Where(b => b.ToLevel < 30 || b.FromLevel > 100).ToList());
        var merged = new SpecRotationFile
        {
            SchemaVersion = 1, Job = "WHM", Rule = (kit.Spec?.Rule is { } tag ? tag + " + " : "") + "e28-kit-WHM-v1",
            Note = kit.Spec?.Note, Brackets = kept.Concat(overlay.Brackets).OrderBy(b => b.FromLevel).ToList()
        };
        try { staged.Validate(); }
        catch (Exception e) when (e is InvalidDataException or RuleException)
        { throw new JobDataException(["E-e28-whm-catalog " + e.Message]); }
        errors.AddRange(StrategyConditions.ValidateSpec(staged, job, merged).Select(e => "WHM e28: " + e));
        if (errors.Count != 0) throw new JobDataException(errors);

        // Single-threaded loader. No remaining file access, parsing or validation.
        catalog.Abilities.Clear();
        catalog.Abilities.AddRange(staged.Abilities);
        current.AllowedSkillIds.Clear();
        current.AllowedSkillIds.AddRange(job.AllowedSkillIds);
        kit.Resources.Clear();
        kit.Resources.AddRange(resources);
        foreach (var (k, keys) in staged.LevelValueTables)
            foreach (var (key, levels) in keys) catalog.SetLevelValues(k.Job, k.Ability, key, levels);
        kit.Spec = merged;
        return true;
    }
}
