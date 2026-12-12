using Reimagined.Runs;
using System.Text.Json;
Directory.SetCurrentDirectory(args.Single());
const string items="data/original-client/items/items.json";
var shopcat=ShopCatalog.Load("data/original-client/items/shops.json",items);
var service=new RunService(JobData.LoadManifest("data/jobs"),Path.GetFullPath("fixture/character.json"));
service.AttachItems(ItemCatalog.Load(items),StarterData.Load(Environment.CurrentDirectory));
service.AttachQuests(QuestCatalog.Load("data/original-client/quests/playable.json"),shopcat);
var confirmed=JsonSerializer.Deserialize<StaffOffer>(File.ReadAllBytes("offer.json"))!;
var authority=new FixtureAuthority(confirmed);
var active=new StaffShop("allowed.json",shopcat,service,authority,true);
var off=new StaffShop("allowed.json",shopcat,service,authority);
Operation Op(string id)=>new(id,"owner","character");
service.CreateCharacter(Op("create"),"THM");
var buy=Op(confirmed.RequestId);
ShopOutcome Attempt(StaffShop gate,Operation op)=>gate.Buy(op,confirmed.Estate,confirmed.Slot,confirmed.Shop,confirmed.Index,confirmed.Quantity);
int rejected=0;
void Reject(Action run){try{run();}catch(InvalidOperationException){rejected++;return;}throw new Exception("expected refusal");}
Reject(()=>Attempt(off,buy));
foreach(var invalid in new[]{confirmed with{StaffInteractionValid=false},confirmed with{ExactHandlerConditionsConfirmed=false},
    confirmed with{ShopFlagConfirmed=false},confirmed with{NativeLineStateConfirmed=false},confirmed with{UnlimitedSupplyConfirmed=false},
    confirmed with{Base=1},confirmed with{Route="mismatched"},confirmed with{Index=99999},confirmed with{Price=1},
    confirmed with{Sub=999},confirmed with{Item=1},confirmed with{StateRequired=0},confirmed with{Actor="another"},
    confirmed with{Estate="other"},confirmed with{Quantity=10},confirmed with{RequestId="another"}})
{
    authority.Current=invalid;
    Reject(()=>Attempt(active,buy));
}
authority.Current=confirmed with{RequestId="poor"};
if(Attempt(active,Op("poor")).Reason!="not-enough-gil")throw new Exception("insufficient funds");
service.ChangeGil(Op("synthetic-funds"),30);
authority.Current=confirmed;
int Before(string id)=>service.GetInventorySnapshot(Op(id)).Slots.Where(x=>x.ItemId==confirmed.Item).Sum(x=>x.Quantity);
int initial=Before("before");
var purchases=await Task.WhenAll(Task.Run(()=>Attempt(active,buy)),Task.Run(()=>Attempt(active,buy)));
if(!purchases.All(r=>r.Accepted && r.Total==4 && r.GilAfter==26) || Before("after")!=initial+2
    || service.GetCharacter("owner","character").Career.Gil!=26)throw new Exception("purchase replay");
authority.Current=confirmed with{StaffInteractionValid=false};
Reject(()=>Attempt(active,buy));
File.WriteAllText("result.json",JsonSerializer.Serialize(new{item=confirmed.Item,unit=confirmed.Price,qty=2,balanceBefore=30,balanceAfter=26,inventoryDelta=2,refusals=rejected,concurrentRequests=2}));

sealed class FixtureAuthority(StaffOffer initial):IStaffOffers
{
    private readonly object sync=new();
    public StaffOffer Current=initial;
    public ShopOutcome WithCurrentOffer(Operation op,Func<StaffOffer,ShopOutcome> body)
    {
        lock(sync) return body(Current);
    }
}
