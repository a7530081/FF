#nullable enable
using Reimagined.Runs;
using System.Text.Json;
using R=Reimagined.Runs.RunService;
using E=Reimagined.Runs.DutyObjective;
using P=Reimagined.Runs.PhysicalDuty;
using S=Reimagined.Runs.StoryDuty;
using T=Reimagined.Runs.DutyTurnIn;

var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int n=0,checks=0,denied=0,paid=0,following=0,wins=0,returned=0,targets=0;
Operation Op()=>new($"depths69305-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
void Hold(S.Ack r){Check(!r.Accepted && r.Checkpoint==null && r.Entry==null,"duty changed");denied++;}
var key=new R.RouteKey("offline","10",69305,112);
var old=key with {Attempt=111};
var next=key with {Quest=69306,Attempt=113};
R.RouteLedger? host=new(key,0,null,null,null);
R Open()
{
    var svc=new R(jobs,Path.GetFullPath("depths69305-route.json"));
    svc.AttachItems(items,starter);
    svc.AttachQuests(book);
    svc.AttachRouteLedger((owner,id,q)=>owner==key.Owner && id==key.Actor && q==host?.Key.Quest?host:null);
    return svc;
}
R.SceneVisit Visit(R.RouteKey k,R.SceneActor who,int scene,R.SceneActor[] bound,int[] made,int[] films)=>
    new(k,who,new(scene,bound,made,films),0,true,true,true,false);
var issuer=new R.SceneActor(1032555,8262664,813,null);
var contact=new R.SceneActor(1032539,8260753,814,1);
var take=new R.OpeningVisit(Visit(key,issuer,1,[new(1032554,8262663,813,0)],[],[]),0,false,0,true,true,null);
var later=new R.OpeningVisit(Visit(next,contact with {Slot=null},1,[new(1032540,8260754,814,0),
    new(1032541,8260755,814,1),new(1032542,8260756,814,2),new(1032544,8260758,814,3)],[],[]),0,false,0,true,true,null);
long start;
using(var svc=Open())
{
    svc.CreateCharacter(Op(),"GLA");
    No(svc.TakeDepths(Op(),key,take,true,true));
    svc.BeforeContactChain(Op(),69304,80);
    start=svc.GetInventorySnapshot(Op()).Gil;
    No(svc.TakeDepths(Op(),key,take,true));
    No(svc.TakeDepths(Op(),key,take,null,true));
    foreach(var bad in new[]{take with {Offered=false},take with {Accepted=null},take with {AL=1},
              take with {Flag=true},take with {OfferScene=1},take with {Visit=later.Visit}})
        No(svc.TakeDepths(Op(),key,bad,true,true));
    var v=take.Visit;
    foreach(var wrong in new[]{v with {Arrived=null},v with {Dispatched=false},v with {Finished=false},
            v with {Target=issuer with {Slot=0}},v with {Cast=v.Cast with {Bound=[]}},v with {Key=old}})
        No(svc.TakeDepths(Op(),key,take with {Visit=wrong},true,true));
    var op=Op();
    var ack=svc.TakeDepths(op,key,take,true,true);
    Check(ack.Entry?.Seq==1 && ack.Entry.Quest==69305,"take "+ack.Reason);
    Check(svc.TakeDepths(op,key,take,true,true).Accepted,"retry take");
    No(svc.TakeDepths(Op(),key,take,true,true));
}
var first=Visit(key,contact,4,[],[],[2244]);
var second=Visit(key,contact,5,[],[],[]);
var message=new P.Open(5,"LogMessageContentOpen",74,861);
var pair=new R.DepthOpening(first,second,0,false,true,true,message);
var startPair=Op();
using(var svc=Open())
{
    No(svc.OpenDepths(Op(),key,pair,true));
    host=new(key,1,null,null,null);
    No(svc.OpenDepths(Op(),key,pair));
    No(svc.OpenDepths(Op(),key,null,true));
    foreach(var wrong in new[]{pair with {First=second,Second=first},pair with {Second=first},
            pair with {AL=1},pair with {PriorFlag=true},pair with {SameInteraction=null},pair with {InOrder=false},
            pair with {Display=message with {Scene=4}},pair with {Display=message with {Content=714}},
            pair with {Display=message with {Image=0}}})
        No(svc.OpenDepths(Op(),key,wrong,true));
    foreach(var v in new[]{first,second})
    foreach(var wrong in new[]{v with {Key=old},v with {Arrived=null},v with {Dispatched=false},
            v with {Cancelled=true},v with {Finished=false},v with {Target=contact with {Slot=8}},
            v with {Target=contact with {Level=8260754}},v with {Target=issuer},
            v with {Cast=v.Cast with {Movies=[2245]}}})
        No(svc.OpenDepths(Op(),key,v==first?pair with {First=wrong}:pair with {Second=wrong},true));
    var ack=svc.OpenDepths(startPair,key,pair,true);
    Check(ack.Entry?.Seq==2 && ack.Reward==null,"pair "+ack.Reason);
    Check(svc.OpenDepths(startPair,key,pair,true).Accepted,"pair retry");
    No(svc.OpenDepths(Op(),key,pair,true));
}

var active=new S.Active(key.Owner,key.Actor,key.Quest,key.Attempt,821);
var t=new S.Ticket(active,2,714,74,898);
var entry=new P.Entry(t,t,new(814,8260764,2010952,854212,0,1900760),true,true,true,true,898);
var display=new P.Display(key.Owner,key.Actor,key.Attempt,key.Quest,2,message,true);
var verdict=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",7,true,true,false);
var actor=new E.Actor(t,311,9264,11519);
var marks=Enumerable.Range(0,6).Select(i=>new E.Mark(t,14,i,24100+i,true)).ToArray();
var evidence=new E.Evidence(marks,new(actor,actor,true),verdict);
var other=actor with {RuntimeId=312};
var alias=actor with {BaseId=9020};
var changed=evidence with {Last=new(other,other,true)};
var victory=Op();
S.Win win;
using(var svc=Open())
{
    host=new(key,2,t,null,null);
    Hold(svc.DepthsWon(Op(),key,startPair.Id,pair,entry,display,evidence));
    Hold(svc.DepthsWon(Op(),key,"missing",pair,entry,display,evidence,true));
    Hold(svc.DepthsWon(Op(),key,startPair.Id,pair with {InOrder=null},entry,display,evidence,true));
    Hold(svc.DepthsWon(Op(),key,startPair.Id,pair,entry,display with {Seen=false},evidence,true));
    foreach(var e in new[]{entry with {ActualZone=918},entry with {Interacted=null},entry with {InReach=false},
            entry with {Selected=false},entry with {Object=entry.Object with {EObj=2010953,Level=8260765}},
            entry with {Object=entry.Object with {Guide=1900761}},entry with {Object=entry.Object with {ArraySlot=1}},
            entry with {Entered=t with {Session=active with {Instance=845}}}})
        Hold(svc.DepthsWon(Op(),key,startPair.Id,pair,e,display,evidence,true));
    foreach(var bad in new[]{evidence with {Marks=marks[..5]},evidence with {Marks=marks.Reverse().ToArray()},
            evidence with {Last=new(actor,other,true)},evidence with {Last=new(alias,alias,true)},
            evidence with {Last=new(actor,actor,null)},evidence with {Verdict=verdict with {Won=false}},
            evidence with {Verdict=verdict with {Listener=14}},evidence with {Verdict=verdict with {PriorFlag=true}},
            evidence with {Verdict=verdict with {Reported=t with {Session=active with {Instance=999}}}}})
        Hold(svc.DepthsWon(Op(),key,startPair.Id,pair,entry,display,bad,true));
    for(int j=0;j<6;j++)
    foreach(var m in new[]{marks[j] with {Completed=false},marks[j] with {Group=13},
                           marks[j] with {Text=24106},marks[j] with {Ticket=t with {Zone=918}}})
    {
        var failed=marks.ToArray();
        failed[j]=m;
        Hold(svc.DepthsWon(Op(),key,startPair.Id,pair,entry,display,evidence with {Marks=failed},true));
    }
    var ok=svc.DepthsWon(victory,key,startPair.Id,pair,entry,display,evidence,true);
    Check(ok.Entry?.Seq==3 && ok.Checkpoint!=null,"won "+ok.Reason);win=ok.Checkpoint!;wins++;targets+=marks.Length;
    Check(svc.DepthsWon(victory,key,startPair.Id,pair,entry,display,evidence,true).Checkpoint==win,"retry win");
    Hold(svc.DepthsWon(Op(),key,startPair.Id,pair,entry,display,evidence,true));
}
var arrival=new S.Arrival(active,3,14,1,5020000,918,1,false,true,0);
var back=new R.DirectBack(win,arrival,17,[2245],true);
var leave=Op();
var receiver=new R.SceneActor(1032549,8270118,918,16);
var visit=Visit(key,receiver,20,[],[1026571,1026571,1026568,1026567,1026569,1026570,1027137],[]);
var p=new T.Proof(t,255,16,1032549,918,8270118,20,0,true,true,true,true,-1);
var report=new R.DepthReport(visit,p,[new(7,2,false),new(28,3,false),new(400,5,false),new(524,5,true)]);
using(var svc=Open())
{
    host=new(key,3,t,win,null);
    No(svc.DepthsPay(Op(),key,back,leave.Id,evidence,report,true));
    Hold(svc.DepthsBack(Op(),key,back,evidence));
    Hold(svc.DepthsBack(Op(),key,back,changed,true));
    Hold(svc.DepthsBack(Op(),key,back,null,true));
    foreach(var wrong in new[]{arrival with {Kind=2},arrival with {Territory=898},arrival with {PriorFlag=true},
           arrival with {Source=2010953,Slot=15},arrival with {Dispatched=null},arrival with {Territory=814},
           arrival with {Slot=17},arrival with {Session=active with {Attempt=111}}})
        Hold(svc.DepthsBack(Op(),key,back with {Arrival=wrong},evidence,true));
    foreach(var bad in new[]{back with {BeforeScene=18},back with {Movies=[]},
            back with {Movies=[2244]},back with {MovieEnded=null},back with {Victory=win with {ReceiptId="old"}}})
        Hold(svc.DepthsBack(Op(),key,bad,evidence,true));
    Check(svc.DepthsBack(leave,key,back,evidence,true).Entry?.Seq==255,"return");returned++;
}
var pay=Op();
using(var svc=Open())
{
    Check(svc.DepthsBack(leave,key,back,evidence,true).Accepted,"retry return");
    host=new(key,255,t,win,leave.Id);
    No(svc.DepthsPay(Op(),key,back,leave.Id,evidence,report));
    No(svc.DepthsPay(Op(),key,back,leave.Id,changed,report,true));
    No(svc.DepthsPay(Op(),key,back,win.ReceiptId,evidence,report,true));
    host=host with {ReturnedId="absent"};
    No(svc.DepthsPay(Op(),key,back,"absent",evidence,report,true));
    host=host with {ReturnedId=leave.Id};
    foreach(var bad in new[]{p with {RewardAccepted=false},p with {Completed=false},p with {ReachedReport=null},
            p with {Choice=0},p with {Npc=1032543},p with {Slot=17},p with {Level=8270117},p with {Area=898}})
        No(svc.DepthsPay(Op(),key,back,leave.Id,evidence,report with {Proof=bad},true));
    foreach(var bad in new[]{visit with {Cast=visit.Cast with {Created=visit.Cast.Created.Distinct().ToArray()}},
            visit with {Target=receiver with {Npc=1026571}},visit with {Target=receiver with {Area=898}},
            visit with {Target=receiver with {Slot=12}},visit with {Cast=visit.Cast with {Scene=19}},
            visit with {Arrived=null},visit with {Cancelled=true},visit with {Dispatched=false}})
        No(svc.DepthsPay(Op(),key,back,leave.Id,evidence,report with {Visit=bad},true));
    foreach(var bad in new[]{report with {Visibility=[]},report with {Visibility=report.Visibility[..3]},
            report with {Visibility=report.Visibility.Select(v=>v with {Shown=true}).ToArray()}})
        No(svc.DepthsPay(Op(),key,back,leave.Id,evidence,bad,true));
    Check(svc.GetInventorySnapshot(Op()).Gil==start,"early credit");
    var done=svc.DepthsPay(pay,key,back,leave.Id,evidence,report,true);
    Check(done.Cleared && done.Reward?.Gil==4000,"reward "+done.Reason);paid++;
}
var exit=new R.DepthExit(key,next,pay.Id,new(2010954,8270123,918,null),854231,1,131363,814,8341503,true,true,true);
using(var svc=Open())
{
    Check(svc.DepthsPay(pay,key,back,leave.Id,evidence,report,true).Accepted,"payment retry");
    No(svc.DepthsPay(Op(),key,back,leave.Id,evidence,report,true));
    No(svc.AfterDepths(Op(),next,later,true,exit,back,leave.Id,evidence,report,true));
    host=new(next,0,null,null,null);
    No(svc.AfterDepths(Op(),next,later,true,exit,back,leave.Id,evidence,report));
    No(svc.AfterDepths(Op(),next,later,true,exit,back,leave.Id,changed,report,true));
    No(svc.AfterDepths(Op(),next,later,true,exit,back,win.ReceiptId,evidence,report,true));
    foreach(var bad in new[]{exit with {From=old},exit with {To=key},exit with {PaidId=leave.Id},
           exit with {Handler=69305},exit with {ArraySlot=0},exit with {Exit=new(2010953,8260765,814,17)},
           exit with {Warp=131369},exit with {Landing=8260773},exit with {Destination=918},
           exit with {Interacted=false},exit with {Confirmed=null},exit with {Arrived=false}})
        No(svc.AfterDepths(Op(),next,later,true,bad,back,leave.Id,evidence,report,true));
    var v=later.Visit;
    foreach(var bad in new[]{v with {Target=contact},v with {Target=v.Target with {Slot=8}},
            v with {Cast=v.Cast with {Bound=v.Cast.Bound[..3]}},v with {Cancelled=true},v with {Arrived=false}})
        No(svc.AfterDepths(Op(),next,later with {Visit=bad},true,exit,back,leave.Id,evidence,report,true));
    var resume=Op();
    var ok=svc.AfterDepths(resume,next,later,true,exit,back,leave.Id,evidence,report,true);
    Check(ok.Entry is {Quest:69306,Seq:1} && ok.Reward==null,"following "+ok.Reason);following++;
    Check(svc.AfterDepths(resume,next,later,true,exit,back,leave.Id,evidence,report,true).Accepted,"next retry");
    No(svc.AfterDepths(Op(),next,later,true,exit,back,leave.Id,evidence,report,true));
}
using(var svc=Open())
{
    Check(svc.GetInventorySnapshot(Op()).Gil-start==4000,"once only");
    var snap=svc.GetQuestSnapshot(Op());
    Check(snap.Completed.Contains(69305) && snap.Active.Single() is {Quest:69306,Seq:1},"after reload");
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,following,wins,returned,targets}));
