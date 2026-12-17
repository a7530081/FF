using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace Reimagined.Runs;

public sealed record EstatePlot(int Group, int Slot, int District, int Placard, int Size, int RequiredQuest)
{
    // Housing officer row 147. These limits count stored objects only, never placed objects.
    public int StorageCapacity(bool yard) => (Size + 2) * (yard ? 10 : 100);
}

public sealed record EstateObjectKind(int Row, int Item, bool Yard);
public sealed record EstatePermit(int Item, int Preset, int District, int Size, int Interior);

/// <summary>Reviewed plot and permit joins. No prices, account data or purchase authority.</summary>
public sealed class EstateCatalog
{
    private readonly Dictionary<int, EstatePlot> plots = [];
    private readonly Dictionary<int, EstatePermit> permits = [];
    private readonly Dictionary<int, EstateObjectKind> objectKinds = [];
    public bool SupportsObject(int item, bool yard) => objectKinds.TryGetValue(item, out var kind) && kind.Yard == yard;
    public bool MatchesItems(Func<int, ItemRow?> lookup) =>
        permits.Keys.All(id => lookup(id) is { Ui: 64, Stack: 1 }) &&
        objectKinds.Values.All(kind => lookup(kind.Item) is { Stack: 1 } item && item.Ui == (kind.Yard ? 76 : 77));
    public int PlotCount => plots.Count;
    public int PermitCount => permits.Count;
    public EstatePlot? Plot(int placard) => plots.GetValueOrDefault(placard);
    public EstatePermit? Permit(int item) => permits.GetValueOrDefault(item);
    public EstatePermit[] Compatible(EstatePlot plot) => permits.Values
        .Where(p => p.District == plot.District && p.Size == plot.Size).OrderBy(p => p.Item).ToArray();

    // Derive capacities and counts from the reviewed plot and permit, never
    // from a request or a second persisted index. Validate the entire list before
    // resolving a token so a partial or ambiguous record cannot mint an item.
    public EstateStorage? Describe(ClientEstateState? estate)
    {
        if (estate is null) return null;
        static RuleException Invalid() => new("estate-invalid-state", "Invalid personal estate.");
        var plot = Plot(estate.Placard) ?? throw Invalid();
        if (estate.Ward < 1 || estate.Revision < 1 || estate.Furnishings is null) throw Invalid();
        if (estate.Permit == 0)
        {
            if (estate.Furnishings.Count != 0) throw Invalid();
            return null;
        }
        if (estate.Revision < 2 || Permit(estate.Permit) is not { } permit ||
            permit.District != plot.District || permit.Size != plot.Size) throw Invalid();

        var seen = new HashSet<long>();
        int inRoom = 0, inYard = 0, roomStored = 0, yardStored = 0;
        foreach (var item in estate.Furnishings)
        {
            // A token is minted at placement, after acquisition and construction.
            if (item is null || item.Token < 3 || item.Token > estate.Revision || !seen.Add(item.Token) ||
                !SupportsObject(item.Item, item.Yard) || item.Position is { } at && !at.IsFinite())
                throw Invalid();
            if (item.Position is null)
            {
                if (item.Yard) yardStored++; else roomStored++;
            }
            else if (item.Yard) inYard++;
            else inRoom++;
        }
        int roomLimit = plot.StorageCapacity(false), yardLimit = plot.StorageCapacity(true);
        if (roomStored > roomLimit || yardStored > yardLimit) throw Invalid();
        return new EstateStorage(plot.District, permit.Interior,
            new EstateSection(inRoom, roomStored, roomLimit), new EstateSection(inYard, yardStored, yardLimit));
    }

    private EstateCatalog() { }

