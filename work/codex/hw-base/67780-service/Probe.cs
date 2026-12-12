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
Operation Op()=>new($"dragon-{++n}","offline","10");
void Check(bool ok,string what){if(!ok)throw new InvalidDataException(what);checks++;}
void No(QuestOutcome ack){Check(!ack.Accepted && ack.Reward==null,"credited");denied++;}
void Hold(S.Ack ack){Check(!ack.Accepted && ack.Checkpoint==null && ack.Entry==null,"battle");denied++;}
var left=new R.RouteKey("offline","10",67780,71);
var right=left with {Quest=67781,Attempt=72};
var third=right with {Quest=67782,Attempt=73};
var traveler=new R.SceneActor(1016813,6211082,400,null);
var speaker=new R.SceneActor(1017011,6276424,400,18);
var receiver=new R.SceneActor(1016589,6197371,418,48);
var aPrompt=new P.Open(11,"LogMessageContentOpen",44,402);
var bPrompt=new P.Open(4,"LogMessageContentOpen",20039,404);
R.WalkVisit Visit(R.RouteKey key,R.SceneActor at,int scene,R.SceneActor[] cast,int[] created,
                  int[] movies,P.Open? open=null,bool flags=true)=>
    new(new(key,at,new(scene,cast,created,movies),0,true,true,true,false),[],[],flags?0:null,flags?false:null,null,null,null,open);
var take=new R.WalkOffer(Visit(left,new(1016819,6273681,398,null),1,[new(1016810,6211059,398,0)],[],[]),0,true,true,true);
var again=new R.WalkOffer(Visit(right,traveler,1,[],[],[]),0,true,true,true);
var next=new R.OpeningVisit(new(third,receiver with {Slot=null},new(1,[],[],[]),null,true,true,true,false),
    null,null,0,true,true,null);
