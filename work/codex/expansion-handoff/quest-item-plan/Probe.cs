using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;
using P=Reimagined.Runs.QuestItemPlan;

const string path="data/original-client/quests/complete.json";
using var raw=JsonDocument.Parse(File.ReadAllBytes(path));
var defs=raw.RootElement.GetProperty("quests").EnumerateArray().ToDictionary(r=>r.GetProperty("questId").GetInt32());
var quests=new QuestRules(QuestCatalog.Load(path));
var original=ItemCatalog.Load("data/original-client/items/items.json");
var rules=new InventoryRules(original);
var data=JsonSerializer.Deserialize<Batch>(File.ReadAllBytes("cases.json"),new JsonSerializerOptions(JsonSerializerDefaults.Web))!;
int tests=0,previews=0,options=0,fixedOnly=0,mixed=0,hq=0,full=0,late=0,held=0,none=0;
int unique=0,merge=0,split=0,opposite=0,missing=0,ordinary=0,changed=0,guards=0;
var fixedSeen=new HashSet<(int,int)>();
var optionalSeen=new HashSet<(int,int)>();
var badCatalog=new HashSet<int>();
void Check(bool ok,string reason) { tests++; if(!ok) throw new InvalidOperationException(reason); }
Check(defs.Count==5239 && quests.Catalog.Quests.Count==5239,"catalog");
var itemIds=data.Rows.SelectMany(r=>r.Items.Concat(r.OptionalItems)).Select(x=>x.Item).ToHashSet();
var fillers=new Dictionary<int,ItemRow>();
ItemRow Filler(int container)
{
    if(!fillers.ContainsKey(container)) fillers[container]=original.Rows.Values.First(v=>
        v.Id>19 && !v.Unique && !itemIds.Contains(v.Id) && rules.CanHold(container,v) && v.Stack>=1);
    return fillers[container];
}
ClientInventory Blocked(IEnumerable<int> containers,int empty)
{
    var bag=new ClientInventory{Gil=307};
    foreach(int c in InvContainers.Bags.Concat(containers).Distinct())
    {
        var row=Filler(c);
        for(int i=0;i<InvContainers.Capacity(c);i++)
            if(c!=0 || i>=empty) bag.Set(c,i,new ItemStack{ItemId=row.Id,Quantity=row.Stack});
    }
    return bag;
}
static string State(ClientInventory inv,ClientQuestLog log) =>
    JsonSerializer.Serialize(new{inv.Version,inv.Gil,inv.Containers,log});
static JsonElement Alter(JsonElement row,string family,string field,JsonNode val)
{
    var copy=JsonNode.Parse(row.GetRawText())!;
    copy["rewards"]![family]![0]![field]=val;
    return JsonSerializer.SerializeToElement(copy);
}

