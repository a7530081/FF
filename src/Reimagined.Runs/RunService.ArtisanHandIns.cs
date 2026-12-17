namespace Reimagined.Runs;

public sealed partial class RunService
{
    /// <summary>Server-side reference operation. No implicit NQ/HQ choice and no selection inferred
    /// from total counts. A regular quest-complete request cannot substitute for this transaction.</summary>
    public QuestOutcome QuestArtisanHandIn(Operation operation, int questId, int npc, int choice,
        IReadOnlyList<ArtisanSelection> selection)
    {
        if (!ArtisanCatalog.HandInsEnabled || catalog.Artisans?.HandIn(questId) is not { } route ||
            selection is null || selection.Count == 0 || selection.Count > route.Quantity || selection.Any(s => s == null))
            return Refuse("complete", questId, "artisan-selection-required");
        if (!route.SupportsSingleExchange || !ArtisanCatalog.RequestedHandIns().Contains(questId))
            return Refuse("complete", questId, "artisan-hand-in-unverified");
        // Snapshot once for both the receipt fingerprint and the mutation.
        return QuestCompleteCore(operation, questId, npc, choice, false, artisanItems: selection.ToArray());
    }

    /// <summary>Dry-run the exact selected stacks on an isolated inventory. The ephemeral stamp
    /// binds the pending selection to this quest, job, balance and inventory. Never persisted.</summary>
    public string? ArtisanSelectionProof(Operation op, int questId, int npc, IReadOnlyList<ArtisanSelection> selection)
    {
        if (catalog.Artisans?.HandIn(questId) is not { } route || selection is null ||
            selection.Count != route.SelectionSlots || selection.Any(s => s == null)) return null;
        var offered = selection.ToArray();
        return store.Read<string?>(state =>
        {
            var c = Own(state, op);
            var rules = QRules();
            if (rules.Catalog.Find(questId) is not { } quest || npc != quest.ReceiverNpc ||
                ArtisanHandInBlock(c, route, quest) != null || c.ClientInventory is not { } inv ||
                c.ClientQuests is not { } log || !log.Active.TryGetValue(questId, out var progress) ||
                progress.Seq != 255 || rules.CompleteBlock(log, quest, npc) != null ||
                StageArtisanPayment(quest, inv.Clone(), [], ItemRules(), offered) != null) return null;
            var snapshot = System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(new
            {
                questId, npc, c.SelectedJobId, level = c.Progress[c.SelectedJobId].Level,
                c.Gil, progress, inv, offered
            });
            return Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(snapshot));
        });
    }

    private string? ArtisanHandInBlock(Career c, ArtisanHandIn route, QuestDef quest)
    {
        if (!ArtisanCatalog.RequestedHandIns().Contains(quest.Id) || !route.SupportsSingleExchange ||
            !ReferenceEquals(quest, route.Quest)) return "artisan-hand-in-unverified";
        if (!EnrolledArtisan(c, route.Class)) return "artisan-tool-required";
        if (c.ActiveRunId != null) return "artisan-hand-in-town-only";
        if (c.Progress[c.SelectedJobId].Level < quest.Level) return "level";
        if (!quest.Previous.All(p => c.ClientQuests?.Completed.Contains(p) == true && c.RewardedQuestIds.Contains(p)))
            return "artisan-paid-prerequisite-required";
        if (c.RewardedQuestIds.Contains(quest.Id)) return "artisan-already-paid";
        return quest.Rewards.Items.Concat(quest.Rewards.OptionalItems).Any(i =>
            items?.Find(i.ItemId) is not { } row || i.Hq && !row.CanHq) ? "artisan-reward-unavailable" : null;
    }

    // Inv is the existing quest reward transaction's isolated clone. Even the last optional
    // reward can fail without taking a single selected item or advancing the quest.
    private string? StageArtisanPayment(QuestDef q, ClientInventory inv, Dictionary<(int, int), SlotChange> changed,
        InventoryRules rules, IReadOnlyList<ArtisanSelection>? selection)
    {
        var route = catalog.Artisans?.HandIn(q.Id);
        if (route is null) return selection == null ? null : "artisan-quest-mismatch";
        if (selection == null || selection.Count != route.SelectionSlots) return "artisan-selection-required";
        if (rules.Items.Find(route.ItemId) is not { } row) return "artisan-item-unavailable";
        var remaining = route.Quantity;
        var seen = new HashSet<(int, int)>();
        foreach (var slot in selection)
        {
            int container = slot.Container, pos = slot.Slot;
            if (!seen.Add((container, pos)) || pos < 0 || pos >= InvContainers.Capacity(container) ||
                !rules.CanHold(container, row) || slot.Quantity != route.Quantity / route.SelectionSlots || slot.Quantity > remaining ||
                slot.ItemId != route.ItemId || inv.Get(container, pos) is not { } current ||
                current.ItemId != slot.ItemId || current.Quantity != slot.BeforeCount || current.Quantity < slot.Quantity ||
                current.Hq != slot.Hq || current.Hq && !row.CanHq) return "artisan-invalid-selection";
            // Protect customized or damaged pieces until the original confirmation semantics are known.
            if (current.Look != null || current.Condition != 30000) return "artisan-modified-item";
            var left = current.Quantity - slot.Quantity;
            if (left == 0) inv.Set(container, pos, null);
            else current.Quantity = left;
            changed[(container, pos)] = left == 0 ? new SlotChange(container, pos, 0, 0, false, 0, true) :
                new SlotChange(container, pos, current.ItemId, left, current.Hq, current.Condition, true);
            remaining -= slot.Quantity;
        }
        return remaining == 0 ? null : "artisan-quantity";
    }

    private bool TryStampArtisanReward(int questId, int itemId, ClientInventory inv, InventoryResult result)
    {
        if (catalog.Artisans?.HandIn(questId) is not { } route || !route.RewardStains.TryGetValue(itemId, out var stain)) return true;
        if (result.Changed is not [{ Quantity: 1 } change] || change.ItemId != itemId ||
            inv.Get(change.Container, change.Slot) is not { Quantity: 1, Look: null } stack || stack.ItemId != itemId) return false;
        stack.Look = new ItemLook(0, stain, 0);
        result.Changed[0] = change with { Look = stack.Look };
        return true;
    }
}
