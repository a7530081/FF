using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace Reimagined.Runs;

/// <summary>Validated joins to existing inventory and equipment facts. Never fall back to a free action.</summary>
public sealed class CosmeticsCatalog
{
    private readonly HashSet<int> one;
    private readonly HashSet<int> two;
    private readonly HashSet<int> excluded;
    private readonly Dictionary<int, int> materials;
    public int Prism { get; }
    public int Dispel { get; }
    public int DyeCount(int item) => two.Contains(item) ? 2 : one.Contains(item) ? 1 : 0;
    public int Material(int stain) => materials.GetValueOrDefault(stain);
    internal bool CanProject(int item) => !excluded.Contains(item);

    private static string Read(string file, string digest)
    {
        string content = File.ReadAllText(file, Encoding.UTF8).Replace("\r\n", "\n", StringComparison.Ordinal);
        var actual = Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(content)));
        if (!actual.Equals(digest, StringComparison.OrdinalIgnoreCase)) throw new InvalidDataException("cosmetics-data-mismatch");
        return content;
    }

    // items.json is also loaded by the normal inventory. Hash in chunks without decoding another large string.
    private static void CheckInventorySource(string file, string digest)
    {
        using var source = File.OpenRead(file);
        using var hash = IncrementalHash.CreateHash(HashAlgorithmName.SHA256);
        var block = new byte[65536];
        bool pendingCr = false;
        int read;
        while ((read = source.Read(block, 0, block.Length)) > 0)
        {
            int used = 0;
            for (int i = 0; i < read; ++i)
            {
                byte value = block[i];
                if (pendingCr && value != 10) throw new InvalidDataException("cosmetics-invalid-line-endings");
                pendingCr = value == 13;
                if (!pendingCr) block[used++] = value;
            }
            hash.AppendData(block, 0, used);
        }
        if (pendingCr || !Convert.ToHexString(hash.GetHashAndReset()).Equals(digest, StringComparison.OrdinalIgnoreCase))
            throw new InvalidDataException("cosmetics-items-mismatch");
    }

    internal CosmeticsCatalog(string project, ItemCatalog items)
    {
        var directory = Path.Combine(project, "data/original-client");
        using var equipment = JsonDocument.Parse(Read(Path.Combine(directory, "e27-sys-glamour/glamour-items.json"),
            "e5281d559f6c09b9f9fed30f1f7365b918b8b1b0bb8712716973753b923af20e"));
        using var palette = JsonDocument.Parse(Read(Path.Combine(directory, "e27-open-dye/dye-table.json"),
            "09a068a4adbc48dd6491e7178b2b6150bb0f385c1020bf5b60106a7785dc0f43"));
        using var evidence = JsonDocument.Parse(Read(Path.Combine(directory, "e27-open-glamour/glamour-dossier.json"),
            "b899c1b98b7825363692d4d05e12bc9df68813677c2dd8b90791a8604e936e17"));
        var g = equipment.RootElement;
        var p = palette.RootElement;
        var source = g.GetProperty("source").GetProperty("itemsJsonSha256LF").GetString()!;
        CheckInventorySource(Path.Combine(directory, "items/items.json"), source);
        var constants = g.GetProperty("constants");
        Prism = constants.GetProperty("prism").GetInt32();
        Dispel = constants.GetProperty("dispel").GetInt32();
        var unlocks = evidence.RootElement.GetProperty("unlockChain").GetProperty("either-start");
        if (!unlocks.EnumerateArray().Select(x => x.GetInt32()).SequenceEqual(new[] { 66957, 68553 }) ||
            p.GetProperty("unlockQuest").GetProperty("questId").GetInt32() != 66235 ||
            g.GetProperty("defaults").GetProperty("itemGlamour").GetInt32() != Prism ||
            g.GetProperty("equipmentRows").GetInt32() != items.Rows.Values.Count(item => item.IsEquipment) ||
            items.Find(Prism) is not { Ui: 60 } || items.Find(Dispel) is not { Ui: 60 })
            throw new InvalidDataException("cosmetics-catalog-mismatch");

        HashSet<int> Ids(string key) => g.GetProperty(key).EnumerateArray().Select(x => x.GetInt32()).ToHashSet();
        one = Ids("dyeCount1");
        two = Ids("dyeCount2");
        excluded = Ids("notGlamorous");
        foreach (var row in g.GetProperty("itemGlamourOther").EnumerateObject())
            excluded.Add(int.Parse(row.Name, System.Globalization.CultureInfo.InvariantCulture));
        if (one.Overlaps(two) || one.Concat(two).Concat(excluded).Any(id => items.Find(id)?.IsEquipment != true))
            throw new InvalidDataException("cosmetics-equipment-mismatch");

        materials = new Dictionary<int, int>();
        foreach (var row in p.GetProperty("stains").EnumerateArray())
        {
            int id = row.GetProperty("stainRow").GetInt32(), material = row.GetProperty("dyeItem").GetInt32();
            if (material == 0) continue;
            if (id is < 0 or > 255 || items.Find(material) is not { Ui: 55 } dye ||
                dye.Name != row.GetProperty("dyeItemName").GetString() || !materials.TryAdd(id, material))
                throw new InvalidDataException("cosmetics-stain-mismatch");
        }
        if (materials.Count != p.GetProperty("counts").GetProperty("dyeItems").GetInt32())
            throw new InvalidDataException("cosmetics-missing-material");
    }
}

