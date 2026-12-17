namespace Reimagined.Runs;

public sealed record GatheringSnapshot(GatherNodeProgress? Node, GatheringJournal Journal);
public sealed record GatheringSettlement(GatherNodeProgress Node, InventoryResult? Delivery, long Gil);

// Constructed by the host only after its independent world, tool and outcome checks. No item ID from the wire.
public sealed record GatherSettlementRequest(string Job, int Territory, int Point, long Instance, int Attempt,
    int RemainingBefore, int Slot, int Row, int Quantity, int RemainingAfter);

public sealed partial class RunService
{
    // Reuse the catalog already attached to the authoritative inventory, including host-side corrections.
    // Returning rules over the same rows also avoids loading another copy of the entire item table per bridge.
    public GatheringRules PrepareGathering(Dictionary<int, GatherPoint> points,
        Dictionary<(int Point, int Slot), string> names, string? stage1Path)
    {
        var inventory = ItemRules();
        if (stage1Path is not null) CraftingGatheringCatalog.MergeGathering(stage1Path, points, names, inventory.Items);
        foreach (var p in points.Values)
        {
            if (p.Id is <= 0 or > ushort.MaxValue || p.Territory <= 0 || p.Base <= 0 || p.Bonus is null ||
                p.Members is not { Count: > 0 } || p.Members.Any(m => m is null || m.Slot < 0 ||
                    m.GatherRow <= 0 || m.Item <= 1 || inventory.Items.Find(m.Item) is null) ||
                p.Members.DistinctBy(m => m.Slot).Count() != p.Members.Count)
                throw new InvalidDataException("Unverified gathering point, slot or item.");
        }
        return new(points, inventory);
    }

    private Career GatheringCareer(SaveState state, Operation op, string job, int? territory)
    {
        var career = Own(state, op);
        RequireOutsideRunOrField(state, career);
        if (job is not ("MIN" or "BTN") || career.SelectedJobId != job || !career.UnlockedJobs.Contains(job) ||
            !career.Progress.TryGetValue(job, out var progress) || progress.Level < 1)
            throw Error("profession-level");
        RequireArtisanEquipment(career, job);
        // A saved position may support a return to town after disabling passive visits. It never authorizes loot.
        if (territory is int zone && (Environment.GetEnvironmentVariable("OF_DOH_FIELD") != "1" ||
            career.ActiveRunId is not { } runId || !state.Runs.TryGetValue(runId, out var run) ||
            !ArtisanField.IsVisit(run) || run.JobId != job || run.CharacterId != career.CharacterId ||
            run.DungeonId != $"field.{zone}")) throw Error("artisan-field-unavailable");
        return career;
    }

    public GatheringSnapshot ReadGathering(Operation op, string job, long instance, int? territory = null) => store.Read(state =>
    {
        var data = GatheringCareer(state, op, job, territory).ClientGathering;
        return new GatheringSnapshot(data?.Nodes.GetValueOrDefault(instance), data?.Journal ?? new());
    });

    /// <summary>Rebuild the selection on the locked character. Nothing is added or discovered until the item,
    /// slot, node version and career all agree. Throwing on refusal avoids a failure receipt blocking a retry.</summary>
    public GatheringSettlement SettleGathering(Operation op, GatheringRules rules, GatherSettlementRequest request)
        => store.Mutate(op, new { kind = "gather-attempt", op.CharacterId, request }, state =>
        {
            var career = GatheringCareer(state, op, request.Job, request.Territory);
            var save = career.ClientGathering ??= new();
            var previous = save.Nodes.GetValueOrDefault(request.Instance);
            // Validate the expected version even when a different connection uses a fresh operation id.
            if (request.Attempt < 1 || (previous is null ? request.Attempt != 1 :
                    previous.Point != request.Point || previous.Attempt != request.Attempt - 1 ||
                    previous.Remaining != request.RemainingBefore || previous.Remaining <= 0))
                throw Error("stale-result");

            var inventory = ItemRules();
            var rebound = rules.WithInventory(inventory);
            var visit = new GatherVisit { Attempt = request.Attempt - 1 };
            var tool = rebound.ToolFor(request.Job, request.Point);
            var denied = rebound.Open(visit, request.Point, request.Instance, request.Territory, tool, request.RemainingBefore)
                ?? rebound.Select(visit, request.Instance, request.Slot, request.Row);
            if (denied != null) throw Error(denied);

            var bag = InventoryOf(career, inventory, []);
            denied = rebound.Resolve(visit, save.Journal, bag, request.Instance, request.Attempt,
                request.Quantity, request.RemainingAfter, out var delivery);
            if (denied != null) throw Error(denied);
            var next = new GatherNodeProgress(visit.Point, visit.Attempt, visit.Remaining);
            save.Nodes[visit.Instance] = next;
            return new GatheringSettlement(next, delivery, career.Gil);
        });
}
