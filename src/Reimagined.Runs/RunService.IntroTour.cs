namespace Reimagined.Runs;

/// <summary>
/// E26-intro (switch OF_QUEST_INTRO=1 on the rules host, default off): the 冒險者入門 variants of IntroTourTable get per-ToDo state.
/// Nothing here runs unless a table was attached (AttachIntroTour); without one IntroHandles is false and QuestHost answers every
/// op exactly as before. Each op is ONE receipted mutation, like every other quest op. Engineering model, not client behaviour.
/// </summary>
public sealed partial class RunService
{
    private IntroTourTable? introTour;

    /// <summary>Attach (or, with null, detach) the table. The host calls it only when its instance switch is on.</summary>
    public void AttachIntroTour(IntroTourTable? table) { introTour = table; }

    /// <summary>True when the quest is served by the intro rules (a table is attached and lists it).</summary>
    public bool IntroHandles(int questId) => introTour?.Find(questId) is not null;

    /// <summary>Accept of an intro quest: the checks of QuestAccept, then rules.Accept, then the event item count (the client reads ITEM0's
    /// count from the item counter at seq 1, GetEventItems) in the SAME mutation, so the entry in the answer already carries it. The outcome's
    /// op stays "accept" (the opening exit of the host keys on the wire op).</summary>
    public QuestOutcome QuestIntroAccept(Operation operation, int questId, int npc) => store.Mutate(operation, new { kind = "quest-intro-accept", operation.CharacterId, questId, npc }, state =>
    {
        var career = Own(state, operation);
        RequireOutsideRunOrField(state, career);
        var rules = QRules();
        if (introTour?.Find(questId) is not { } row) return Refuse("accept", questId, "not-an-intro-quest");
        if (rules.Catalog.Find(questId) is not { } q) return Refuse("accept", questId, "unknown-quest");
        var log = LogOf(career);
        if (q.IssuerNpc != npc) return Refuse("accept", questId, "wrong-npc");
        if (IsGuildJoin(q)) return Refuse("accept", questId, "guild-join-completes-directly");
        if (rules.Catalog.Aliases.TryGetValue(questId, out var sib) && sib.Any(a => log.Active.ContainsKey(a) || log.Completed.Contains(a))) return Refuse("accept", questId, "alias-taken");
        if (rules.AcceptBlock(log, q, career.SelectedJobId, Level(career, career.SelectedJobId), OriginalClassJobId(career)) is { } why) return Refuse("accept", questId, why);
        var (p, _) = rules.Accept(log, q, QuestCatalog.ClassJobIds.GetValueOrDefault(career.SelectedJobId, 0));
        if (p.Seq == 1) p.Counters[row.ItemCounter] = 1;
        return new QuestOutcome("accept", questId, true, null, QuestRules.View(questId, p), false, false, null, [], p.Slot);
    });

    /// <summary>One ToDo of an intro quest at seq 1. kind "aetheryte": <paramref name="aetheryte"/> must be the quest's city aetheryte and
    /// attuned; "guild" / "merchant": <paramref name="npc"/> must be that NPC; the merchant ToDo is the hand-over, so the event item count
    /// drops to 0. Each ToDo sets its own counter to 1 and is credited once. Only when all three are set the quest moves on (255), with the
    /// same effect as QuestRules.Advance: next sequence, no credited set, counters of the new step (none: at SEQ_FINISH the client reads
    /// the event item count from a counter that is a ToDo nibble at seq 1, so a leftover 1 would show the item again; INFERRED need).
    /// Refusals: not-an-intro-quest, unknown-quest, not-active, not-at-intro-step, bad-kind, wrong-aetheryte, attune-first, wrong-npc,
    /// already-credited.</summary>
    public QuestOutcome QuestIntroTodo(Operation operation, int questId, string kind, int npc, int aetheryte) => store.Mutate(operation,
        new { kind = "quest-intro-todo", operation.CharacterId, questId, todo = kind, npc, aetheryte }, state =>
    {
        const string name = "intro-todo";
        var career = Own(state, operation);
        RequireOutsideRunOrField(state, career);
        var rules = QRules();
        if (introTour?.Find(questId) is not { } row) return Refuse(name, questId, "not-an-intro-quest");
        if (rules.Catalog.Find(questId) is not { } q) return Refuse(name, questId, "unknown-quest");
        var log = LogOf(career);
        if (!log.Active.TryGetValue(questId, out var p)) return Refuse(name, questId, "not-active");
        if (p.Seq != 1) return Refuse(name, questId, "not-at-intro-step");
        string counter;
        switch (kind)
        {
            case "aetheryte":
                if (aetheryte != row.AetheryteId) return Refuse(name, questId, "wrong-aetheryte");
                if (!log.Attuned.Contains(aetheryte)) return Refuse(name, questId, "attune-first");
                counter = row.AetheryteCounter;
                break;
            case "guild":
                if (npc != row.GuildNpc) return Refuse(name, questId, "wrong-npc");
                counter = row.GuildCounter;
                break;
            case "merchant":
                if (npc != row.MerchantNpc) return Refuse(name, questId, "wrong-npc");
                counter = row.MerchantCounter;
                break;
            default:
                return Refuse(name, questId, "bad-kind");
        }
        if (p.Counters.GetValueOrDefault(counter) >= 1) return Refuse(name, questId, "already-credited");
        p.Counters[counter] = 1;
        // the event item is held until the hand-over (also repairs an entry whose item counter was lost)
        p.Counters[row.ItemCounter] = p.Counters.GetValueOrDefault(row.MerchantCounter) >= 1 ? 0 : 1;
        if (row.TodoCounters.All(c => p.Counters.GetValueOrDefault(c) >= 1))
        {
            p.Seq = q.NextSeq(p.Seq) ?? 255;      // = QuestRules.Advance (private there): next sequence, credited cleared, counters of the new step
            p.Credited = null;
            p.Counters.Clear();
        }
        return new QuestOutcome(name, questId, true, null, QuestRules.View(questId, p), false, false, null, [], p.Slot);
    });
}
