#nullable enable
using System.Text.Json;
using Reimagined.Runs;
using R=Reimagined.Runs.RunService;
using S=Reimagined.Runs.StoryDuty;
using P=Reimagined.Runs.PhysicalDuty;
using T=Reimagined.Runs.DutyTurnIn;
var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int n=0,checks=0,denied=0,paid=0,following=0,wins=0;
Operation Op()=>new($"gabu67881-{++n}","offline","10");
void Check(bool ok,string what){if(!ok)throw new InvalidDataException(what);checks++;}
void No(QuestOutcome ack){Check(!ack.Accepted && ack.Reward==null,"credited");denied++;}
void Hold(S.Ack ack){Check(!ack.Accepted && ack.Checkpoint==null && ack.Entry==null,"battle");denied++;}
var k=new R.RouteKey("offline","10",67881,81);
var next=k with {Quest=67882,Attempt=82};
var other=k with {Attempt=83};
R.RouteLedger? host=new(k,0,null,null,null);
R Open()
{
    var svc=new R(jobs,Path.GetFullPath("gabu67881-session.json"));
    svc.AttachItems(items,starter);
    svc.AttachQuests(book);
    svc.AttachRouteLedger((o,u,q)=>o==k.Owner && u==k.Actor && host?.Key.Quest==q?host:null);
    return svc;
}
R.WalkVisit Visit(R.SceneActor at,int scene,R.SceneActor[] bound,int[] created,int[]? marker=null,int[]? hidden=null)=>
    new(new(k,at,new(scene,bound,created,[]),0,true,true,true,false),marker??[],hidden??[],0,false,null,null,null,null);
R.SceneVisit Extra(R.WalkVisit v,int scene,R.SceneActor[] bound,int[] movies)=>
    v.Visit with {Cast=new(scene,bound,[],movies)};
var offer=new R.WalkOffer(Visit(new(1016815,6433079,180,null),1,[new(1017736,6433069,180,0),
    new(1017737,6433070,180,1)],[]),0,true,true,true);
