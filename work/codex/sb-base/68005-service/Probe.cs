#nullable enable
using System.Text.Json;
using Reimagined.Runs;
using R=Reimagined.Runs.RunService;
using P=Reimagined.Runs.PhysicalDuty;
using S=Reimagined.Runs.StoryDuty;
using T=Reimagined.Runs.DutyTurnIn;

var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int n=0,denied=0,checks=0,following=0,paid=0;
Operation Op()=>new($"voyage68005-{++n}","offline","10");
void Check(bool ok,string message){if(!ok)throw new InvalidDataException(message);checks++;}
void No(QuestOutcome ack){Check(!ack.Accepted && ack.Reward==null,"unearned");denied++;}
void Hold(S.Ack ack){Check(!ack.Accepted && ack.Entry==null,"changed");denied++;}
int boarded=0,wins=0,hq=0;
var k=new R.RouteKey("offline","10",68005,11);
var next=k with {Quest=68006,Attempt=12};
R.SceneVisit Visit(R.SceneActor actor,int scene,int[]? made=null,int[]? movies=null)=>
    new(k,actor,new(scene,[],made??[],movies??[]),null,true,true,true,false);
var take=new R.OpeningVisit(Visit(new(1020436,6847898,156,null),1),null,null,0,true,true,null);
var hint=new P.Open(13,"LogMessageContentOpen",52,491);
var talk=new R.WalkVisit(Visit(new(1020439,6844570,129,0),2),[],[],0,false,null,null,null,null);
var film=Visit(talk.Visit.Target,7,null,[1398,1399]);
var deck=Visit(new(1020442,6844573,129,6),8);
var board=new R.VoyageBoard(deck,2,100,true,true);
var land=new R.VoyageLand(k,2,101,100,5,1,5020000,680,1,false,true,true);
var ship=talk with {Visit=Visit(new(1020447,6848073,680,11),13,[1011887,1019541,1018509,1019542]),Prompt=hint};
var report=Visit(new(1020454,6848152,628,28),29);
var post=new R.OpeningVisit(new(next,new(1020450,6848147,628,null),new(2,[],[],[1402]),0,true,true,true,false),
    0,false,0,true,true,null);
var cast=post.Visit with {Cast=new(1,[new(1020453,6848151,628,2),new(1020451,6848150,628,0),
    new(1020452,6880137,628,1),new(1020454,6848152,628,3),new(1021740,6880112,628,4)],[],[])};