public sealed record CosmeticRequest(string Action, int Slot, int Base, int Container = -1, int SourceSlot = -1,
    int SourceItem = 0, int Channel = 0, int Stain = -1);
public sealed record CosmeticView(int Slot, int Base, ItemLook? Look, int Channels, bool DyeUnlocked, bool ProjectionUnlocked);
public sealed record CosmeticPreview(long Revision, int Material, int Bag, int BagSlot, ItemLook? Result, string? Blocked);
public sealed record CosmeticReceipt(long Revision, SlotChange[] Changed, EquippedModel Model);

/// <summary>Short-lived capability held only by the issuing host. The player sees a token and the proposed cost.</summary>
public sealed class CosmeticQuote
{
    internal RunService Service { get; }
    internal Operation Actor { get; }
    internal CosmeticsCatalog Catalog { get; }
    internal long Issued { get; }
    public int Territory { get; }
    public CosmeticRequest Request { get; }
    public CosmeticPreview Preview { get; }
    public string Token { get; } = Guid.NewGuid().ToString("N");
    public bool IsFor(Operation actor) => Actor.OwnerId == actor.OwnerId && Actor.CharacterId == actor.CharacterId;
    internal CosmeticQuote(RunService service, CosmeticsCatalog catalog, Operation actor, long issued, int territory,
        CosmeticRequest request, CosmeticPreview preview)
    {
        Service = service;
        Catalog = catalog;
        Actor = actor;
        Issued = issued;
        Territory = territory;
        Request = request;
        Preview = preview;
    }
}

public sealed partial class RunService
{
    public CosmeticsCatalog LoadCosmetics(string project) => new(project, ItemRules().Items);

    private static bool CosmeticUnlock(Career c, int quest) =>
        c.ClientQuests?.Completed.Contains(quest) == true && c.RewardedQuestIds.Contains(quest);

    private CosmeticView LookAt(CosmeticsCatalog data, Career c, int slot)
    {
        if (slot is < 0 or > 12 or 5) throw Error("cosmetics-slot");
        var equipped = c.ClientInventory?.Get(InvContainers.Equipped, slot);
        if (equipped is not { Quantity: 1 } || items?.Find(equipped.ItemId) is not { IsEquipment: true, Stack: 1 } row ||
            !row.Slots.Contains(slot)) throw Error("cosmetics-no-equipment");
        var appearance = equipped.Look?.Glamour ?? 0;
        return new(slot, equipped.ItemId, equipped.Look, data.DyeCount(appearance == 0 ? row.Id : appearance),
            CosmeticUnlock(c, 66235), CosmeticUnlock(c, 66957) || CosmeticUnlock(c, 68553));
    }

    public CosmeticView InspectCosmetic(CosmeticsCatalog data, Operation actor, int slot) =>
        store.Read(state => LookAt(data, Own(state, actor), slot));

