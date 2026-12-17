using System.Numerics;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace Reimagined.Runs;

public sealed record CompanyStock(int Category, int Subrow, int Company, int ItemId, string Name, int RequiredRank, int Seals);
public sealed record CompanyDesk(int Company, int Territory, int Instance, int Npc, Vector3 Position);
public sealed record CompanyGrade(int Rank, string Male, string Female);
public sealed record CompanyQuestGate(int Quest, int Company, int? MinimumRank);
public sealed record CompanyIdentity(int Company, string Name, int SealItem, string SealName);

/// <summary>Read just the checked-in registry and its two data tables. Never interpret registry text as code.</summary>
public sealed class CompanyActivityCatalog
{
    private readonly Dictionary<int, CompanyIdentity> companies = [];
    private readonly Dictionary<int, CompanyDesk> desks = [];
    private readonly Dictionary<(int, int), CompanyStock> stock = [];
    private readonly Dictionary<(int, int), CompanyGrade> grades = [];
    private readonly Dictionary<int, CompanyQuestGate> gates = [];

    private CompanyActivityCatalog() { }
    public int StockCount => stock.Count;
    public int GateCount => gates.Count;
    public CompanyIdentity? Company(int id) => companies.GetValueOrDefault(id);
    public CompanyDesk? Desk(int company) => desks.GetValueOrDefault(company);
    public CompanyStock? Find(int category, int subrow) => stock.GetValueOrDefault((category, subrow));
    public CompanyGrade? Grade(int company, int rank) => grades.GetValueOrDefault((company, rank));
    public CompanyQuestGate? Gate(int quest) => gates.GetValueOrDefault(quest);
    public CompanyStock[] List(int company, int category) => stock.Values
        .Where(item => item.Company == company && item.Category == category)
        .OrderBy(item => item.Subrow).ToArray();

    private static JsonDocument Reviewed(string file, string digest)
    {
        string text = File.ReadAllText(file).Replace("\r\n", "\n", StringComparison.Ordinal);
        if (Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(text))) != digest)
            throw new InvalidDataException("company-data-changed");
        return JsonDocument.Parse(text);
    }

    public static CompanyActivityCatalog Load(string project, ItemCatalog items)
    {
        var folder = Path.Combine(project, "data/original-client/e27-sys-grand-company");
        using var registration = Reviewed(Path.Combine(folder, "register.json"),
            "1AABAA349963F9C22F55E54CE6FADF3ACEB4CE75DE4F6F4DB467F06944FBA529");
        var reg = registration.RootElement;
        // rulesDir is part of the pinned manifest above. No dynamic directory selection.
        using var rows = Reviewed(Path.Combine(project, reg.GetProperty("rulesDir").GetString()!, "gc-table.json"),
            "48C598D66A1A2B9AE680C4014E30EC6389389EFFD393CE81447E8D0B21F60505");
        using var shops = Reviewed(Path.Combine(folder, "gc-shop.json"),
            "036350417FC8FBBDF2CFC19522D634024155453277379D68DA4C73CC56B42465");
        var data = rows.RootElement;
        var shop = shops.RootElement;
        var result = new CompanyActivityCatalog();
        static int I(JsonElement row, string key) => row.GetProperty(key).GetInt32();
        static string S(JsonElement row, string key) => row.GetProperty(key).GetString()!;
        static void Require(bool valid)
        {
            if (!valid) throw new InvalidDataException("company-catalog-conflict");
        }

        foreach (var pair in data.GetProperty("grandCompanies").EnumerateObject())
        {
            int id = I(pair.Value, "id");
            var seal = pair.Value.GetProperty("seal");
            var reference = shop.GetProperty("sealItems").GetProperty(pair.Name);
            int currency = I(seal, "itemId");
            Require(currency == I(reference, "itemId") && S(seal, "name") == S(reference, "name") &&
                items.Find(currency) is { Stack: 200000 } coin && coin.Name == S(seal, "name"));
            result.companies.Add(id, new(id, S(pair.Value, "name"), currency, S(seal, "name")));
            foreach (var row in data.GetProperty("ranks").EnumerateArray())
            {
                int rank = I(row, "rank");
                if (rank == 0) continue;
                var names = row.GetProperty("names").GetProperty(pair.Name);
                result.grades.Add((id, rank), new(rank, S(names, "male"), S(names, "female")));
            }
        }
        foreach (var npc in data.GetProperty("gcNpcs").EnumerateArray())
        foreach (var handler in npc.GetProperty("handlers").EnumerateArray())
        {
            if (S(handler, "kind") != "GCShop") continue;
            var handlerId = I(handler, "handlerId");
            int company = I(shop.GetProperty("shops").GetProperty(handlerId.ToString(System.Globalization.CultureInfo.InvariantCulture)), "grandCompany");
            Require(result.Company(company)?.Name == S(handler, "label"));
            var point = npc.GetProperty("position");
            result.desks.Add(company, new(company, I(npc, "territoryId"), I(npc, "instanceId"), I(npc, "enpcBaseId"),
                new Vector3(point[0].GetSingle(), point[1].GetSingle(), point[2].GetSingle())));
        }
        foreach (var row in data.GetProperty("gcGatedQuests").EnumerateArray())
        {
            // The three reward-only rows carry no membership gate.
            if (row.GetProperty("grandCompany").ValueKind == JsonValueKind.Null) continue;
            int company = I(row, "grandCompany");
            int quest = I(row, "questId");
            var rank = row.GetProperty("grandCompanyRank");
            result.gates.Add(quest, new(quest, company, rank.ValueKind == JsonValueKind.Null ? null : rank.GetInt32()));
        }
        foreach (var row in shop.GetProperty("items").EnumerateArray())
        {
            // The source has 54 blank subrows. Never shift the following subrow numbers.
            int item = I(row, "itemId");
            if (item == 0) continue;
            int cat = I(row, "category"), sub = I(row, "subrow"), gc = I(row, "grandCompany");
            var entry = new CompanyStock(cat, sub, gc, item, S(row, "name"), I(row, "requiredRank"), I(row, "seals"));
            Require(entry.Seals > 0 && result.Grade(gc, entry.RequiredRank) is not null &&
                items.Find(item) is { } definition && definition.Name == entry.Name &&
                (definition.GrandCompany == 0 || definition.GrandCompany == gc));
            result.stock.Add((cat, sub), entry);
        }
        Require(result.companies.Count == 3 && result.desks.Count == 3 && result.stock.Count == 857 &&
            result.grades.Count == 57 && result.gates.Count == 21);
        return result;
    }
}
