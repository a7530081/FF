using System.Collections.Immutable;
using System.Text.Json;
using Reimagined.Runs;

var prior = new QuestRules(QuestCatalog.Load(args[0]));
var guarded = new QuestRules(QuestCatalog.Load(args[1]));
using var examples = JsonDocument.Parse(File.ReadAllBytes(args[2]));
var inventory = new InventoryRules(ItemCatalog.Load(args[3]));
int checks=0, upgrades=0, crystals=0, queries=0;
void Must(bool pass, string message)
{
    if (!pass) throw new InvalidDataException(message);
    ++checks;
}
int[] Read(JsonElement data) => data.EnumerateArray().Select(i=>i.GetInt32()).ToArray();
int I(JsonElement row,string prop) => row.GetProperty(prop).GetInt32();
var journal = new AnimaJournal();
foreach (int id in new[] { 67820,67933 })
{
    var row=examples.RootElement.GetProperty(id.ToString());
    var point=new AnimaPoint(I(row,"receiver"),I(row,"level"),I(row,"territory"));
    var quest=guarded.Catalog.Find(id)!;
    int material=I(row,"item"), count=I(row,"quantity");
    JsonElement[] jobs=id==67820 ? row.GetProperty("gear").EnumerateArray().ToArray() : [default];
    foreach (var r in jobs)
    {
        int job=id==67820 ? I(r,"job") : 19;
        string code=id==67820 ? r.GetProperty("code").GetString()! : "PLD";
        int[] give=id==67820 ? Read(r.GetProperty("give")) : [];
        int[] receive=id==67820 ? Read(r.GetProperty("receive")) : [16932];
        var log=new ClientQuestLog();
        var inv=new ClientInventory();
        var actor=new Career { OwnerId="fixture", CharacterId=$"{id}-{job}", ClientInventory=inv, ClientQuests=log,
                               SelectedJobId=code, Gil=30 };
        Operation Op(string label) => new($"{id}-{job}-{label}",actor.OwnerId,actor.CharacterId);
        Must(!guarded.Catalog.Reachable(id),"unguarded registration");
        Must(guarded.AcceptBlock(log,quest,code,60,0)=="prerequisite","history");
        log.Completed.Add(I(row,"previous"));
        Must(guarded.AcceptBlock(log,quest,code,59,0)=="level","level");
        Must(guarded.AcceptBlock(log,quest,code,60,0)==null,"eligibility");
        var (progress,entry)=guarded.Accept(log,quest,job);
        Must(entry.Seq==255 && progress.AcceptJob==job,"accept");
        Must(prior.CompleteBlock(log,prior.Catalog.Find(id)!,point.Npc)==null,"expected old bypass");
        Must(guarded.CompleteBlock(log,quest,point.Npc)=="not-ready" &&
             !guarded.HandOver(log,quest,point.Npc).Ok && !guarded.Talk(log,quest,point.Npc).Ok,"ordinary bypass");
        var accept=new AnimaAcceptance(Op("accept"),id,job);
        var other=accept with { Op=Op("prior") };
        var trade=new AnimaTrade(accept,Op("trade").Id,point,2,true,1,
                                 [new(0,0,material,count-1),new(1,2,material,1)]);
        var reply=new AnimaReply(accept,trade.Id,3,true);
        AnimaTrade? gear=id==67820 ? new AnimaTrade(accept,Op("gear").Id,point,2,true,1,
            give.Select((item,index)=>new AnimaSlot(InvContainers.ArmouryForSlot(index),0,item,1)).ToImmutableArray()) : null;
        AnimaPlan? Plan(AnimaTrade? input, AnimaTrade? proof, AnimaReply? confirmation,
                        AnimaPoint? where=null, AnimaAcceptance? attempt=null, Operation? who=null, int? zero=0) =>
            journal.Propose(guarded,inventory,actor,attempt??accept,who??Op("submit"),where??point,
                            zero,proof,input,confirmation,true);
        Must(Plan(trade,gear,reply)==null,"no bag");
        // Synthetic input only. Test the real inventory model without creating player state.
        inv.Set(0,0,new ItemStack { ItemId=material,Quantity=count-1 });
        Must(Plan(trade,gear,reply)==null,"short by one");
        inv.Set(1,2,new ItemStack { ItemId=material,Quantity=3 });
        if (gear!=null)
        {
            foreach (var pick in gear.Cost)
            {
                Must(Plan(trade,gear,reply)==null,"missing previous equipment");
                Must(inventory.Items.Find(pick.Item) is { Unique:true } item && inventory.Items.UsableBy(item,code),
                     "input equipment category");
                inv.Set(pick.Container,pick.Slot,new ItemStack { ItemId=pick.Item });
            }
            Must(Plan(trade,null,reply)==null && Plan(trade,gear with { Result=0 },reply)==null,"fake trade");
            Must(Plan(trade,gear with { Id=trade.Id },reply)==null,"duplicate receipt");
            Must(Plan(trade,gear with { Attempt=other },reply)==null,"fake from another attempt");
            inv.Set(InvContainers.Equipped,0,new ItemStack { ItemId=give[0] });
            if (give.Length==2) inv.Set(InvContainers.Equipped,1,new ItemStack { ItemId=give[1] });
            Must(Plan(trade,gear,reply)==null,"still equipped");
            inv.Set(InvContainers.Equipped,0,null);
            inv.Set(InvContainers.Equipped,1,null);
            actor.Gil=InvContainers.MaxGil;
            Must(Plan(trade,gear,reply)==null,"gil cap");
            actor.Gil=30;
            actor.SelectedJobId="ARM"; // Upgrade uses the recorded acceptance job.
        }
        else
        {
            Must(Plan(trade,trade with { Id=Op("extra").Id },reply)==null,"extra receipt");
            var saved=actor.ClientInventory;
            var full=new ClientInventory();
            foreach (var bag in InvContainers.Bags)
                for (int i=0;i<InvContainers.Capacity(bag);++i)
                    full.Set(bag,i,new ItemStack { ItemId=material,Quantity=count+1 });
            actor.ClientInventory=full;
            Must(Plan(trade,null,reply)==null && full.Get(1,2)!.Quantity==count+1,"full bag");
            actor.ClientInventory=saved;
        }
        Must(journal.Propose(guarded,inventory,actor,accept,Op("submit"),point,0,gear,trade,reply)==null,"default");
        Must(Plan(trade,gear,reply,zero:null)==null && Plan(trade,gear,reply,zero:255)==null,"sequence");
        Must(Plan(null,gear,reply)==null && Plan(trade,gear,null)==null,"missing receipt");
        Must(Plan(trade,gear,reply,attempt:other)==null,"different acceptance");
        Must(Plan(trade,gear,reply,who:Op("submit") with { OwnerId="foreign" })==null,"owner");
        Must(Plan(trade,gear,reply,who:Op("submit") with { CharacterId="foreign" })==null,"character");
        foreach (var bad in new[] { point with { Npc=1 }, point with { LevelRow=1 }, point with { Territory=1 } })
            Must(Plan(trade,gear,reply,where:bad)==null,"placement");
        foreach (var bad in new[] { trade with { Result=0 }, trade with { Scene=3 }, trade with { NormalInventory=false },
            trade with { At=point with { LevelRow=2 } }, trade with { Attempt=other }, trade with { Cost=default },
            trade with { Cost=[trade.Cost[0],trade.Cost[0]] }, trade with { Cost=[trade.Cost[0]] },
            trade with { Cost=[trade.Cost[0],trade.Cost[1] with { Count=2 }] },
            trade with { Cost=[trade.Cost[0],trade.Cost[1] with { Item=15841 }] },
            trade with { Cost=[trade.Cost[0],trade.Cost[1] with { Slot=4 }] } })
            Must(Plan(bad,gear,reply)==null,"invalid material");
        foreach (var bad in new[] { reply with { Scene=2 }, reply with { Confirmed=false },
            reply with { Attempt=other }, reply with { TradeId="foreign" } })
            Must(Plan(trade,gear,bad)==null,"cancellation or mismatched reward");
        inv.Get(0,0)!.Hq=true;
        Must(Plan(trade,gear,reply)==null,"impossible HQ");
        inv.Get(0,0)!.Hq=false;
        inv.Set(1,5,new ItemStack { ItemId=receive[^1] });
        Must(Plan(trade,gear,reply)==null,"unique conflict");
        inv.Set(1,5,null);
        actor.RewardedQuestIds.Add(id);
        Must(Plan(trade,gear,reply)==null,"already paid");
        actor.RewardedQuestIds.Remove(id);
        Must(Plan(trade,gear,reply)!=null,"valid transaction");
        var plan=Plan(trade,gear,reply)!;
        Must(plan.Candidate.Count(material)==2 && plan.Candidate.Gil==30+I(row,"gil"),"payment");
        Must(give.All(i=>plan.Candidate.Count(i)==0) && receive.All(i=>plan.Candidate.Count(i)==1),"inventory");
        Must(inv.Count(material)==count+2 && give.All(i=>inv.Count(i)==1) && receive.All(i=>inv.Count(i)==0)
             && actor.Gil==30 && !log.Completed.Contains(id) && log.Active[id].Seq==255,"mutated fixture");
        journal=plan.Next;
        Must(Plan(trade,gear,reply)==null && Plan(trade,gear,reply,who:Op("again"))==null,"replay");
        if (id==67820) ++upgrades; else ++crystals;
    }
}
Must(guarded.Catalog.Find(67870)==null,"query registered as quest");
var query=examples.RootElement.GetProperty("67870");
var ulan=new AnimaPoint(1017108,6323247,478);
var user=new Career { OwnerId="fixture", CharacterId="query", ClientQuests=new(), ClientInventory=new(), SelectedJobId="PLD" };
var op=new Operation("query",user.OwnerId,user.CharacterId);
var bagData=user.ClientInventory;
void Equip(int main,int off)
{
    bagData.Set(InvContainers.Equipped,0,new ItemStack { ItemId=main });
    bagData.Set(InvContainers.Equipped,1,off==0 ? null : new ItemStack { ItemId=off });
}
var pairs=query.GetProperty("knight").EnumerateArray().Select(Read).ToArray();
Equip(pairs[0][0],pairs[0][1]);
Must(AnimaJournal.Query(user,op,ulan,60,0,2,1,true)==null,"missing predecessor");
user.ClientQuests.Completed.Add(67864);
Must(AnimaJournal.Query(user,op,ulan,60,0,2,1)==null,"default query");
foreach (var pair in pairs)
{
    Equip(pair[0],pair[1]);
    Must(AnimaJournal.Query(user,op,ulan,60,0,2,1,true)?.Sand==0,"zero sand");
    ++queries;
    foreach (var wrong in pairs.Where(p=>p!=pair))
    {
        Equip(pair[0],wrong[1]);
        Must(AnimaJournal.Query(user,op,ulan,60,0,2,1,true)==null,"mismatched knight pair");
    }
}
bagData.Set(1,3,new ItemStack { ItemId=15841,Quantity=7 });
foreach (int item in Read(query.GetProperty("other")))
{
    var weapon=inventory.Items.Find(item)!;
    user.SelectedJobId=examples.RootElement.GetProperty("67820").GetProperty("gear").EnumerateArray()
        .Select(row=>row.GetProperty("code").GetString()!).Single(code=>inventory.Items.UsableBy(weapon,code));
    Equip(item,0);
    Must(AnimaJournal.Query(user,op,ulan,60,0,2,1,true)?.Sand==7,"non-knight query");
    ++queries;
}
var prices=AnimaJournal.Query(user,op,ulan,60,0,2,2,true)!.Value.Prices;
Must(prices.Length==13 && prices.All(p=>p.Receive==2 && p.Cost.Length>0),"prices");
foreach (var recipe in query.GetProperty("exchange").EnumerateArray())
{
    var price=prices.Single(p=>p.Row==I(recipe,"id"));
    Must(price.Order==I(recipe,"order") && price.Category==I(recipe,"category") &&
         price.Cost.SequenceEqual(recipe.GetProperty("cost").EnumerateArray().Select(Read).Select(x=>(x[0],x[1]))),"recipe");
}
Must(AnimaJournal.Query(user,op,ulan,60,0,1,1,true)==null &&
     AnimaJournal.Query(user,op,ulan,60,0,2,3,true)==null &&
     AnimaJournal.Query(user,op,ulan,60,1,2,1,true)==null &&
     AnimaJournal.Query(user,op,ulan,59,0,2,1,true)==null &&
     AnimaJournal.Query(user,op,ulan with { Territory=402 },60,0,2,1,true)==null,"invalid path");
Equip(13223,13236);
Must(AnimaJournal.Query(user,op,ulan,60,0,2,1,true)==null,"nonmatching weapon");
Must(upgrades==13 && crystals==1 && queries==52 && bagData.Count(15841)==7 &&
    !user.ClientQuests.Completed.Contains(67870) && !user.ClientQuests.Active.ContainsKey(67870),"scope");
Console.WriteLine(JsonSerializer.Serialize(new { checks,upgrades,crystals,queries,prices=prices.Length,actualAwards=0 }));