foreach(var spec in data.Rows.Concat(data.Open))
{
    int id=spec.Id;
    var q=quests.Catalog.Find(id)!;
    int npc=q.ReceiverNpc;
    var def=defs[id];
    var log=new ClientQuestLog();
    var progress=new QuestProgress{Seq=255,Slot=0};
    log.Active.Add(id,progress);
    var source=new ClientInventory{Gil=307};
    var paid=new HashSet<int>();
    P.Result Ask(ClientInventory inv,int choice,bool supplement=true,bool enabled=true,JsonElement? doc=null,int? actor=null)
    {
        var before=State(inv,log);
        var result=P.Preview(rules,inv,quests,log,paid,doc??def,id,actor??npc,choice,enabled,supplement);
        Check(before==State(inv,log),"source changed "+id);
        Check(result.Fits ? result.Preview.Count>0 && result.Reason==null : result.Preview.Count==0 && result.Reason!=null,
              "partial result "+id);
        return result;
    }
    if(spec.Status!="items")
    {
        for(int pick=-1;pick<spec.OptionalItems.Length;pick++)
            Check(Ask(source,pick).Reason=="unverified-or-no-items","off-list "+id);
        if(spec.Status=="OPEN") held++; else none++;
        continue;
    }
    bool choice=spec.OptionalItems.Length!=0;
    int initial=choice?0:-1;
    Check(P.Preview(rules,source,quests,log,paid,def,id,npc,initial).Reason=="disabled","default");
    Check(Ask(source,initial,enabled:false).Reason=="disabled","off");
    Check(Ask(source,initial,actor:npc+1).Reason=="not-pending","wrong receiver");
    Check(Ask(source,choice?-1:0).Reason=="choice" && Ask(source,-2).Reason=="choice" &&
          Ask(source,spec.OptionalItems.Length).Reason=="choice","wrong slot");
    progress.Seq=1;
    Check(Ask(source,initial).Reason=="not-pending","early");
    progress.Seq=255;
    log.Active.Remove(id);
    Check(Ask(source,initial).Reason=="not-pending","inactive");
    log.Active.Add(id,progress);
    log.Completed.Add(id);
    Check(Ask(source,initial).Reason=="not-pending","complete");
    log.Completed.Remove(id);
    paid.Add(id);
    Check(Ask(source,initial).Reason=="not-pending","paid");
    paid.Clear();
    var family=choice?"optionalItems":"items";
    Check(Ask(source,initial,doc:Alter(def,family,"count",0)).Reason=="definition-mismatch","wrong count");
    Check(Ask(source,initial,doc:Alter(def,family,"stain",1)).Reason=="definition-mismatch","stain");
    Check(Ask(source,initial,doc:Alter(def,family,"itemId",1)).Reason=="definition-mismatch","item");
    Check(Ask(source,initial,doc:Alter(def,family,"hq",!choice || spec.OptionalItems[0].Hq!=true)).Reason=="definition-mismatch","quality");
    Check(Ask(source,initial,doc:default(JsonElement)).Reason=="definition-mismatch","bad document");
    guards++;
    foreach(int pick in choice?Enumerable.Range(0,spec.OptionalItems.Length):new[]{-1})
    {
        var expected=spec.Items.Concat(pick<0?Array.Empty<Award>():new[]{spec.OptionalItems[pick]}).ToArray();
        var baseline=Ask(source,pick,supplement:false);
        var unavailable=expected.Where(x=>original.Find(x.Item)==null).ToArray();
        if(unavailable.Length>0)
        {
            Check(unavailable.Length==1 && baseline.Reason=="missing-item","absent "+id);
            badCatalog.Add(unavailable.Single().Item);
            missing++;
        }
        else
        {
            Check(baseline.Fits,$"baseline {id} {pick} {baseline.Reason}");
            ordinary++;
        }
        var preview=Ask(source,pick);
        Check(preview.Fits,$"capacity {id} {pick} {preview.Reason}");
        Check(Ask(source,pick).Preview.SequenceEqual(preview.Preview),"repeat");
        Check(baseline.Fits ? preview.Preview.SequenceEqual(baseline.Preview) :
              unavailable.All(a=>original.Find(a.Item)==null),"catalog mutated");
        var changes=preview.Preview;
        Check(changes.Count==expected.Length && changes.All(s=>s.Primary && s.Quantity>0),"slot count "+id);
        Check(changes.Select(s=>(s.Container,s.Slot)).Distinct().Count()==changes.Count,"slot collision");
        foreach(var a in expected)
        {
            var s=changes.Single(x=>x.ItemId==a.Item);
            Check(s.Quantity==a.Count && s.Hq==a.Hq && a.Stain==0,"result "+id);
            var expectedContainer=a.FirstSlot<0?0:InvContainers.ArmouryForSlot(a.FirstSlot);
            Check(s.Container==expectedContainer,$"destination {id} {a.Item} {s.Container} != {expectedContainer}");
        }
        foreach(var a in spec.Items) fixedSeen.Add((id,a.Slot));
        if(pick>=0)
        {
            optionalSeen.Add((id,pick)); options++;
            if(spec.Items.Length>0) mixed++;
            if(spec.OptionalItems[pick].Hq==true) hq++;
        }
        else fixedOnly++;
        var containers=changes.Select(s=>s.Container).Distinct().ToArray();
        var blocked=Blocked(containers,0);
        Check(Ask(blocked,pick).Reason=="bag-full","full "+id); full++;
        if(expected.Length>1)
        {
            var near=Blocked(containers,expected.Length-1);
            Check(Ask(near,pick).Reason=="bag-full","late full "+id); late++;
        }
        var last=expected.Last();
        var row=original.Find(last.Item);
        if(last.Unique)
        {
            var dupe=source.Clone();
            dupe.Set(0,2,new ItemStack{ItemId=last.Item});
            Check(Ask(dupe,pick).Reason=="unique-already-owned","unique "+id); unique++;
        }
        if(row!=null && !row.Unique && row.Stack>last.Count && row.Slots.Count==0)
        {
            var stack=source.Clone();
            bool high=last.Hq!.Value;
            stack.Set(0,12,new ItemStack{ItemId=last.Item,Quantity=1,Hq=high});
            var merged=Ask(stack,pick);
            Check(merged.Fits && merged.Preview.Any(s=>s.Container==0 && s.Slot==12 && s.ItemId==last.Item &&
                s.Quantity==last.Count+1 && s.Hq==high),"merge "+id); merge++;
            if(last.Count>1)
            {
                stack.Get(0,12)!.Quantity=row.Stack-1;
                var more=Ask(stack,pick);
                Check(more.Fits && more.Preview.Any(s=>s.Container==0 && s.Slot==12 && s.Quantity==row.Stack) &&
                    more.Preview.Any(s=>s.ItemId==last.Item && s.Slot!=12 && s.Quantity==last.Count-1 && s.Hq==high),"split"); split++;
            }
            if(row.CanHq)
            {
                stack.Get(0,12)!.Hq=!high;
                stack.Get(0,12)!.Quantity=1;
                var separate=Ask(stack,pick);
                Check(separate.Fits && separate.Preview.All(s=>s.Slot!=12 || s.Container!=0) &&
                    separate.Preview.Any(s=>s.ItemId==last.Item && s.Quantity==last.Count && s.Hq==high),"wrong quality merged");
                opposite++;
            }
        }
        changed+=changes.Count;
        previews++;
    }
}
Check(held==24 && none==364 && guards==349 && previews==1093 && fixedOnly==124 && options==969,"coverage");
Check(fixedSeen.Count==156 && optionalSeen.Count==969 && mixed==37 && hq==432,"selection coverage");
Check(badCatalog.SetEquals(data.Missing) && missing==21 && ordinary==1072,"supplement");
Check(full==previews && late>=mixed && unique>0 && merge>0 && split>0 && opposite>0,"edge cases");
Console.WriteLine(JsonSerializer.Serialize(new{tests,previews,options,fixedOnly,mixed,hq,full,late,held,none,unique,
    merge,split,opposite,missing,ordinary,changed,guards,fixedSlots=fixedSeen.Count,choiceSlots=optionalSeen.Count}));
record Award(int Slot,int Item,int Count,bool? Hq,int Stain,int FirstSlot,bool Unique);
record Case(int Id,string Status,Award[] Items,Award[] OptionalItems);
record Batch(Case[] Rows,Case[] Open,int[] Missing);
