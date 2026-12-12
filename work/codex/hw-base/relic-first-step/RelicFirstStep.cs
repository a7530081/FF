namespace Reimagined.Runs;

/// Optional rules for 67748. The host owns the character, quest acceptance and scene receipts.
public static class RelicFirstStep
{
    public const int Id = 67748;
    public const string Filter = "NUM_OF_ITEMS_FILTER_NQ_OR_HQ";
    public sealed record Session(string Character, string Acceptance, int CurrentJob);
    public sealed record Scene(string Character, string Acceptance, int Quest, int Seq, int Job,
        int Territory, int Level, int Npc, int Number, bool Completed);
    public sealed record ItemQuery(int Item, string Mode, bool First, bool Second);
    public sealed record Inventory(Session Session, int Quest, int Seq, IReadOnlyDictionary<ItemQuery, int> Counts);

    public static bool Category107(int job) => job is 19 or 20 or 21 or 22 or 23 or 24 or 25
        or 27 or 28 or 30 or 31 or 32 or 33;

    private static bool Bound(Session current, Scene scene, ClientQuestLog log)
    {
        return !string.IsNullOrWhiteSpace(current.Character) && !string.IsNullOrWhiteSpace(current.Acceptance)
            && scene.Character == current.Character && scene.Acceptance == current.Acceptance && scene.Quest == Id
            && scene.Job == current.CurrentJob && Category107(scene.Job)
            && log.Active.TryGetValue(Id, out var entry) && entry.AcceptJob == scene.Job
            && entry.Seq == scene.Seq && !log.Completed.Contains(Id);
    }

    // Use only upon a successful scene return within the host's serialized, receipted operation.
    // The loaded definition stays unresolved. This projection only exists during the matched call.
    public static QuestEntry? AfterConversation(QuestRules rules, ClientQuestLog log, Session current,
        Scene receipt, bool enabled = false)
    {
        if (!enabled || !receipt.Completed || !Bound(current, receipt, log) || receipt.Territory != 156)
            return null;
        if ((receipt.Seq, receipt.Level, receipt.Npc, receipt.Number) is not
            ((1, 4374262, 1001304, 2) or (2, 6111977, 1016289, 3)))
            return null;
        var q = rules.Catalog.Find(Id);
        if (q is null || !q.Steps.Select(s => s.Seq).SequenceEqual(new[] { 0, 1, 2, 255 })
            || q.Step(receipt.Seq)?.Type != "unresolved" || q.Step(255)?.Type != "unresolved")
            return null;
        var matched = q with
        {
            Steps = q.Steps.Select(s => s.Seq == receipt.Seq
                ? s with { Type = "talk", TargetNpcs = new[] { receipt.Npc } } : s).ToArray()
        };
        var result = rules.Talk(log, matched, receipt.Npc);
        return result.Ok ? result.Entry : null;
    }

    // This evaluates only the IsQualified item predicate. The native callback has no job test.
    public static bool? Qualified(Session current, int seq, int npc, Inventory? inventory, bool enabled = false)
    {
        if (!enabled || seq is not (0 or 1 or 2 or 255) || string.IsNullOrWhiteSpace(current.Character)
            || string.IsNullOrWhiteSpace(current.Acceptance)) return null;
        if (seq != 255 || npc != 1016135) return true;
        if (inventory is null || inventory.Session != current || inventory.Quest != Id || inventory.Seq != seq)
            return null;
        foreach (var id in new[] { 13575, 13576 })
        {
            if (!inventory.Counts.TryGetValue(new ItemQuery(id, Filter, false, true), out var n) || n < 0)
                return null;
            if (n == 0) return false;
        }
        return true;
    }

    // Preserve the two normal-inventory lines. Neither preview nor a scene return can settle a trade.
    public static bool CanShowTrade(ClientQuestLog log, Session current, Scene candidate, Inventory inventory,
        int? seqZero, bool enabled = false) =>
        !candidate.Completed && enabled && Bound(current, candidate, log) && seqZero is >= 0 and < 255
        && (candidate.Seq, candidate.Npc, candidate.Territory, candidate.Level, candidate.Number)
            == (255, 1016135, 402, 6084431, 4)
        && Qualified(current, candidate.Seq, candidate.Npc, inventory, enabled: true) == true;

    // The host supplies a successful normal two-slot trade receipt, never an untrusted choice index.
    // Display only. Reward rows have no RequiredItem slots and cannot authorize item consumption.
    public static int[]? DisplayAfterTrade(ClientQuestLog log, Session current, Scene receipt,
        bool enabled = false)
    {
        if (!enabled || !receipt.Completed || !Bound(current, receipt, log)
            || (receipt.Seq, receipt.Npc, receipt.Territory, receipt.Level, receipt.Number)
                != (255, 1016135, 402, 6084431, 4)) return null;
        return current.CurrentJob switch
        {
            19 => [13611, 13624], 20 => [13612], 21 => [13613], 22 => [13614], 23 => [13615],
            24 => [13619], 25 => [13620], 27 => [13621], 28 => [13622], 30 => [13616],
            31 => [13618], 32 => [13617], 33 => [13623], _ => null
        };
    }
}