    public static EstateCatalog Load(string path)
    {
        var json = File.ReadAllText(path).Replace("\r\n", "\n", StringComparison.Ordinal);
        const string reviewed = "EF7AE1DA1ADC5FCD2FD1F740D0F0ABFA967F2AB1FCE7532BDDA9798716092F84";
        if (Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(json))) != reviewed)
            throw new InvalidDataException("estate-catalog-unverified");
        using var doc = JsonDocument.Parse(json);
        var data = new EstateCatalog();
        foreach (var r in doc.RootElement.GetProperty("plots").EnumerateArray())
        {
            var plot = new EstatePlot(r[0].GetInt32(), r[1].GetInt32(), r[2].GetInt32(), r[3].GetInt32(), r[4].GetInt32(), r[5].GetInt32());
            data.plots.Add(plot.Placard, plot);
        }
        foreach (var r in doc.RootElement.GetProperty("permits").EnumerateArray())
        {
            var permit = new EstatePermit(r[0].GetInt32(), r[1].GetInt32(), r[2].GetInt32(), r[3].GetInt32(), r[4].GetInt32());
            data.permits.Add(permit.Item, permit);
        }
        foreach (var r in doc.RootElement.GetProperty("objects").EnumerateArray())
        {
            var kind = new EstateObjectKind(r[0].GetInt32(), r[1].GetInt32(), r[2].GetInt32() == 1);
            data.objectKinds.Add(kind.Item, kind);
        }
        if (data.PlotCount != 300 || data.PermitCount != 45 || data.objectKinds.Count != 4 ||
            data.plots.Values.Select(p => (p.Group, p.Slot)).Distinct().Count() != 300 ||
            data.plots.Values.Any(plot => data.Compatible(plot).Length != 3))
            throw new InvalidDataException("estate-catalog-incomplete");
        return data;
    }
}

public sealed record EstatePosition(double X, double Y, double Z, double Yaw)
{
    public bool IsFinite() => double.IsFinite(X) && double.IsFinite(Y) && double.IsFinite(Z) && double.IsFinite(Yaw);
}

public sealed record EstateSection(int Placed, int Stored, int StorageCapacity)
{
    public int RemainingStorage => StorageCapacity - Stored;
}
public sealed record EstateStorage(int District, int Interior, EstateSection Room, EstateSection Yard);
public sealed record EstateFurnishing(long Token, int Item, bool Yard, EstatePosition? Position);
public sealed record ClientEstateState(int Ward, int Placard, long Revision, int Permit, List<EstateFurnishing> Furnishings);
public sealed record EstateRequest(string Op, int Placard, long Revision, int Item = 0, int Container = -1,
    int Slot = -1, EstatePosition? Position = null, long Token = 0);
public sealed record EstateResult(ClientEstateState? Estate, List<SlotChange> Changed, long Gil);
public sealed record EstateSnapshot(ClientEstateState? Estate, long Gil, bool LevelReady, bool RankVerified, bool RankReady)
{
    public EstatePersonalCheck? Personal { get; init; }
}

/// <summary>New personal purchase only. One local world per store. No permission to buy or relocate.</summary>
public sealed record EstatePersonalCheck(bool QuestSatisfied, bool LocalOwnerHasPlot,
    string[] Blockers, string[] Unverified)
{
    public string Scope => "local-world-personal-purchase";
    public string Status => Blockers.Length == 0 ? "unverified" : "blocked";
}

/// <summary>Optional server-side standing from an independent authority. The local bridge has no external rank source.</summary>
public sealed record EstateStanding(Operation Actor, int Company, int Rank);

/// <summary>
/// Server-only authorization for exactly one operation. Provider must establish the active ward and proximity,
/// final personal sale entitlement and live quote for buy, and legal geometry with the active placement limit
/// for place. Never accept this object or any of its authorization fields from a client.
/// </summary>
public sealed record EstateApproval(Operation Actor, EstateRequest Request, int Ward, int Territory, bool Approved,
    long CurrentPrice = 0, int Company = 0, int Rank = 0, int PlacementLimit = 0);

public sealed partial class RunService
{
    // Use actual unlocked jobs and their permanent progression tracks, even after changing class.
    // Saved artisan levels remain valid while the optional crafting service is off.
    private bool EstateLevelReady(Career career) => career.UnlockedJobs.Any(id =>
        items?.CategoryAllows(1, id) == true && (ArtisanCatalog.IsClass(id) || catalog.Jobs.Any(job => job.Id == id)) &&
        Level(career, id) is >= 50 and <= 100);
    private static bool EstateRankReady((int Company, int Rank)? rank) =>
        rank is { Company: >= 1 and <= 3, Rank: >= 9 and <= 19 };