var end=new R.SceneActor(1017744,6433133,180,40);
var take=Visit(end with {Slot=null},1,[],[]);
var after=new R.WalkOffer(take with {Visit=take.Visit with {Key=next}},0,true,true,true);
var search=Visit(new(2007459,6481000,180,22),29,[],[1017689,1017687,1011887,1011887]);
var hand=Visit(new(1018112,6481756,180,28),36,[],[]);
var talk=Visit(new(1017739,6433088,180,31),40,[],[]);
R.CrystalVisit[] events=[
    new(1,Visit(new(1017865,6433683,180,2),4,[],[]),null,null,null,null,null,null),
    new(2,Visit(new(2007415,6433678,180,8),11,[new(1017865,6433683,180,11),new(1017866,6433684,180,9),
        new(1017867,6433685,180,10)],[]),null,true,null,null,new(2002012,0,1,true),null),
    new(3,Visit(new(2007416,6433679,180,14),18,[],[1011887,1017687,1017689,1011887],[2007461],[2007416]),
        null,true,2007415,false,new(2002012,1,2,true),null),
    new(4,search,Extra(search,28,[],[]),true,2007416,false,new(2002012,2,2,true),null),
    new(5,hand,Extra(hand,37,[new(1018111,6481755,180,29),new(1018113,6481757,180,30)],[]),
        null,null,null,new(2002012,2,0,true),new(1018112,2002012,2,true,1,true)),
    new(6,talk,Extra(talk,41,[],[1258]),null,null,null,null,null),
    new(7,Visit(new(1017741,6433126,180,33),43,[],[]),null,null,null,null,null,null)
];
long balance;
using(var svc=Open())
{
    svc.CreateCharacter(Op(),"GLA");
    No(svc.TakeCrystalChapter(Op(),k,offer,true));
    svc.BeforeContactChain(Op(),67880,60);
    balance=svc.GetInventorySnapshot(Op()).Gil;
    No(svc.TakeCrystalChapter(Op(),k,offer));
    No(svc.TakeCrystalChapter(Op(),k,offer with {Offered=null},true));
    No(svc.TakeCrystalChapter(Op(),k,offer with {Eligible=false},true));
    No(svc.TakeCrystalChapter(Op(),k,offer with {Accepted=false},true));
    No(svc.TakeCrystalChapter(Op(),k,offer with {Event=offer.Event with {Visit=offer.Event.Visit with {
        Cast=new(1,[],[],[])}}},true));
    Check(svc.TakeCrystalChapter(Op(),k,offer,true).Entry?.Seq==1,"start");
}
R.CrystalReceipt? previous=null;
foreach(var e in events)
{
    using var svc=Open();
    int s=e.Stage;
    host=new(k,s,null,null,null);
    var v=e.Main;
    var z=v.Visit;
    void Reject(R.CrystalVisit bad)=>No(svc.CrystalEvent(Op(),k,bad,previous,true));
    void Wrong(R.SceneVisit bad)=>Reject(e with {Main=v with {Visit=bad}});
    No(svc.CrystalEvent(Op(),k,e,previous));
    No(svc.CrystalEvent(Op(),other,e,previous,true));
    Reject(e with {Main=v with {AL=1}});
    Reject(e with {Main=v with {Flag=true}});
    Wrong(z with {Target=z.Target with {Level=1}});
    Wrong(z with {Target=z.Target with {Area=293}});
    Wrong(z with {Target=z.Target with {Slot=null}});
    Wrong(z with {Cast=z.Cast with {Scene=0}});
    Wrong(z with {Key=other});
    Wrong(z with {Dispatched=null});
    Wrong(z with {Finished=false});
    Wrong(z with {Cancelled=true});
    Wrong(z with {SeqZero=null});
    if(previous!=null)
    {
        No(svc.CrystalEvent(Op(),k,e,null,true));
        No(svc.CrystalEvent(Op(),k,e,previous with {Id="missing"},true));
        No(svc.CrystalEvent(Op(),k,e,previous with {PriorId="replaced"},true));
    }
    if(e.Balance is {} bh)
    {
        foreach(var bad in new R.CrystalBalance?[]{null,bh with {Item=2007415},bh with {BeforeBH=null},
            bh with {AfterBH=3},bh with {Confirmed=null}})
            Reject(e with {Balance=bad});
    }
    if(e.Extra is {} x)
    {
        Reject(e with {Extra=null});
        Reject(e with {Extra=x with {Key=other}});
        Reject(e with {Extra=x with {Finished=null}});
        Reject(e with {Extra=x with {Cast=new(x.Cast.Scene+1,[],[],[])}});
    }
    if(s is >=2 and <=4)
    {
        Reject(e with {InteractionSucceeded=null});
        foreach(int wrong in new[]{2007415,2007416,2007458,2007460,2007461,2007462}.Except([z.Target.Npc]))
            Wrong(z with {Target=z.Target with {Npc=wrong}});
    }
    if(s is 3 or 4)
    {
        Reject(e with {PriorSelectable=true});
        Reject(e with {PriorObject=null});
    }
    if(s==3)
    {
        Reject(e with {Main=v with {Markers=[]}});
        Reject(e with {Main=v with {Hidden=[2007415]}});
    }
    if(e.Trade is {} t0)
    {
        foreach(var bad in new R.CrystalExchange?[]{null,t0 with {Item=2007416},t0 with {Quantity=1},t0 with {Npc=1017741},
             t0 with {EventMode=false},t0 with {Result=0},t0 with {Result=null},t0 with {Debited=null}})
            Reject(e with {Trade=bad});
    }
    var action=Op();
    var ack=svc.CrystalEvent(action,k,e,previous,true);
    Check(ack.Entry?.Seq==s+1,"event "+s+" "+ack.Reason);
    Check(svc.CrystalEvent(action,k,e,previous,true).Accepted,"retry event");
    No(svc.CrystalEvent(Op(),k,e,previous,true));
    previous=new(action.Id,e,previous?.Id);
}
var last=previous??throw new InvalidDataException("missing speech");
var t=new S.Ticket(new(k.Owner,k.Actor,k.Quest,k.Attempt,881),8,60,20005,293);
var entry=new P.Entry(t,t,new(180,4374449,2002693,852444,0,1900565),true,true,true,true,293);
var result=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",36,true,true,false);
var battle=new R.CrystalBattle(entry,result,last.Id);
var wrongTicket=t with {Session=t.Session with {Instance=882}};
var victory=Op();
using(var svc=Open())
{
    host=new(k,8,t,null,null);
    Hold(svc.CrystalWon(Op(),k,battle,previous));
    Hold(svc.CrystalWon(Op(),k,battle,null,true));
    Hold(svc.CrystalWon(Op(),k,battle with {ConversationId="missing"},last with {Id="missing"},true));
    foreach(var bad in new[]{entry with {Object=entry.Object with {Guide=1900571,ArraySlot=1}},
         entry with {Entered=wrongTicket},entry with {Accepted=false},entry with {ActualZone=180},entry with {Selected=null}})
        Hold(svc.CrystalWon(Op(),k,battle with {Admission=bad},previous,true));
    foreach(var bad in new[]{result with {Won=false},result with {Dispatched=null},result with {Reported=wrongTicket},
        result with {PriorFlag=true},result with {Listener=40}})
        Hold(svc.CrystalWon(Op(),k,battle with {Result=bad},previous,true));
    var ack=svc.CrystalWon(victory,k,battle,previous,true);
    Check(ack.Accepted && ack.Entry?.Seq==255 && ack.Checkpoint==null,"direct report "+ack.Reason);
    Check(svc.CrystalWon(victory,k,battle,previous,true).Accepted,"retry win");
    Hold(svc.CrystalWon(Op(),k,battle,previous,true));
    wins++;
    Check(svc.GetInventorySnapshot(Op()).Gil==balance,"premature payment");
    host=new(next,0,null,null,null);
    No(svc.TakeCrystalChapter(Op(),next,after,true));
}
var report=Visit(end,49,[],[1017687,1017689,1011887]) with {Flag=null,AL=null};
var proof=new T.Proof(t,255,40,1017744,180,6433133,49,0,true,true,true,true,-1);
var pay=Op();
host=new(k,255,t,null,null);
using(var svc=Open())
{
    No(svc.CrystalPay(Op(),k,battle,victory.Id,report,proof));
    No(svc.CrystalPay(Op(),k,battle,last.Id,report,proof,true));
    No(svc.CrystalPay(Op(),k,battle with {ConversationId="other"},victory.Id,report,proof,true));
    No(svc.CrystalPay(Op(),k,battle,victory.Id,report with {Visit=report.Visit with {Cast=new(49,[],[],[])}},proof,true));
    foreach(var bad in new[]{proof with {ReachedReport=false},proof with {RewardAccepted=null},proof with {Completed=false},
        proof with {Choice=0},proof with {Last=wrongTicket},proof with {Area=293},proof with {Slot=33}})
        No(svc.CrystalPay(Op(),k,battle,victory.Id,report,bad,true));
    Check(svc.GetInventorySnapshot(Op()).Gil==balance,"unconfirmed");
    var ack=svc.CrystalPay(pay,k,battle,victory.Id,report,proof,true);
    Check(ack.Cleared && ack.Reward?.Gil==1500,"report "+ack.Reason);
    paid++;
}
using(var svc=Open())
{
    Check(svc.CrystalPay(pay,k,battle,victory.Id,report,proof,true).Accepted,"retry report");
    No(svc.CrystalPay(Op(),k,battle,victory.Id,report,proof,true));
    Check(svc.GetInventorySnapshot(Op()).Gil-balance==1500,"once");
    host=new(next,0,null,null,null);
    No(svc.TakeCrystalChapter(Op(),next,after));
    No(svc.TakeCrystalChapter(Op(),next,after with {Accepted=false},true));
    No(svc.TakeCrystalChapter(Op(),next,after with {Event=after.Event with {Visit=after.Event.Visit with {Target=end}}},true));
    Check(svc.TakeCrystalChapter(Op(),next,after,true).Entry?.Seq==1,"separate next offer");
    following++;
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,wins,paid,following,next=67882,returns=0,trade=2,gil=1500}));
