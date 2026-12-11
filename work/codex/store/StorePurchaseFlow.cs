using Reimagined.Runs;

internal static class StorePurchaseFlow
{
    public static void Check(Func<string, int, RunService> fresh, Func<Operation> op,
        Func<RunService, int, int> bagCount, StoreCatalog catalog)
    {
        var products = catalog.Items.Values.Where(p => p.Category == "minion" && p.Price > 0)
            .OrderBy(p => p.ItemId).Take(2).ToArray();
        if (products.Length != 2)
            throw new InvalidDataException("two different priced minions required");
        var first = products[0];
        var second = products[1];
        using var service = fresh("purchase-flow", first.Price);
        if (bagCount(service, first.ItemId) != 0 || bagCount(service, second.ItemId) != 0)
            throw new InvalidDataException("products must start unowned");
        var bought = service.StoreBuy(op(), first.ItemId, 0, false);
        if (!bought.Accepted || bought.Total != first.Price || bought.Balance != 0 ||
            bagCount(service, StoreCatalog.Currency) != 0 || bagCount(service, first.ItemId) != 1)
            throw new InvalidDataException("first purchase must charge exact price and deliver one item");
        var refused = service.StoreBuy(op(), second.ItemId, 0, false);
        if (refused.Accepted || refused.Reason != "not-enough-currency" || refused.Changed.Count != 0 ||
            bagCount(service, StoreCatalog.Currency) != 0 || bagCount(service, first.ItemId) != 1 ||
            bagCount(service, second.ItemId) != 0)
            throw new InvalidDataException("unaffordable second purchase must preserve currency and both bag counts");
    }
}