R.WalkVisit[] events=[
    Visit(left,new(1016811,6211065,400,1),3,[new(1016822,6275933,400,2)],Enumerable.Repeat(1013802,5).ToArray(),[]),
    Visit(left,new(2006956,6211393,400,3),5,[],[],[1174]),
    Visit(left,traveler with {Slot=7},9,[speaker with {Slot=8}],[],[]),
    Visit(left,new(1016812,6211069,400,9),11,[],[],[],aPrompt)
];
var arrivalVisit=Visit(right,traveler with {Slot=2},3,[],[],[1199,1177,1178,1200,1201],bPrompt);
var arrived=new R.SongArrival(right,1,1,1,5020000,569,1,false,true,0);
var choices=new List<object>();
for(int i=0;i<3;i++)
for(int j=0;j<3;j++)
for(int pick=0;pick<2;pick++)
{
    bool job=(i+j+pick)%2==0;
    R.RouteLedger? host=new(left,0,null,null,null);
    R Open()
    {
        var svc=new R(jobs,Path.GetFullPath($"dragon-{i}-{j}-{pick}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,u,q)=>o==left.Owner && u==left.Actor && host?.Key.Quest==q?host:null);
        return svc;
    }
    long balance;
    using(var svc=Open())
    {
        svc.CreateCharacter(Op(),"GLA");
        No(svc.TakeDragonChapter(Op(),left,take,true));
        svc.BeforeContactChain(Op(),67779,60);
        balance=svc.GetInventorySnapshot(Op()).Gil;
        No(svc.TakeDragonChapter(Op(),left,take));
        No(svc.TakeDragonChapter(Op(),left,take with {Accepted=false},true));
        Check(svc.TakeDragonChapter(Op(),left,take,true).Entry?.Seq==1,"first");
    }
    for(int stage=1;stage<=4;stage++)
    {
        using var svc=Open();
        var e=events[stage-1];
        R.TrialChoice? menu=stage==1?new(left,1,3,null,i,true):stage==2?new(left,2,5,1174,j,true):null;
        bool? touch=stage==2?true:null;
        host=new(left,stage,null,null,null);
        No(svc.TrialEvent(Op(),left,stage,e,menu,touch));
        No(svc.TrialEvent(Op(),left,stage,e with {Flag=true},menu,touch,true));
        No(svc.TrialEvent(Op(),left,stage,e with {AL=1},menu,touch,true));
        No(svc.TrialEvent(Op(),left,stage,e with {Visit=e.Visit with {Dispatched=null}},menu,touch,true));
        No(svc.TrialEvent(Op(),left,stage,e with {Visit=e.Visit with {Target=traveler}},menu,touch,true));
        if(menu!=null)
        {
            foreach(var bad in new R.TrialChoice?[]{null,menu with {Stage=3-stage},menu with {Key=right},
                menu with {Confirmed=null},menu with {Movie=stage==1?1174:null},menu with {Answer=3},menu with {Answer=null}})
                No(svc.TrialEvent(Op(),left,stage,e,bad,touch,true));
        }
        if(stage==2)No(svc.TrialEvent(Op(),left,stage,e,menu,false,true));
        var request=Op();
        var ack=svc.TrialEvent(request,left,stage,e,menu,touch,true);
        Check(ack.Entry?.Seq==stage+1,"stage "+stage+" "+ack.Reason);
        Check(svc.TrialEvent(request,left,stage,e,menu,touch,true).Accepted,"retry");
        No(svc.TrialEvent(Op(),left,stage,e,menu,touch,true));
    }
    foreach(bool first in new[]{true,false})
    {
        var k=first?left:right;
        if(!first)
        {
            using var svc=Open();
            host=new(right,0,null,null,null);
            No(svc.TakeDragonChapter(Op(),right,again with {Offered=false},true));
            Check(svc.TakeDragonChapter(Op(),right,again,true).Entry?.Seq==1,"song");
            host=new(right,1,null,null,null);
            No(svc.ArriveForSong(Op(),right,arrivalVisit,arrived));
            foreach(var bad in new R.SongArrival?[]{null,arrived with {Slot=2},arrived with {Source=1016813},
                arrived with {Kind=2},arrived with {Dispatched=false},arrived with {Territory=400},arrived with {PriorFlag=true},
                arrived with {Key=left},arrived with {SeqZero=null}})
                No(svc.ArriveForSong(Op(),right,arrivalVisit,bad,true));
            No(svc.ArriveForSong(Op(),right,arrivalVisit with {Visit=arrivalVisit.Visit with {Finished=false}},arrived,true));
            Check(svc.ArriveForSong(Op(),right,arrivalVisit,arrived,true).Entry?.Seq==2,"arrival");
        }
        var a=new S.Active(k.Owner,k.Actor,k.Quest,k.Attempt,first?301:302);
        var t=first?new S.Ticket(a,5,171,44,1112):new S.Ticket(a,2,169,20039,559);
        var entry=new P.Entry(t,t,first?new(400,6275905,2006982,853292,0,1900653):
            new(569,6349133,2007241,853294,0,1900654),true,true,true,true,t.Zone);
        var display=new P.Display(k.Owner,k.Actor,k.Attempt,k.Quest,t.Stage,first?aPrompt:bPrompt,true);
        var verdict=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",first?12:4,true,true,false);
        S.Win win;
        using(var svc=Open())
        {
            host=new(k,t.Stage,t,null,null);
            Hold(svc.DragonChapterWon(Op(),k,entry,display,verdict));
            Hold(svc.DragonChapterWon(Op(),k,entry with {Interacted=false},display,verdict,true));
            Hold(svc.DragonChapterWon(Op(),k,entry,display with {Message=first?bPrompt:aPrompt},verdict,true));
            Hold(svc.DragonChapterWon(Op(),k,entry,display,verdict with {Won=false},true));
            var ack=svc.DragonChapterWon(Op(),k,entry,display,verdict,true);
            Check(ack.Entry?.Seq==t.Stage+1 && ack.Checkpoint!=null,"win "+ack.Reason);
            wins++;
            win=ack.Checkpoint!;
        }
        var arrival=new S.Arrival(a,t.Stage+1,first?16:26,1,5020000,first?400:418,1,false,true,0);
        var back=new R.DirectBack(win,arrival,first?17:28,first?[1175]:[1179,1180],true);
        R.CutArgument? arg=first?new(left,66608,job,job?1:0):null;
        var leave=Op();
        using(var svc=Open())
        {
            host=new(k,t.Stage+1,t,win,null);
            Hold(svc.DragonChapterBack(Op(),k,back,arg));
            Hold(svc.DragonChapterBack(Op(),k,back with {Arrival=arrival with {Territory=569}},arg,true));
            Hold(svc.DragonChapterBack(Op(),k,back with {Movies=[]},arg,true));
            if(first)
            {
                Hold(svc.DragonChapterBack(Op(),k,back,null,true));
                Hold(svc.DragonChapterBack(Op(),k,back,arg! with {Argument=job?0:1},true));
            }
            Check(svc.DragonChapterBack(leave,k,back,arg,true).Entry?.Seq==255,"return");
        }
        var person=first?speaker:receiver;
        var report=Visit(k,person,first?21:50,[],[],[],null,false);
        var proof=new T.Proof(t,255,person.Slot!.Value,person.Npc,person.Area,person.Level,report.Visit.Cast.Scene,
            0,true,true,true,true,first?pick:-1);
        R.TrialEnd? end=first?new(new(left,speaker,new(19,[traveler with {Slot=19}],
            [1013802,1012904,1013802,1013802],[]),0,true,true,true,false),20,1176,true):null;
        var claim=Op();
        using(var svc=Open())
        {
            host=new(k,255,t,win,leave.Id);
            No(svc.DragonChapterPay(Op(),k,back,leave.Id,report,proof,end));
            No(svc.DragonChapterPay(Op(),k,back,leave.Id,report,proof with {Choice=2},end,true));
            No(svc.DragonChapterPay(Op(),k,back,leave.Id,report,proof with {RewardAccepted=false},end,true));
            if(first)
            {
                No(svc.DragonChapterPay(Op(),k,back,leave.Id,report,proof,null,true));
                No(svc.DragonChapterPay(Op(),k,back,leave.Id,report,proof,end! with {Played=false},true));
            }
            var ack=svc.DragonChapterPay(claim,k,back,leave.Id,report,proof,end,true);
            Check(ack.Cleared && ack.Reward?.Gil==5000,"pay "+ack.Reason);
            paid++;
        }
        using(var svc=Open())
        {
            Check(svc.DragonChapterPay(claim,k,back,leave.Id,report,proof,end,true).Accepted,"retry pay");
            No(svc.DragonChapterPay(Op(),k,back,leave.Id,report,proof,end,true));
            var inv=svc.GetInventorySnapshot(Op());
            Check(inv.Gil-balance==(first?5000:10000),"once");
            for(int x=0;x<=1;x++)
            {
                var item=inv.Slots.Where(s=>s.ItemId==13637+x);
                Check(item.Sum(t=>t.Quantity)==(pick==x?5:0) && item.All(t=>!t.Hq),"choice");
            }
        }
    }
    using(var svc=Open())
    {
        host=new(third,0,null,null,null);
        No(svc.TakeAfterSong(Op(),third,next,true));
        No(svc.TakeAfterSong(Op(),third,next,null,true));
        No(svc.TakeAfterSong(Op(),third,next with {Offered=false},true,true));
        Check(svc.TakeAfterSong(Op(),third,next,true,true).Entry?.Seq==1,"third");
        following++;
    }
    choices.Add(new{talk=i,cut=j,pick,job});
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,wins,following,choices}));
