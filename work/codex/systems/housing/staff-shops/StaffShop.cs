using System.Text.Json;
using Reimagined.Runs;

// Host-owned lease; the host must re-evaluate the actual estate, actor, slot,
// interaction, currently sellable line and unlimited supply under one actor transaction.
public sealed record StaffOffer(string Owner, string Actor, string RequestId, string Estate, int Slot, int Base,
    string Route, int Shop, int Index, int Sub, int Item, int Price, int Quantity, int StateRequired,
    bool StaffInteractionValid, bool ExactHandlerConditionsConfirmed, bool ShopFlagConfirmed,
    bool NativeLineStateConfirmed, bool UnlimitedSupplyConfirmed);

public interface IStaffOffers
{
    ShopOutcome WithCurrentOffer(Operation operation, Func<StaffOffer,ShopOutcome> action);
}

public sealed class StaffShop
{
    private readonly HashSet<(int,int,string)> routes=[];
    private readonly Dictionary<(int,int),(int Sub,int Item,int Price,int State)> lines=[];
    private readonly ShopCatalog catalog;
    private readonly RunService service;
    private readonly IStaffOffers authority;
    private readonly bool enabled;

    public StaffShop(string file, ShopCatalog catalog, RunService service, IStaffOffers authority, bool enabled=false)
    {
        this.catalog=catalog; this.service=service; this.authority=authority; this.enabled=enabled;
        using var doc=JsonDocument.Parse(File.ReadAllBytes(file));
        var root=doc.RootElement;
        if(root.GetProperty("staticAvailable").GetInt32()!=0) throw new InvalidDataException("unexpected static permission");
        foreach(var p in root.GetProperty("paths").EnumerateArray())
            routes.Add((p.GetProperty("base").GetInt32(),p.GetProperty("shop").GetInt32(),p.GetProperty("routeId").GetString()!));
        foreach(var shop in root.GetProperty("shops").EnumerateObject())
            foreach(var row in shop.Value.EnumerateArray())
            {
                int Read(string name)=>row.GetProperty(name).GetInt32();
                lines.Add((Read("shop"),Read("index")),(Read("sub"),Read("item"),Read("price"),Read("stateRequired")));
            }
    }

    public ShopOutcome Buy(Operation op,string estate,int slot,int shop,int index,int quantity)
    {
        if(!enabled) throw new InvalidOperationException("staff shops disabled");
        return authority.WithCurrentOffer(op,offer=>
        {
            if(offer.Owner!=op.OwnerId || offer.Actor!=op.CharacterId || offer.RequestId!=op.Id
                || offer.Estate!=estate || offer.Slot!=slot || offer.Shop!=shop || offer.Index!=index || offer.Quantity!=quantity
                || !offer.StaffInteractionValid || !offer.ExactHandlerConditionsConfirmed || !offer.ShopFlagConfirmed
                || !offer.NativeLineStateConfirmed || !offer.UnlimitedSupplyConfirmed)
                throw new InvalidOperationException("unverified offer");
            if(!routes.Contains((offer.Base,shop,offer.Route)) || !lines.TryGetValue((shop,index),out var line)
                || line!=(offer.Sub,offer.Item,offer.Price,offer.StateRequired))
                throw new InvalidOperationException("unverified native path or product");
            var def=catalog.Find(shop);
            if(def is null || def.QuestGate.HasValue || index<0 || index>=def.Items.Count
                || def.Items[index]!=new ShopLine(line.Sub,line.Item,line.Price))
                throw new InvalidOperationException("production catalogue differs");
            return service.ShopBuy(op,shop,index,quantity);
        });
    }
}
