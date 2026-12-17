namespace Reimagined.Runs;

public sealed record RepairTarget(int Container, int Slot, int ItemId);
public sealed record RepairReceipt(long Revision, long Gil, List<SlotChange> Changed);

/// <summary>Capability issued by the service, never deserialized from a client message.</summary>
public sealed class NpcRepairQuote
{
    internal RunService Issuer { get; }
    internal string Owner { get; }
    internal long Revision { get; }
    internal long IssuedAt { get; }
    internal IReadOnlyList<SlotChange> Before { get; }
    public string Character { get; }
    public long Npc { get; }
    public string Key { get; } = Guid.NewGuid().ToString("N");
    public long Cost { get; }
    public IReadOnlyList<RepairTarget> Targets { get; }

    internal NpcRepairQuote(RunService issuer, string owner, string character, long npc, long revision,
        long issuedAt, List<SlotChange> before, long cost)
    {
        Issuer = issuer;
        Owner = owner;
        Character = character;
        Npc = npc;
        Revision = revision;
        IssuedAt = issuedAt;
        Cost = cost;
        Before = before.AsReadOnly();
        Targets = Array.AsReadOnly(before.Select(s => new RepairTarget(s.Container, s.Slot, s.ItemId)).ToArray());
    }
}

public sealed partial class RunService
{
    private sealed record RepairSnapshot(long Revision, long Gil, List<SlotChange> Slots);

    // Transport bounds for a single confirmation, not client gameplay limits.
    public const int RepairBatchLimit = 64;
    private const int RepairedCondition = 30000;

    /// <summary>Use only after an authoritative NPC dialogue. Price comes from trusted server code,
    /// never the front request. Missing/zero prices are refused until the fee rule is evidenced.</summary>
    public NpcRepairQuote QuoteNpcRepair(string owner, string character, long npc,
        IReadOnlyList<RepairTarget> targets, Func<SlotChange, long?> serverPrice)
    {
        if (npc <= 0) throw Error("no-repair-npc");
        if (targets is null || targets.Count is < 1 or > RepairBatchLimit) throw Error("bad-target");
        var request = targets.ToArray();
        var snapshot = store.Read(state =>
        {
            var career = Own(state, owner, character);
            var inv = career.ClientInventory ?? throw Error("inventory-unavailable");
            var seen = new HashSet<(int, int)>();
            var slots = new List<SlotChange>();
            foreach (var target in request)
            {
                if (target is null || !seen.Add((target.Container, target.Slot))) throw Error("duplicate-target");
                slots.Add(RepairSlotBefore(inv, target));
            }
            return new RepairSnapshot(state.Revision, career.Gil, slots);
        });

        long cost = 0;
        foreach (var slot in snapshot.Slots)
        {
            if (serverPrice?.Invoke(slot) is not { } price || price <= 0 || price > InvContainers.MaxGil - cost)
                throw Error("fee-open");
            cost += price;
        }
        if (snapshot.Gil < cost) throw Error("no-gil");
        return new NpcRepairQuote(this, owner, character, npc, snapshot.Revision, clock.GetTimestamp(), snapshot.Slots, cost);
    }

    private SlotChange RepairSlotBefore(ClientInventory inv, RepairTarget target)
    {
        var (c, s, item) = target;
        if (!InvContainers.Movable(c) || c == 3400 || s < 0 || s >= InvContainers.Capacity(c))
            throw Error("container-not-repairable");
        if (item <= 0 || inv.Get(c, s) is not { Quantity: 1 } stack || stack.ItemId != item)
            throw Error("item-mismatch");
        var row = ItemRules().Items.Find(item);
        if (row is not { IsEquipment: true, Stack: 1 } || row.Slots.Contains(13) ||
            (stack.Hq && !row.CanHq) || (c == InvContainers.Equipped && !row.Slots.Contains(s)) ||
            (InvContainers.IsArmoury(c) && !row.Slots.Any(slot => InvContainers.ArmouryForSlot(slot) == c)))
            throw Error("not-repairable");
        if (stack.Condition < 0) throw Error("invalid-condition");
        if (stack.Condition >= RepairedCondition) throw Error("not-needed");
        return new SlotChange(c, s, item, stack.Quantity, stack.Hq, stack.Condition, false) { Look = stack.Look };
    }

    /// <summary>One receipt for the entire batch. Server nonce binds the request to an immutable quote.
    /// The revision check also rejects a stale quote after receipt eviction or an ABA item replacement.</summary>
    public RepairReceipt ConfirmNpcRepair(NpcRepairQuote quote)
    {
        if (quote is null || !ReferenceEquals(quote.Issuer, this)) throw Error("invalid-quote");
        var operation = new Operation("npc-repair:" + quote.Key, quote.Owner, quote.Character);
        var applied = false;
        var result = store.Mutate(operation,
            new { kind = "npc-repair", quote.Character, quote.Npc, quote.Revision, quote.Before, quote.Cost }, state =>
            {
                var career = Own(state, operation);
                if (clock.GetElapsedTime(quote.IssuedAt) >= TimeSpan.FromSeconds(30)) throw Error("quote-expired");
                if (state.Revision != quote.Revision) throw Error("stale-quote");
                var next = career.ClientInventory?.Clone() ?? throw Error("inventory-unavailable");
                next.Gil = career.Gil;
                if (quote.Cost <= 0 || quote.Cost > next.Gil || next.Gil > InvContainers.MaxGil) throw Error("no-gil");
                for (int i = 0; i < quote.Targets.Count; i++)
                    if (RepairSlotBefore(next, quote.Targets[i]) != quote.Before[i]) throw Error("stale-quote");

                var charge = ItemRules().ChangeGil(next, -quote.Cost);
                if (!charge.Accepted) throw Error(charge.Reason ?? "no-gil");
                var changed = new List<SlotChange>();
                foreach (var before in quote.Before)
                {
                    next.Get(before.Container, before.Slot)!.Condition = RepairedCondition;
                    changed.Add(before with { Condition = RepairedCondition });
                }
                changed.AddRange(charge.Changed.Select(s => s with { Primary = false }));
                career.ClientInventory = next;
                career.Gil = next.Gil;
                applied = true;
                return new RepairReceipt(state.Revision + 1, next.Gil, changed);
            });
        if (!applied) throw Error("already-applied"); // Never emit stale absolute slot values on a replay.
        return result;
    }
}
