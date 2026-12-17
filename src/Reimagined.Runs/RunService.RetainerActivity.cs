using System.Text.Json.Serialization;

namespace Reimagined.Runs;

public sealed partial class Career
{
    [JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)]
    public ClientRetainers? ClientRetainers { get; set; }
}

public sealed class ClientRetainers
{
    public Dictionary<string, RetainerRecord> Workers { get; set; } = [];
}

// Only the host's roster import can provision a retainer. No wire operation takes these fields.
public sealed record RetainerQualifications(int ClassJob, int Level, int ItemLevel, int Gathering);
public sealed record RetainerDispatch(int Task, long Started, long Due, int Tier, int Minutes);
public sealed record RetainerRecord(Guid Source, RetainerQualifications Worker, long Revision, long PendingExperience,
    RetainerDispatch? Active);
public sealed record RetainerView(string Retainer, int ClassJob, int Level, long Revision, long PendingExperience,
    int? Task, long? Due, bool Ready);
public sealed record RetainerStatus(bool Unlocked, long Tokens, RetainerView[] Roster);
public sealed record RetainerReceipt(RetainerView Worker, int Item, int Quantity, List<SlotChange> Changed);
public sealed record RetainerOrder(string Retainer, long Revision, int Task);
public sealed record RetainerTerms(Operation Actor, RetainerOrder Order, int Minutes, int Tier);

public sealed partial class RunService
{
    private static bool RetainerUnlocked(Career c)
    {
        // A test-only quest grant marks the log but has no settlement. The supplied three
        // city unlocks exclude each other. Accept exactly one completed and settled row.
        if (c.ClientQuests is not { } log) return false;
        int matches = 0;
        for (int id = 66968; id <= 66970; id++)
        {
            if (!log.Completed.Contains(id)) continue;
            if (!c.RewardedQuestIds.Contains(id)) return false;
            matches++;
        }
        return matches == 1;
    }

    private static RetainerRecord RetainerOf(Career c, string id)
    {
        if (!Guid.TryParseExact(id, "N", out _) ||
            c.ClientRetainers?.Workers?.GetValueOrDefault(id) is not { } worker)
            throw Error("retainer-missing");
        if (worker.Source == Guid.Empty || worker.Revision < 0 || worker.PendingExperience < 0 ||
            worker.Worker is not { ClassJob: > 0, Level: > 0, Gathering: >= 0, ItemLevel: >= 0 } ||
            (worker.Active is { } a && (a.Started < 0 || a.Due <= a.Started || a.Task <= 0 || a.Tier is < 0 or > 4 ||
              a.Minutes <= 0 || a.Due - a.Started != a.Minutes * 60L)))
            throw Error("retainer-invalid");
        return worker;
    }

    private static RetainerView RetainerSnapshot(string id, RetainerRecord w, long now) =>
        new(id, w.Worker.ClassJob, w.Worker.Level, w.Revision, w.PendingExperience,
            w.Active?.Task, w.Active?.Due, w.Active is { } a && now >= a.Due);

    private void CheckRetainerQualifications(Career c, RetainerQualifications w)
    {
        if (w.ClassJob <= 0 || w.Level <= 0 || w.Gathering < 0 || w.ItemLevel < 0 ||
            !c.UnlockedJobs.Any(id => catalog.Job(id).SourceClassJobId == w.ClassJob && Level(c, id) >= w.Level))
            throw Error("retainer-owner-level");
    }

    // Read a roster entry from a trusted local roster provider. No automatic hire, class change,
    // virtual market slot, client-provided job or integration-test grant is treated as a contract.
    public string RecordRetainer(Operation op, Guid source, RetainerQualifications worker) =>
        store.Mutate(op, new { kind = "retainer-record", op.CharacterId, source, worker }, state =>
        {
            var c = Own(state, op);
            RequireOutsideRunOrField(state, c);
            if (source == Guid.Empty) throw Error("retainer-source-required");
            CheckRetainerQualifications(c, worker);
            if (state.Careers.Values.Any(x => x.ClientRetainers?.Workers.Values.Any(w => w.Source == source) == true))
                throw Error("retainer-already-recorded");
            var id = Guid.NewGuid().ToString("N");
            (c.ClientRetainers ??= new()).Workers.Add(id, new RetainerRecord(source, worker, 0, 0, null));
            return id;
        });

    public RetainerStatus RetainerSync(Operation op, long now) => store.Read(state =>
    {
        var c = Own(state, op);
        var tokens = c.ClientInventory?.All().Where(x => InvContainers.IsBag(x.Container) &&
            x.Stack is { ItemId: RetainerActivityCatalog.Token, Hq: false }).Sum(x => (long)x.Stack.Quantity) ?? 0;
        return new RetainerStatus(RetainerUnlocked(c), tokens, c.ClientRetainers?.Workers.Keys
            .Select(id => RetainerSnapshot(id, RetainerOf(c, id), now)).ToArray() ?? []);
    });

