namespace Reimagined.Runs;

public sealed partial class RunService
{
    private static bool RequiresArtisanTool(Career career, string target) =>
        ArtisanCatalog.IsClass(career.SelectedJobId) || ArtisanCatalog.IsClass(target);

    /// <summary>Guild ids stay eligible throughout the introduction, including after a relog.
    /// This front-facing filter grants nothing and does not replace the per-operation checks.</summary>
    public int[] ArtisanEligible(Operation operation) => store.Read(state =>
    {
        var career = Own(state, operation);
        if (!QuestCatalog.DohEnabled || catalog.Artisans is not { } artisans || questRules == null ||
            Environment.GetEnvironmentVariable("OF_DOH_INTRO") != "1") return Array.Empty<int>();
        return artisans.Classes.Where(a => questRules.Catalog.Find(a.GuildQuest) is { } guild &&
            ArtisanQuestBlock(career, guild) == null && career.ClientQuests?.Completed.Contains(a.IntroQuest) != true)
            .Select(a => a.GuildQuest).Order().ToArray();
    });

    private string? ArtisanQuestBlock(Career career, QuestDef quest)
    {
        if (catalog.Artisans?.HandIn(quest.Id) is { } handIn) return ArtisanHandInBlock(career, handIn, quest);
        if (catalog.Artisans?.Introduction(quest.Id) is not { } entry) return null;
        if (!QuestCatalog.DohEnabled || !ReferenceEquals(entry.Quest, quest)) return "artisan-quest-unverified";
        // Match the existing armoury gate. On the original route the class quest may only
        // have been recorded in ClientQuests, so require its paid completion there.
        if (!career.UnlockFlags.Contains("armoury") &&
            !catalog.JobQuests.Any(q => q.Kind == "class" && q.RequiredLevel == 10 && !q.QualificationOnly &&
                (career.JobQuests.GetValueOrDefault(q.QuestId)?.Status == "completed" ||
                 career.ClientQuests?.Completed.Contains(q.QuestId) == true && career.RewardedQuestIds.Contains(q.QuestId))))
            return "armoury-not-unlocked";
        var job = entry.Class;
        if (career.UnlockedJobs.Contains(job.Job.Id) || career.RewardedQuestIds.Contains(job.IntroQuest))
            return "artisan-already-enrolled";
        if (quest.Id == job.GuildQuest) return null;
        if (career.ClientQuests?.Completed.Contains(job.GuildQuest) != true) return "artisan-guild-required";
        return quest.Rewards.Items.Any(r => items?.Find(r.ItemId) is null) ? "artisan-reward-unavailable" : null;
    }

    // Called in QuestCompleteCore, only after every reward was accepted on the staged inventory.
    private void RecordArtisanEnrollment(Career career, QuestDef q)
    {
        if (catalog.Artisans?.Introduction(q.Id) is not { } entry || q.Id != entry.Class.IntroQuest) return;
        career.UnlockedJobs.Add(entry.Class.Job.Id);
        career.Progress.TryAdd(entry.Class.Job.Id, new JobProgress());
    }

    private static (int Container, int Slot, int Item)? MainHandSource(InventoryRequest r)
    {
        if (r.Op is "move" or "exchange" && r.DstContainer == InvContainers.Equipped && r.DstSlot == 0)
            return (r.SrcContainer, r.SrcSlot, r.SrcItem);
        if (r.Op == "exchange" && r.SrcContainer == InvContainers.Equipped && r.SrcSlot == 0)
            return (r.DstContainer, r.DstSlot, r.DstItem);
        return null;
    }

    public static bool TouchesMainHand(InventoryRequest r) =>
        r.SrcContainer == InvContainers.Equipped && r.SrcSlot == 0 ||
        r.DstContainer == InvContainers.Equipped && r.DstSlot == 0;

    // Probe only to route the request and avoid a zone refresh on a same-job upgrade.
    // The actual mutation resolves all conditions again.
    public string? ArtisanToolSource(Operation operation, InventoryRequest request)
    {
        if (!TouchesMainHand(request)) return null;
        return store.Read<string?>(state =>
        {
            var career = Own(state, operation);
            if (ArtisanCatalog.IsClass(career.SelectedJobId)) return career.SelectedJobId;
            if (catalog.Artisans is not { } data || MainHandSource(request) is not { } from ||
                career.ClientInventory?.Get(from.Container, from.Slot) is not { } stack ||
                items?.Find(stack.ItemId) is not { } row) return null;
            return row.Slots.Contains(0) && data.Classes.Any(a => items.UsableBy(row, a.Job.Id))
                ? career.SelectedJobId : null;
        });
    }