    private static void CheckEstateOwnership(SaveState state, Career career)
    {
        if (career.ClientEstate is not { } own) return;
        foreach (var other in state.Careers.Values)
        {
            if (ReferenceEquals(other, career) || other.ClientEstate is not { } claim) continue;
            if (career.OwnerId == other.OwnerId || (own.Ward == claim.Ward && own.Placard == claim.Placard))
                throw Error("estate-ownership-conflict");
        }
    }

    public EstateSnapshot EstateStatus(Operation operation) => ReadEstate(operation, null);

    public EstateSnapshot InspectPersonalPlot(Operation operation, EstateCatalog data, int placard) =>
        ReadEstate(operation, data.Plot(placard) ?? throw Error("estate-unknown-plot"));

    private EstateSnapshot ReadEstate(Operation operation, EstatePlot? plot) => store.Read(state =>
    {
        var career = Own(state, operation);
        CheckEstateOwnership(state, career);
        var rank = CompanyActivityRules.VerifiedRank(career);
        var snapshot = new EstateSnapshot(career.ClientEstate, career.Gil, EstateLevelReady(career),
            rank.HasValue, EstateRankReady(rank));
        if (plot == null) return snapshot;

        // A second character can share the personal limit. Return only the fact of
        // ownership, never the other character, their location, or their finances.
        int owned = state.Careers.Values.Count(c => c.OwnerId == career.OwnerId && c.ClientEstate != null);
        if (owned > 1) throw Error("estate-ownership-conflict");
        bool quest = plot.RequiredQuest == 0 || career.ClientQuests?.Completed.Contains(plot.RequiredQuest) == true;
        var blockers = new List<string>();
        var unknown = new List<string> { "ward", "placard-distance", "personal-sale-availability",
            "sale-method", "current-price", "sufficient-funds", "lottery-or-direct-entitlement" };
        if (!snapshot.LevelReady) blockers.Add("level");
        if (!snapshot.RankVerified) unknown.Add("grand-company-rank");
        else if (!snapshot.RankReady) blockers.Add("grand-company-rank");
        if (!quest)
        {
            if (career.ClientQuests?.Completed == null) unknown.Add("district-quest");
            else blockers.Add("district-quest");
        }
        if (owned != 0) blockers.Add("already-owned");
        return snapshot with { Personal = new EstatePersonalCheck(quest, owned != 0, blockers.ToArray(), unknown.ToArray()) };
    });

