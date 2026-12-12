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
Operation Op()=>new($"star-{++n}","offline","10");
void Check(bool ok,string message){if(!ok)throw new InvalidDataException(message);checks++;}
void No(QuestOutcome ack){Check(!ack.Accepted && ack.Reward==null,"unearned");denied++;}
void Hold(S.Ack ack){Check(!ack.Accepted && ack.Entry==null,"changed");denied++;}
var k=new R.RouteKey("offline","10",67768,11);
var next=k with {Quest=67769,Attempt=12};
R.WalkVisit Visit(R.SceneActor a,int scene,R.SceneActor[] cast,int[] created,bool gate,P.Open? prompt=null)=>
    new(new(k,a,new(scene,cast,created,[]),0,true,true,true,false),[],[],gate?0:null,gate?false:null,null,null,null,prompt);
var take=new R.WalkOffer(Visit(new(1016534,6184283,351,null),1,[new(1016535,6184223,351,0)],[],true),0,true,true,true);
var hint=new P.Open(7,"LogMessageContentOpen",43,371);
var talk=Visit(new(1016558,6184368,478,1),3,[new(1015987,6080649,478,2),new(1016559,6184373,478,3)],[1011887,1015833],true);
var cave=Visit(new(1012138,5851082,463,5),7,[],[1011887,1011889,1015842,1015833,1011887,1011887],false,hint);
var report=Visit(new(1016560,6184557,463,13),14,[],[],false);
var post=new R.OpeningVisit(new(next,new(1016560,6184557,463,null),new(1,[],[],[]),null,true,true,true,false),
    null,null,0,true,true,null);