int[] ids=[18070,18082,18088,5668];
for(int option=0;option<ids.Length;option++)
{
    R.RouteLedger? gate=new(k,0,null,null,null);
    R Open()
    {
        var svc=new R(jobs,Path.GetFullPath($"voyage68005-case-{option}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,a,q)=>o==k.Owner && a==k.Actor && gate?.Key.Quest==q?gate:null);
        return svc;
    }
    long start;
    using(var svc=Open())
    {
        svc.CreateCharacter(Op(),"GLA");
        No(svc.TakeVoyage(Op(),k,take,true,true));
        svc.BeforeContactChain(Op(),68004,61);
        var before=svc.GetInventorySnapshot(Op());
        start=before.Gil;
        Check(!before.Slots.Any(s=>ids.Contains(s.ItemId)),"fixture");
        No(svc.TakeVoyage(Op(),k,take,true));
        No(svc.TakeVoyage(Op(),k,take,null,true));
        No(svc.TakeVoyage(Op(),k,take with {Accepted=null},true,true));
        No(svc.TakeVoyage(Op(),k,take with {Visit=take.Visit with {SeqZero=0}},true,true));
        No(svc.TakeVoyage(Op(),k,take with {Visit=talk.Visit},true,true));
        Check(svc.TakeVoyage(Op(),k,take,true,true).Entry?.Seq==1,"take");
    }
    foreach(int stage in new[]{1,3})
    {
        gate=new(k,stage,null,null,null);
        using(var svc=Open())
        {
            var e=stage==1?talk:ship;
            var movie=stage==1?film:null;
            No(svc.VoyageContact(Op(),k,stage,e,movie,true));
            No(svc.VoyageContact(Op(),k,stage,e,movie,null,true));
            No(svc.VoyageContact(Op(),k,stage,e,stage==1?null:film,true,true));
            No(svc.VoyageContact(Op(),k,stage,e with {Flag=true},movie,true,true));
            No(svc.VoyageContact(Op(),k,stage,e with {AL=1},movie,true,true));
            No(svc.VoyageContact(Op(),k,stage,e with {Prompt=stage==1?hint:null},movie,true,true));
            var v=e.Visit;
            foreach(var bad in new[]{v with {Key=k with {Attempt=9}},v with {Cancelled=true},v with {Dispatched=null},
                v with {Target=v.Target with {Slot=10}},v with {Target=v.Target with {Area=399}},v with {Arrived=false},
                v with {Cast=v.Cast with {Created=[1011887]}},v with {Cast=v.Cast with {Bound=[take.Visit.Target]}}})
                No(svc.VoyageContact(Op(),k,stage,e with {Visit=bad},movie,true,true));
            if(stage==1)No(svc.VoyageContact(Op(),k,stage,e,film with {Cast=film.Cast with {Movies=[1399]}},true,true));
            var change=Op();
            var ack=svc.VoyageContact(change,k,stage,e,movie,true,true);
            Check(ack.Entry?.Seq==stage+1,"talk "+ack.Reason);
            Check(svc.VoyageContact(change,k,stage,e,movie,true,true).Accepted,"talk retry");
            No(svc.VoyageContact(Op(),k,stage,e,movie,true,true));
        }
        if(stage==1)
        {
            using var svc=Open();
            No(svc.VoyageArrival(Op(),k,board,land,true));
            gate=new(k,2,null,null,null);
            No(svc.VoyageArrival(Op(),k,board,land));
            No(svc.VoyageArrival(Op(),k,board,null,true));
            No(svc.VoyageArrival(Op(),k,null,land,true));
            foreach(var bad in new[]{board with {Yes=false},board with {Yes=null},board with {DefaultNo=null},
                board with {Stage=3},board with {Visit=deck with {Key=k with {Attempt=12}}},
                board with {Visit=deck with {Cancelled=true}},board with {Visit=deck with {Finished=null}},
                board with {Visit=deck with {Target=deck.Target with {Slot=12}}},
                board with {Visit=deck with {Target=deck.Target with {Area=680,Level=6848180}}}})
                No(svc.VoyageArrival(Op(),k,bad,land,true));
            foreach(int scene in new[]{14,18,27,35})
                No(svc.VoyageArrival(Op(),k,board with {Visit=deck with {Cast=deck.Cast with {Scene=scene}}},land,true));
            foreach(var bad in new[]{land with {Stage=5},land with {Key=k with {Actor="11"}},land with {Serial=99},
                land with {Serial=100},land with {BoardSerial=99},land with {Source=1020442},land with {Slot=6},
                land with {Territory=129},land with {Territory=628},land with {PriorFlag=true},land with {Bit=0},
                land with {Arrived=null},land with {Dispatched=false}})
                No(svc.VoyageArrival(Op(),k,board,bad,true));
            var arrive=Op();
            Check(svc.VoyageArrival(arrive,k,board,land,true).Entry?.Seq==3,"land");boarded++;
            Check(svc.VoyageArrival(arrive,k,board,land,true).Accepted,"arrival retry");
            No(svc.VoyageArrival(Op(),k,board,land,true));
        }
    }
    var a=new S.Active(k.Owner,k.Actor,k.Quest,k.Attempt,888);
    var t=new S.Ticket(a,4,238,52,1142);
    var display=new P.Display(k.Owner,k.Actor,k.Attempt,k.Quest,4,hint,true);
    var entry=new P.Entry(t,t,new(680,6957931,2008161,853506,0,1900688),true,true,true,true,1142);
    var result=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",16,true,true,false);
    S.Win victory;
    using(var svc=Open())
    {
        gate=new(k,4,t,null,null);
        Hold(svc.VoyageWon(Op(),k,entry,display,result));
        Hold(svc.VoyageWon(Op(),k,entry with {Object=entry.Object with {Level=6848341}},display,result,true));
        Hold(svc.VoyageWon(Op(),k,entry,display with {Seen=null},result,true));
        Hold(svc.VoyageWon(Op(),k,entry,display,result with {Won=false},true));
        Hold(svc.VoyageWon(Op(),k,entry,display,result with {Reported=t with {Session=a with {Instance=889}}},true));
        var ack=svc.VoyageWon(Op(),k,entry,display,result,true);
        Check(ack.Entry?.Seq==5 && ack.Checkpoint!=null,"battle "+ack.Reason);victory=ack.Checkpoint!;wins++;
    }
    var arrival=new S.Arrival(a,5,25,1,5020000,628,1,false,true,null);
    var back=new R.DirectBack(victory,arrival,26,[1400,1401],true);
    var returned=Op();
    using(var svc=Open())
    {
        gate=new(k,5,t,victory,null);
        Hold(svc.VoyageBack(Op(),k,back));
        Hold(svc.VoyageBack(Op(),k,back with {Arrival=arrival with {Territory=680,Slot=5}},true));
        Hold(svc.VoyageBack(Op(),k,back with {Arrival=arrival with {PriorFlag=true}},true));
        Hold(svc.VoyageBack(Op(),k,back with {Movies=[1401]},true));
        Hold(svc.VoyageBack(Op(),k,back with {MovieEnded=null},true));
        Check(svc.VoyageBack(returned,k,back,true).Entry?.Seq==255,"return");
    }
    var proof=new T.Proof(t,255,28,1020454,628,6848152,29,null,true,true,true,true,option);
    var pay=Op();
    using(var svc=Open())
    {
        gate=new(k,255,t,victory,"missing");
        No(svc.GiveVoyage(Op(),k,back,"missing",report,proof,true));
        gate=new(k,255,t,victory,returned.Id);
        No(svc.GiveVoyage(Op(),k,back,returned.Id,report,proof));
        No(svc.GiveVoyage(Op(),k,back,returned.Id,ship.Visit,proof,true));
        No(svc.GiveVoyage(Op(),k,back,returned.Id,report with {Cancelled=true},proof,true));
        foreach(var bad in new[]{proof with {Choice=-1},proof with {Choice=4},proof with {Completed=false},
            proof with {RewardAccepted=null},proof with {Dispatched=false},proof with {Npc=1020447},proof with {Scene=26}})
            No(svc.GiveVoyage(Op(),k,back,returned.Id,report,bad,true));
        var held=svc.GetInventorySnapshot(Op());
        Check(held.Gil==start && !held.Slots.Any(s=>ids.Contains(s.ItemId)),"premature");
        var ack=svc.GiveVoyage(pay,k,back,returned.Id,report,proof,true);
        Check(ack.Cleared && ack.Reward?.Gil==4358,"payment "+ack.Reason);paid++;
    }
    using(var svc=Open())
    {
        Check(svc.GiveVoyage(pay,k,back,returned.Id,report,proof,true).Accepted,"payment retry");
        No(svc.GiveVoyage(Op(),k,back,returned.Id,report,proof with {Choice=(option+1)%4},true));
        var inv=svc.GetInventorySnapshot(Op());
        var earned=inv.Slots.Where(s=>ids.Contains(s.ItemId)).ToArray();
        Check(inv.Gil-start==4358 && earned.Sum(s=>s.Quantity)==(option==3?3:1) &&
              earned.All(s=>s.ItemId==ids[option] && s.Hq==(option<3)),"reward");
        if(earned.Any(s=>s.Hq))hq++;
        gate=new(next,0,null,null,null);
        No(svc.TakeAfterVoyage(Op(),next,post,cast,true));
        No(svc.TakeAfterVoyage(Op(),next,post,cast,null,true));
        No(svc.TakeAfterVoyage(Op(),next,post,null,true,true));
        No(svc.TakeAfterVoyage(Op(),next,post,cast with {Cast=cast.Cast with {Bound=cast.Cast.Bound[..4]}},true,true));
        No(svc.TakeAfterVoyage(Op(),next,post with {Flag=true},cast,true,true));
        No(svc.TakeAfterVoyage(Op(),next,post with {Accepted=false},cast,true,true));
        No(svc.TakeAfterVoyage(Op(),next,post with {Visit=post.Visit with {SeqZero=null}},cast,true,true));
        No(svc.TakeAfterVoyage(Op(),next,post with {Visit=report},cast,true,true));
        Check(svc.TakeAfterVoyage(Op(),next,post,cast,true,true).Entry?.Seq==1,"next");following++;
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,following,boarded,wins,hq}));
