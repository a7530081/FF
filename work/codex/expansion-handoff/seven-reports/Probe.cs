#nullable enable
using System.Text.Json;
using Reimagined.Runs;
using S=Reimagined.Runs.StoryDuty;
using P=Reimagined.Runs.PhysicalDuty;
using E=Reimagined.Runs.DutyObjective;
using T=Reimagined.Runs.DutyTurnIn;
using R=Reimagined.Runs.RunService;
var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int n=0,denied=0,checks=0;
var stages=new List<int>();
Operation Op()=>new($"single-{++n}","offline","10");
void Check(bool pass,string why){if(!pass)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome a){Check(!a.Accepted && a.Reward==null,"unsafe "+n);denied++;}
int paid=0,full=0,hq=0;
var rows=JsonSerializer.Deserialize<Row[]>(File.ReadAllText("reports.json"),new JsonSerializerOptions(JsonSerializerDefaults.Web))!;
foreach(var r in rows)
foreach(int pick in r.Picks.Length==0?new[]{-1}:Enumerable.Range(0,r.Picks.Length)){
    int id=r.Id;
    var k=new R.RouteKey("offline","10",id,100+pick);
    var other=k with {Attempt=300};
    R.RouteLedger? ledger=new(k,255,null,null,null);
    R Open(string prefix){
        var s=new R(jobs,Path.GetFullPath($"{prefix}-{id}-{pick}.json"));
        s.AttachItems(items,starter);s.AttachQuests(book);
        s.AttachRouteLedger((o,a,q)=>ledger);
        return s;
    }
    void Seed(R s,int stage){
        s.CreateCharacter(Op(),"GLA");
        s.AtLastDuty(Op(),id,stage);
    }
    var actor=new R.SceneActor(r.Target[0],r.Target[1],r.Target[2],r.Target[3]);
    var visit=new R.SceneVisit(k,actor,new(r.Scene,[],id==68043?[1019571,1019571,1019544,1019710]:[],[]),null,true,true,true,false);
    var pay=Op();
    var choice=pick<0?null:r.Picks[pick];
    var p=new R.SingleSlotProof(k,pay.Id,actor,r.Scene,true,false,false,true,false,id==69985?true:null,pick,
        choice?[0].GetInt32()??0,choice?[2].GetBoolean(),1,2,3,4,5,6,
        id==68043?[1045261,1045262]:[],id==68043?[6980376,6980404]:[]);
    var expected=r.Fixed.Concat(choice==null?Array.Empty<JsonElement[]>():new[]{choice}).ToArray();
    using(var s=Open("early")){
        Seed(s,1);
        No(s.SingleSlotReport(pay,k,visit,pick,(_,_)=>p,true));
        Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==1,"early");
    }
    if(expected.Length>0){
        using var s=Open("full");
        Seed(s,255);
        s.NoSpace(Op(),5668);
        var start=s.GetInventorySnapshot(Op());
        var failed=s.SingleSlotReport(pay,k,visit,pick,(_,_)=>p,true);
        No(failed);
        Check(failed.Reason=="reward-bag-full","capacity "+id+" "+failed.Reason);
        var end=s.GetInventorySnapshot(Op());
        Check(start.Gil==end.Gil && start.Slots.SequenceEqual(end.Slots) && s.GetQuestSnapshot(Op()).Active.Single().Seq==255,"partial");
        full++;
    }
    if(id==67170){
        using var s=Open("unique");
        Seed(s,255);
        s.NoSpace(Op(),12073);
        var start=s.GetInventorySnapshot(Op());
        var failed=s.SingleSlotReport(pay,k,visit,pick,(_,_)=>p,true);
        No(failed);
        Check(failed.Reason=="reward-unique-already-owned","unique");
        var end=s.GetInventorySnapshot(Op());
        Check(start.Gil==end.Gil && start.Slots.SequenceEqual(end.Slots) && s.GetQuestSnapshot(Op()).Active.Single().Seq==255,"unique partial");
    }
    InventorySnapshot before;
    using(var s=Open("ready")){
        Seed(s,255);
        before=s.GetInventorySnapshot(Op());
        No(s.SingleSlotReport(pay,k,visit,pick,(_,_)=>p));
        No(s.SingleSlotReport(pay,k,visit,pick,null,true));
        ledger=new(other,255,null,null,null);
        No(s.SingleSlotReport(pay,k,visit,pick,(_,_)=>p,true));
        ledger=new(k,255,null,null,null);
        foreach(var wrong in new[]{p with {Key=other},p with {Operation="wrong"},p with {DefaultHandled=null},
            p with {CalledAccept=true},p with {CalledAnnounce=true},p with {CalledAccept=null},p with {CalledAnnounce=null},
            p with {Aborted=true},p with {Active=false},p with {RewardAccepted=3},p with {Completed=4},p with {Finished=5},
            p with {Reached=2},p with {Dispatched=2},p with {Choice=pick+1},p with {High=p.High!=true},p with {Item=p.Item+1},
            p with {Scene=r.Scene+1},p with {Reply=false},p with {Target=actor with {Slot=1}}})
            No(s.SingleSlotReport(pay,k,visit,pick,(_,_)=>wrong,true));
        foreach(var bad in new[]{visit with {Cancelled=true},visit with {Arrived=false},visit with {Dispatched=null},
            visit with {Finished=false},visit with {Key=other},visit with {Target=actor with {Level=0}},
            visit with {Cast=visit.Cast with {Scene=r.Scene+1}}})
            No(s.SingleSlotReport(pay,k,bad,pick,(_,_)=>p,true));
        if(id==69985){
            No(s.SingleSlotReport(pay,k,visit,pick,(_,_)=>p with {Reply=null},true));
            foreach(var pair in new[]{(19,22),(24,28),(29,33),(12,16)}){
                var borrowed=actor with {Slot=pair.Item1};
                No(s.SingleSlotReport(pay,k,visit with {Target=borrowed,Cast=new(pair.Item2,[],[],[])},pick,
                    (_,_)=>p with {Target=borrowed,Scene=pair.Item2},true));
            }
        }
        if(id==68043){
            No(s.SingleSlotReport(pay,k,visit,pick,(_,_)=>p with {Positions=[6980404,6980376]},true));
            No(s.SingleSlotReport(pay,k,visit with {Cast=visit.Cast with {Created=[1019571,1019544,1019710]}},pick,(_,_)=>p,true));
        }
        Check(s.GetInventorySnapshot(Op()).Gil==before.Gil,"early credit");
        var ack=s.SingleSlotReport(pay,k,visit,pick,(_,_)=>p,true);
        Check(ack.Accepted && ack.Cleared && ack.Reward?.Gil==r.Gil,"pay "+id+" "+ack.Reason);
        paid++;
    }
    using(var s=Open("ready")){
        Check(s.SingleSlotReport(pay,k,visit,pick,(_,_)=>p,true).Accepted,"retry");
        var dup=Op();
        No(s.SingleSlotReport(dup,k,visit,pick,(_,_)=>p with {Operation=dup.Id},true));
        var after=s.GetInventorySnapshot(Op());
        Check(after.Gil-before.Gil==r.Gil && s.GetQuestSnapshot(Op()).Completed.Contains(id),"balance");
        foreach(var reward in r.Fixed.Concat(r.Picks)){
            int item=reward[0].GetInt32();
            bool high=reward[2].GetBoolean();
            bool selected=expected.Any(x=>x[0].GetInt32()==item);
            foreach(bool quality in new[]{true,false}){
                int Count(InventorySnapshot inv)=>inv.Slots.Where(x=>x.ItemId==item && x.Hq==quality).Sum(x=>x.Quantity);
                Check(Count(after)-Count(before)==(selected && high==quality?reward[1].GetInt32():0),"quality "+item);
            }
            if(selected && high)hq++;
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,full,hq}));
record Row(int Id,int[] Target,int Scene,int Gil,JsonElement[][] Fixed,JsonElement[][] Picks);