for(int option=0;option<3;option++)
{
    R.RouteLedger? gate=new(k,0,null,null,null);
    R Open()
    {
        var svc=new R(jobs,Path.GetFullPath($"star-case-{option}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,a,q)=>o==k.Owner && a==k.Actor && gate?.Key.Quest==q?gate:null);
        return svc;
    }
    long start;
    using(var svc=Open())
    {
        svc.CreateCharacter(Op(),"GLA");
        No(svc.TakeStar(Op(),k,take,true));
        svc.BeforeContactChain(Op(),67767,60);
        start=svc.GetInventorySnapshot(Op()).Gil;
        No(svc.TakeStar(Op(),k,take));
        No(svc.TakeStar(Op(),k,take with {Eligible=null},true));
        No(svc.TakeStar(Op(),k,take with {Event=take.Event with {Flag=true}},true));
        No(svc.TakeStar(Op(),k,take with {Event=talk},true));
        Check(svc.TakeStar(Op(),k,take,true).Entry?.Seq==1,"take");
    }
    for(int stage=1;stage<=2;stage++)
    {
        using var svc=Open();
        var e=stage==1?talk:cave;
        var v=e.Visit;
        var c=v.Cast;
        gate=new(k,stage,null,null,null);
        No(svc.StarContact(Op(),k,stage,e,true));
        No(svc.StarContact(Op(),k,stage,e,false,true));
        No(svc.StarContact(Op(),k,stage,e,null,true));
        No(svc.StarContact(Op(),k,stage,e with {AL=stage==1?1:0},true,true));
        foreach(var bad in new[]{v with {Key=k with {Attempt=9}},v with {Cancelled=true},v with {Dispatched=null},
            v with {Target=v.Target with {Slot=11}},v with {Target=v.Target with {Area=399}},v with {Arrived=false},
            v with {Cast=c with {Created=c.Created.Reverse().ToArray()}},v with {Cast=c with {Created=c.Created[1..]}},
            v with {Cast=c with {Bound=[take.Event.Visit.Target]}}})
            No(svc.StarContact(Op(),k,stage,e with {Visit=bad},true,true));
        var advance=Op();
        var ack=svc.StarContact(advance,k,stage,e,true,true);
        Check(ack.Entry?.Seq==stage+1,"step "+ack.Reason);
        Check(svc.StarContact(advance,k,stage,e,true,true).Accepted,"retry");
        No(svc.StarContact(Op(),k,stage,e,true,true));
    }
    var a=new S.Active(k.Owner,k.Actor,k.Quest,k.Attempt,888);
    var t=new S.Ticket(a,3,141,43,1111);
    var d=new P.Display(k.Owner,k.Actor,k.Attempt,k.Quest,3,hint,true);
    var entry=new P.Entry(t,t,new(463,6184381,2006859,853239,0,1900644),true,true,true,true,1111);
    var result=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",6,true,true,false);
    S.Win victory;
    using(var svc=Open())
    {
        gate=new(k,3,t,null,null);
        Hold(svc.StarWon(Op(),k,entry,d,result));
        Hold(svc.StarWon(Op(),k,entry with {Object=new(399,5822037,2005336,852842,1,131201)},d,result,true));
        Hold(svc.StarWon(Op(),k,entry,d with {Seen=null},result,true));
        Hold(svc.StarWon(Op(),k,entry,d,result with {Won=false},true));
        var ack=svc.StarWon(Op(),k,entry,d,result,true);
        Check(ack.Entry?.Seq==4 && ack.Checkpoint!=null,"battle");victory=ack.Checkpoint!;
    }
    var arrival=new S.Arrival(a,4,12,1,5020000,463,1,false,true,0);
    var back=new R.DirectBack(victory,arrival,13,[1141,1142,3003,1143],true);
    var returned=Op();
    using(var svc=Open())
    {
        gate=new(k,4,t,victory,null);
        Hold(svc.StarBack(Op(),k,back));
        Hold(svc.StarBack(Op(),k,back with {Arrival=arrival with {Territory=399}},true));
        Hold(svc.StarBack(Op(),k,back with {Movies=[1141,1142,1143]},true));
        Check(svc.StarBack(returned,k,back,true).Entry?.Seq==255,"return");
    }
    var answer=new R.StarAnswer(t,14,option,true,false);
    var proof=new T.Proof(t,255,13,1016560,463,6184557,14,0,true,true,true,true,-1);
    var pay=Op();
    using(var svc=Open())
    {
        gate=new(k,255,t,victory,returned.Id);
        No(svc.GiveStar(Op(),k,back,returned.Id,report,answer,proof));
        foreach(var bad in new R.StarAnswer?[]{null,answer with {Option=null},answer with {Option=-1},answer with {Option=3},
            answer with {Cancelled=true},answer with {Selected=false},answer with {Scene=13},
            answer with {Ticket=t with {Session=a with {Instance=89}}}})
            No(svc.GiveStar(Op(),k,back,returned.Id,report,bad,proof,true));
        No(svc.GiveStar(Op(),k,back,returned.Id,report,answer,proof with {Choice=option},true));
        No(svc.GiveStar(Op(),k,back,returned.Id,report,answer,proof with {Completed=false},true));
        No(svc.GiveStar(Op(),k,back,returned.Id,report,answer,proof with {RewardAccepted=false},true));
        Check(svc.GetInventorySnapshot(Op()).Gil==start,"premature");
        var ack=svc.GiveStar(pay,k,back,returned.Id,report,answer,proof,true);
        Check(ack.Cleared && ack.Reward?.Gil==4500,"payment "+ack.Reason);paid++;
    }
    using(var svc=Open())
    {
        Check(svc.GiveStar(pay,k,back,returned.Id,report,answer,proof,true).Accepted,"pay retry");
        No(svc.GiveStar(Op(),k,back,returned.Id,report,answer,proof,true));
        var inv=svc.GetInventorySnapshot(Op());
        var earned=inv.Slots.Where(s=>s.ItemId==14101);
        Check(inv.Gil-start==4500 && earned.Sum(s=>s.Quantity)==1 && earned.All(s=>!s.Hq),"reward");
        gate=new(next,0,null,null,null);
        No(svc.TakeAfterStar(Op(),next,post,true));
        No(svc.TakeAfterStar(Op(),next,post,null,true));
        No(svc.TakeAfterStar(Op(),next,post with {Visit=report.Visit},true,true));
        No(svc.TakeAfterStar(Op(),next,post with {Visit=post.Visit with {Target=post.Visit.Target with {Slot=2}}},true,true));
        Check(svc.TakeAfterStar(Op(),next,post,true,true).Entry?.Seq==1,"next");
        following++;
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,following}));