    private CosmeticPreview Plan(CosmeticsCatalog data, SaveState state, Career c, CosmeticRequest request)
    {
        var slot = request.Slot;
        var status = LookAt(data, c, slot);
        if (status.Base != request.Base) throw Error("cosmetics-base-changed");
        if (c.ActiveRunId != null && !InFieldRun(state, c)) throw Error("cosmetics-busy");
        var table = ItemRules().Items;
        var row = table.Find(status.Base)!;
        var inv = c.ClientInventory!;
        var who = new EquipContext(c.SelectedJobId, Level(c, c.SelectedJobId), c.Appearance.RaceId, c.Appearance.Gender,
            QuestRules.InitialCompany(c.ClientQuests?.Completed));
        var current = status.Look ?? new ItemLook(0, 0, 0);
        var next = current;
        if (!CosmeticFields.Wearable(table, row, slot, who)) throw Error("cosmetics-incompatible-base");
        string? blocked = null;
        int material;
        switch (request.Action)
        {
            case "dye":
                if (request.Channel < 1 || request.Channel > status.Channels) throw Error("cosmetics-dye-channel");
                if (current.Glamour > 0 && (table.Find(current.Glamour) is not { } projected ||
                    !CosmeticFields.Compatible(table, row, projected, slot, who))) throw Error("cosmetics-incompatible-look");
                material = data.Material(request.Stain);
                if (material <= 0) throw Error("cosmetics-unknown-stain");
                next = request.Channel == 1 ? current with { Stain1 = (byte)request.Stain }
                                             : current with { Stain2 = (byte)request.Stain };
                if (!status.DyeUnlocked) blocked = "cosmetics-dye-locked";
                // The existing display adapter has two channels for armour, but only one for weapons.
                else if (slot is 0 or 1 && request.Channel == 2) blocked = "cosmetics-weapon-channel-open";
                break;
            case "project":
                if (current != new ItemLook(0, 0, 0)) throw Error("cosmetics-clear-first");
                if ((!InvContainers.IsBag(request.Container) && !InvContainers.IsArmoury(request.Container)) ||
                    request.SourceSlot < 0 || request.SourceSlot >= InvContainers.Capacity(request.Container) ||
                    inv.Get(request.Container, request.SourceSlot) is not { Quantity: 1 } source ||
                    source.ItemId != request.SourceItem || table.Find(source.ItemId) is not { IsEquipment: true } from)
                    throw Error("cosmetics-no-source");
                if (!data.CanProject(row.Id) || !data.CanProject(from.Id) ||
                    !CosmeticFields.Compatible(table, row, from, slot, who)) throw Error("cosmetics-incompatible-look");
                material = data.Prism;
                next = new(from.Id, 0, 0);
                // No data on binding tradeable gear or transferring an already modified source.
                if (!status.ProjectionUnlocked) blocked = "cosmetics-projection-locked";
                else if (!from.Untradable || source.Look != null) blocked = "cosmetics-source-binding-open";
                break;
            case "dispel":
                if (current.Glamour <= 0) throw Error("cosmetics-not-projected");
                material = data.Dispel;
                next = new(0, 0, 0);
                if (!status.ProjectionUnlocked) blocked = "cosmetics-projection-locked";
                break;
            default: throw Error("cosmetics-action");
        }
        if (current == next) throw Error("cosmetics-no-change");
        var cost = inv.All().FirstOrDefault(x => InvContainers.IsBag(x.Container) && x.Slot >= 0 &&
            x.Slot < InvContainers.Capacity(x.Container) && x.Stack.ItemId == material && x.Stack.Quantity > 0 && !x.Stack.Hq);
        if (cost.Stack == null) blocked ??= "cosmetics-no-material";
        return new(state.Revision, material, cost.Stack == null ? -1 : cost.Container, cost.Stack == null ? -1 : cost.Slot,
            next == new ItemLook(0, 0, 0) ? null : next, blocked);
    }

    public CosmeticQuote PreviewCosmetic(CosmeticsCatalog data, Operation actor, int territory, CosmeticRequest request)
    {
        if (!CosmeticFields.Enabled || territory <= 0) throw Error("cosmetics-disabled");
        var proposal = store.Read(state => Plan(data, state, Own(state, actor), request));
        return new(this, data, actor, clock.GetTimestamp(), territory, request, proposal);
    }

    public CosmeticReceipt ConfirmCosmetic(CosmeticQuote quote, Operation actor, int territory)
    {
        if (!CosmeticFields.Enabled || quote == null || !ReferenceEquals(quote.Service, this) || quote.Territory != territory ||
            !quote.IsFor(actor) || quote.Preview.Blocked != null)
            throw Error("cosmetics-invalid-quote");
        var op = actor with { Id = "cosmetic-" + quote.Token };
        bool committed = false;
        var result = store.Mutate(op, new { kind = "cosmetics", actor.CharacterId, territory, quote.Request, quote.Preview }, state =>
        {
            if (clock.GetElapsedTime(quote.Issued) >= TimeSpan.FromSeconds(30)) throw Error("cosmetics-expired");
            var c = Own(state, actor);
            if (state.Revision != quote.Preview.Revision || Plan(quote.Catalog, state, c, quote.Request) != quote.Preview)
                throw Error("cosmetics-stale");
            var inv = c.ClientInventory!.Clone();
            inv.Gil = c.Gil;
            var preview = quote.Preview;
            var rules = ItemRules();
            var cost = rules.Apply(inv, new InventoryRequest("consume", preview.Bag, preview.BagSlot, 1, preview.Material), null);
            if (!cost.Accepted || cost.Changed.Count != 1) throw Error("cosmetics-no-material");
            var slot = quote.Request.Slot;
            var stack = inv.Get(InvContainers.Equipped, slot)!;
            stack.Look = preview.Result;
            var change = new SlotChange(InvContainers.Equipped, slot, stack.ItemId, 1, stack.Hq,
                stack.Condition, false) { Look = stack.Look };
            var model = EquippedModels(inv, rules, c).Single(e => e.Slot == slot);
            if (model.Look != stack.Look) throw Error("cosmetics-model-unavailable");
            c.ClientInventory = inv;
            committed = true;
            return new CosmeticReceipt(state.Revision + 1, [cost.Changed[0] with { Primary = false }, change], model);
        });
        if (!committed) throw Error("cosmetics-already-applied");
        WhenDurable(result.Revision).GetAwaiter().GetResult();
        return result;
    }
}
