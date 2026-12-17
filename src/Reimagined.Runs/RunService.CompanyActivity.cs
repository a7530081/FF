namespace Reimagined.Runs;

public sealed record CompanyBalance(int Company, int? Rank, int? Seals, long? Revision, string? Unavailable);
public sealed record CompanyReceipt(CompanyBalance Balance, CompanyStock Item, List<SlotChange> Changed);

public sealed partial class RunService
{
    public CompanyActivityCatalog LoadCompanyCatalog(string project) =>
        CompanyActivityCatalog.Load(project, ItemRules().Items);

    private static CompanyBalance CompanyOf(Career career)
    {
        int company = CompanyActivityRules.PaidCompany(career);
        if (company == 0) return new(0, null, null, null, "company-enlistment-unverified");
        if (CompanyActivityRules.VerifiedRank(career) is null || career.ClientCompany is not { } balance)
            return new(company, null, null, null, "company-account-unverified");
        return new(company, balance.Rank, balance.Seals, balance.Revision, null);
    }

    public CompanyBalance CompanyStatus(Operation actor) => store.Read(state => CompanyOf(Own(state, actor)));

    public static string? CompanyStockBlock(CompanyBalance balance, CompanyStock row)
    {
        if (balance.Company == 0) return "company-enlistment-unverified";
        if (row.Company != balance.Company) return "company-wrong-company";
        if (balance.Unavailable != null || !balance.Rank.HasValue || !balance.Seals.HasValue)
            return "company-account-unverified";
        if (balance.Rank < row.RequiredRank) return "company-rank-too-low";
        return balance.Seals < row.Seals ? "company-insufficient-seals" : null;
    }

    // A caller selects one reviewed row only. The serving host resolves the interaction from the actual player position.
    // Price, item, rank and currency are re-read under the save lock. No operation mints currency or promotes a rank.
    public CompanyReceipt ExchangeCompanyItem(Operation actor, CompanyActivityCatalog catalog, int category,
        int subrow, int vendorInstance, long revision)
    {
        if (!CompanyActivityRules.Enabled) throw Error("company-disabled");
        var row = catalog.Find(category, subrow) ?? throw Error("company-invalid-stock");
        if (catalog.Desk(row.Company)?.Instance != vendorInstance) throw Error("company-wrong-merchant");
        var receipt = store.Mutate(actor, new { kind = "company-exchange", actor.CharacterId, category,
            subrow, vendorInstance, revision, row.ItemId, row.Seals, row.RequiredRank }, state =>
        {
            var career = Own(state, actor);
            RequireOutsideRunOrField(state, career);
            var balance = CompanyOf(career);
            if (balance.Unavailable is { } missing) throw Error(missing);
            if (revision != balance.Revision || revision == long.MaxValue) throw Error("company-stale-revision");
            if (CompanyStockBlock(balance, row) is { } refused) throw Error(refused);

            var rules = ItemRules();
            if (rules.Items.Find(row.ItemId) is not { } target || target.Name != row.Name ||
                (target.GrandCompany != 0 && target.GrandCompany != row.Company))
                throw Error("company-item-unavailable");
            var inventory = InventoryOf(career, rules, []).Clone();
            var added = rules.Add(inventory, row.ItemId, 1);
            if (!added.Accepted) throw Error(added.Reason ?? "company-item-refused");
            var account = career.ClientCompany!;
            career.ClientInventory = inventory;
            career.ClientCompany = account with { Seals = account.Seals - row.Seals, Revision = revision + 1 };
            return new CompanyReceipt(CompanyOf(career), row, added.Changed);
        });
        WhenDurable(Revision).GetAwaiter().GetResult();
        return receipt;
    }
}