    public int[] RetainerOffers(Operation op, RetainerActivityCatalog data, string retainer) => store.Read(state =>
    {
        var c = Own(state, op);
        if (!RetainerUnlocked(c)) throw Error("retainer-locked");
        var w = RetainerOf(c, retainer);
        CheckRetainerQualifications(c, w.Worker);
        return w.Active == null ? data.Offers(w.Worker) : [];
    });

    private static List<SlotChange> DebitVentures(ClientInventory bag, int cost)
    {
        List<SlotChange> changes = [];
        foreach (var container in InvContainers.Bags)
            for (int i = 0; i < InvContainers.Capacity(container) && cost > 0; i++)
            {
                if (bag.Get(container, i) is not { ItemId: RetainerActivityCatalog.Token, Hq: false, Quantity: > 0 } coin)
                    continue;
                int amount = Math.Min(cost, coin.Quantity);
                coin.Quantity -= amount;
                cost -= amount;
                if (coin.Quantity == 0)
                {
                    bag.Set(container, i, null);
                    changes.Add(new SlotChange(container, i, 0, 0, false, 0, true));
                }
                else changes.Add(new SlotChange(container, i, coin.ItemId, coin.Quantity, false, coin.Condition, true) { Look = coin.Look });
            }
        if (cost > 0) throw Error("retainer-tokens");
        return changes;
    }

    // "now" is supplied by the host's UTC clock. It is intentionally not part of receipt identity:
    // retrying a dispatched command later returns the original due date and cannot charge twice.
    public RetainerReceipt RetainerTransact(Operation op, RetainerActivityCatalog data, RetainerOrder order,
        bool collect, long now, RetainerTerms? terms = null) =>
        store.Mutate(op, new { kind = "retainer-venture", op.CharacterId, order, collect, terms }, state =>
        {
            var c = Own(state, op);
            RequireOutsideRunOrField(state, c);
            if (!RetainerUnlocked(c)) throw Error("retainer-locked");
            var w = RetainerOf(c, order.Retainer);
            if (order.Revision != w.Revision || w.Revision == long.MaxValue)
                throw Error("retainer-stale");
            if (now < 0) throw Error("retainer-time");
            CheckRetainerQualifications(c, w.Worker);
            var task = data.Find(order.Task) ?? throw Error("retainer-closed");
            if (!data.Eligible(task, w.Worker)) throw Error("retainer-requirements");
            if (task.GatheringLog != 0 || task.FishingLog != 0) throw Error("retainer-log-required");
            var rules = ItemRules();
            if (rules.Items.Find(task.Item) is not { IsEquipment: false } reward || reward.Name != task.Name ||
                rules.Items.Find(RetainerActivityCatalog.Token) is not { IsEquipment: false, Name: "探險幣" })
                throw Error("retainer-item-mismatch");
            var bag = c.ClientInventory?.Clone() ?? throw Error("inventory-unavailable");
            bag.Gil = c.Gil;
            List<SlotChange> changes;
            int item, quantity;
            if (!collect)
            {
                if (w.Active != null) throw Error("retainer-busy");
                if (w.Revision >= long.MaxValue - 1 || w.PendingExperience > long.MaxValue - task.Experience)
                    throw Error("retainer-limit");
                if (terms == null || terms.Actor != op || terms.Order != order || terms.Minutes <= 0 ||
                    terms.Minutes > task.MaxMinutes || terms.Tier is < 0 or > 4)
                    throw Error("retainer-terms-required");
                if (now > long.MaxValue - 60L * terms.Minutes) throw Error("retainer-time");
                changes = DebitVentures(bag, task.Cost);
                w = w with { Active = new(task.Id, now, now + 60L * terms.Minutes, terms.Tier, terms.Minutes) };
                item = RetainerActivityCatalog.Token;
                quantity = -task.Cost;
            }
            else
            {
                if (terms != null || w.Active is not { } dispatched || dispatched.Task != order.Task ||
                    dispatched.Minutes > task.MaxMinutes) throw Error("retainer-inactive");
                if (now < dispatched.Due) throw Error("retainer-wait");
                if (w.PendingExperience > long.MaxValue - task.Experience) throw Error("retainer-limit");
                item = task.Item;
                quantity = data.Quantity(task, dispatched.Tier);
                var gain = rules.Add(bag, item, quantity);
                if (!gain.Accepted) throw Error(gain.Reason ?? "retainer-capacity");
                if (gain.Changed.Count == 0 || gain.Changed.Any(x => !InvContainers.IsBag(x.Container)))
                    throw Error("retainer-bag-required");
                changes = gain.Changed;
                // No retainer level curve in this source. Preserve earned XP separately from player XP.
                w = w with { Active = null, PendingExperience = w.PendingExperience + task.Experience };
            }
            w = w with { Revision = w.Revision + 1 };
            c.ClientInventory = bag;
            c.ClientRetainers!.Workers[order.Retainer] = w;
            return new RetainerReceipt(RetainerSnapshot(order.Retainer, w, now), item, quantity, changes);
        });
}