    /// <summary>Unlike a general change of build, a tool and the selected class move in one
    /// transaction. The target comes from the actual inventory, never a supplied class name.</summary>
    public InventoryOutcome ArtisanToolChange(Operation operation, InventoryRequest request, bool allowed) =>
        store.Mutate(operation, new { kind = "artisan-equip", operation.CharacterId, request, allowed }, state =>
    {
        var career = Own(state, operation);
        var rules = ItemRules();
        var notes = new List<string>();
        var current = InventoryOf(career, rules, notes);
        InventoryOutcome No(string why) => Outcome(career, current, rules, rules.Refuse(current, why,
            (request.SrcContainer, request.SrcSlot), (request.DstContainer, request.DstSlot)), notes);
        if (!allowed || career.ActiveRunId != null) return No("artisan-change-unavailable");
        if (current.Get(InvContainers.Equipped, 13) != null) return No("soul-change-required");
        if (MainHandSource(request) is not { } from || from.Container == InvContainers.Equipped ||
            current.Get(from.Container, from.Slot) is not { } stack || rules.Items.Find(stack.ItemId) is not { } row ||
            !row.Slots.Contains(0) || from.Item <= 0 || from.Item % 1_000_000 != stack.ItemId)
            return No("artisan-tool-required");
        var candidates = catalog.Artisans?.Classes.Where(a => rules.Items.UsableBy(row, a.Job.Id)).Take(2).ToArray();
        if (candidates is { Length: > 1 }) return No("ambiguous-artisan-tool");
        var artisan = candidates?.FirstOrDefault();
        string target;
        if (artisan != null)
        {
            if (!QuestCatalog.DohEnabled) return No("doh-disabled");
            if (career.ClientQuests?.Completed.Contains(artisan.IntroQuest) != true ||
                !career.RewardedQuestIds.Contains(artisan.IntroQuest)) return No("artisan-enrollment-required");
            target = artisan.Job.Id;
        }
        else
        {
            if (!ArtisanCatalog.IsClass(career.SelectedJobId)) return No("artisan-tool-required");
            // Re-equipping an unlocked base-class weapon remains possible after disabling trials.
            var eligible = catalog.Jobs.Where(j => j.BaseJobId is null && career.UnlockedJobs.Contains(j.Id) &&
                rules.Items.UsableBy(row, j.Id)).ToArray();
            if (eligible.Length != 1) return No("battle-weapon-required");
            target = eligible[0].Id;
        }
        if (!career.UnlockedJobs.Contains(target) ||
            career.Progress.GetValueOrDefault(catalog.ProgressionTrack(target)) is not { Level: >= 1 } progress)
            return No("job-locked");
        var context = new EquipContext(target, progress.Level, career.Appearance.RaceId, career.Appearance.Gender,
            QuestRules.InitialCompany(career.ClientQuests?.Completed));
        var next = current.Clone();
        var result = rules.Apply(next, request, context);
        if (!result.Accepted) return No(result.Reason ?? "artisan-equip-refused");
        if (next.Get(InvContainers.Equipped, 0)?.ItemId != row.Id) return No("artisan-tool-required");
        var changes = result.Changed.ToDictionary(c => (c.Container, c.Slot));
        foreach (var (_, slot, equipped) in next.All().Where(e => e.Container == InvContainers.Equipped && e.Slot != 0).ToArray())
        {
            if (rules.Items.Find(equipped.ItemId) is not { } gear) return No("unknown-equipped-item");
            if (rules.Items.UsableBy(gear, target) && gear.LevelEquip <= progress.Level) continue;
            // Stow incompatible equipment in the armoury or a bag before committing the new class.
            var free = InvContainers.ArmouryForSlot(slot);
            var destination = new[] { free }.Concat(InvContainers.Bags)
                .Where(c => rules.CanHold(c, gear))
                .SelectMany(c => Enumerable.Range(0, InvContainers.Capacity(c)).Select(s => (Container: c, Slot: s)))
                .FirstOrDefault(p => next.Get(p.Container, p.Slot) == null, (Container: -1, Slot: -1));
            if (destination.Item1 < 0) return No("no-room-for-displaced");
            var move = rules.Apply(next, new InventoryRequest("move", InvContainers.Equipped, slot, 1,
                gear.Id, destination.Item1, destination.Item2), context);
            if (!move.Accepted) return No(move.Reason ?? "artisan-stow-refused");
            foreach (var c in move.Changed) changes[(c.Container, c.Slot)] = c with { Primary = false };
        }
        if (career.SelectedJobId != target) SelectJobEquipment(career, target);
        career.ClientInventory = next;
        return Outcome(career, next, rules, result with { Changed = changes.Values.ToList(), ItemLevel = rules.ItemLevel(next) }, notes);
    });
}