    public EstateResult ChangeEstate(Operation operation, EstateCatalog data, EstateRequest request, EstateApproval? approval,
        EstateStanding? externalStanding = null)
    {
        if (approval is not { Approved: true, Ward: > 0 } || approval.Actor != operation || approval.Request != request)
            throw Error("estate-approval-required");
        var plot = data.Plot(request.Placard) ?? throw Error("estate-unknown-plot");
        bool slot = request.Op is "place" or "build";
        bool token = request.Op is "store" or "retrieve";
        if (request.Revision is < 0 or long.MaxValue || request.Position is { } pos && !pos.IsFinite() ||
            (request.Op == "place") != (request.Position is not null) ||
            !slot && (request.Item != 0 || request.Container != -1 || request.Slot != -1) ||
            (token ? request.Token <= 0 : request.Token != 0) ||
            request.Op is not ("buy" or "build" or "place" or "store" or "retrieve"))
            throw Error("estate-invalid-request");

        return store.Mutate(operation, new { kind = "estate-v1", operation.CharacterId, request, approval.Ward, approval.Territory,
            price = request.Op == "buy" ? approval.CurrentPrice : 0 }, state =>
        {
            var career = Own(state, operation);
            RequireOutsideRunOrField(state, career);
            CheckEstateOwnership(state, career);
            var estate = career.ClientEstate;
            var storage = data.Describe(estate);
            if ((estate?.Revision ?? 0) != request.Revision) throw Error("estate-stale-revision");
            if (request.Op != "buy" && (estate is null || estate.Placard != plot.Placard || estate.Ward != approval.Ward))
                throw Error("estate-not-owner");

            var rules = ItemRules();
            var inventory = InventoryOf(career, rules, []).Clone();
            var changed = new List<SlotChange>();
            var next = request.Revision + 1;
            void Apply(InventoryResult result)
            {
                if (!result.Accepted) throw Error(result.Reason ?? "estate-inventory-rejected");
                changed.AddRange(result.Changed);
            }
            void Consume(int ui)
            {
                if (!InvContainers.IsBag(request.Container) || request.Slot is < 0 or >= InvContainers.BagSize ||
                    inventory.Get(request.Container, request.Slot) is not { Quantity: 1, Condition: 30000, Hq: false, Look: null } item ||
                    item.ItemId != request.Item || rules.Items.Find(item.ItemId)?.Ui != ui)
                    throw Error("estate-source-mismatch");
                Apply(rules.Apply(inventory, new InventoryRequest("consume", request.Container, request.Slot, SrcItem: request.Item), null));
            }

            if (request.Op == "buy")
            {
                if (approval.Territory != plot.District || approval.CurrentPrice is <= 0 or > InvContainers.MaxGil)
                    throw Error("estate-unverified-sale");
                var rank = CompanyActivityRules.VerifiedRank(career);
                if (rank is null && externalStanding?.Actor == operation) rank = (externalStanding.Company, externalStanding.Rank);
                if (!EstateLevelReady(career) || !EstateRankReady(rank) || rank != (approval.Company, approval.Rank))
                    throw Error("estate-not-qualified");
                if (plot.RequiredQuest != 0 && career.ClientQuests?.Completed.Contains(plot.RequiredQuest) != true)
                    throw Error("estate-district-quest");
                foreach (var other in state.Careers.Values)
                {
                    if (other.ClientEstate is not { } plotClaim) continue;
                    if (other.OwnerId == career.OwnerId) throw Error("estate-already-owned");
                    if (plotClaim.Ward == approval.Ward && plotClaim.Placard == plot.Placard) throw Error("estate-occupied");
                }
                if (career.Gil < approval.CurrentPrice) throw Error("estate-insufficient-gil");
                Apply(rules.ChangeGil(inventory, -approval.CurrentPrice));
                estate = new ClientEstateState(approval.Ward, plot.Placard, next, 0, []);
            }
            else if (request.Op == "build")
            {
                if (estate!.Permit != 0) throw Error("estate-already-built");
                if (approval.Territory != plot.District || data.Permit(request.Item) is not { } permit ||
                    permit.District != plot.District || permit.Size != plot.Size) throw Error("estate-incompatible-permit");
                Consume(64);
                estate = estate with { Permit = request.Item, Revision = next };
            }
            else
            {
                if (storage is null || estate is null) throw Error("estate-house-required");
                bool yard = approval.Territory == storage.District;
                if (!yard && approval.Territory != storage.Interior) throw Error("estate-wrong-territory");
                var area = yard ? storage.Yard : storage.Room;
                // Only reviewed examples with an explicit server grant, never generic removal of special items.
                var objects = new List<EstateFurnishing>(estate.Furnishings);
                if (request.Op == "place")
                {
                    if (request.Position is null || !data.SupportsObject(request.Item, yard) ||
                        area.Placed >= approval.PlacementLimit)
                        throw Error("estate-placement-unavailable");
                    Consume(yard ? 76 : 77);
                    objects.Add(new EstateFurnishing(next, request.Item, yard, request.Position));
                }
                else
                {
                    var index = objects.FindIndex(f => f.Token == request.Token);
                    if (index < 0 || request.Token <= 0 || objects[index].Yard != yard || !data.SupportsObject(objects[index].Item, yard))
                        throw Error("estate-object-mismatch");
                    var furniture = objects[index];
                    if (request.Op == "store")
                    {
                        if (furniture.Position is null) throw Error("estate-already-stored");
                        if (area.RemainingStorage == 0)
                            throw Error("estate-storage-full");
                        objects[index] = furniture with { Position = null };
                    }
                    else
                    {
                        if (furniture.Position is not null) throw Error("estate-storage-required");
                        Apply(rules.Add(inventory, furniture.Item, 1));
                        objects.RemoveAt(index);
                    }
                }
                estate = estate with { Furnishings = objects, Revision = next };
            }

            data.Describe(estate); // keep state and inventory changes in the same validated mutation
            career.ClientEstate = estate;
            career.Gil = inventory.Gil;
            career.ClientInventory = inventory;
            return new EstateResult(estate, changed, career.Gil);
        });
    }
}
