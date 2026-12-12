#nullable enable
using System.Text.Json;
using Reimagined.Runs;
using R=Reimagined.Runs.RunService;
using E=Reimagined.Runs.DutyObjective;
using P=Reimagined.Runs.PhysicalDuty;
using S=Reimagined.Runs.StoryDuty;
using T=Reimagined.Runs.DutyTurnIn;

var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int n=0,denied=0,checks=0,following=0,paid=0,opened=0,wins=0,returns=0;
Operation Op()=>new($"pagl69598-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome ack){Check(!ack.Accepted && ack.Reward==null,"unearned");denied++;}
void Hold(S.Ack ack){Check(!ack.Accepted && ack.Entry==null,"changed");denied++;}
int[] ids=[26728,26729,26730];
var prizes=new List<int>();
for(int choice=0;choice<3;choice++)
{
    var k=new R.RouteKey("offline","10",69598,198+choice*3);
    var next=k with {Quest=69599,Attempt=k.Attempt+1};
    var other=k with {Attempt=k.Attempt+2};
    R.RouteLedger? ledger=new(k,0,null,null,null);
    R Open()
    {
        var svc=new R(jobs,Path.GetFullPath($"pagl69598-{choice}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,a,q)=>o==k.Owner && a==k.Actor && ledger?.Key.Quest==q?ledger:null);
        return svc;
    }
    var first=new R.SceneVisit(k,new(1036352,8659261,402,null),new(1,[new(1036351,8659260,402,2)],[1022448],[]),0,true,true,true,false);
    var take=new R.OpeningVisit(first,0,false,0,true,true,null);
    R.SceneActor[] eight=[new(1036371,8667010,130,4),new(1036372,8667011,130,5),new(1036369,8697979,130,6),
        new(1036370,8697980,130,7),new(1036373,8697981,130,8),new(1001380,2469766,130,null),
        new(1001381,2469767,130,null),new(1011818,5675650,130,null)];
    int[] made=[1022448,1022448,1003873];
    var meet=first with {Target=new(1036368,8667007,130,3),Cast=new(5,eight,made,[])};
    var talk=new R.PaglthanTalk(meet,1,0,false,null,null);
    var pilot=first with {Target=new(1036374,8680512,130,9),Cast=new(11,[],[],[])};
    var contactOp=Op();
    var pilotOp=Op();
    var prompt=new P.Open(11,"LogMessageContentOpen",77,974);
    var display=new P.Display(k.Owner,k.Actor,k.Attempt,k.Quest,3,prompt,true);
    var open=new R.PaglthanTalk(pilot,2,0,false,display,contactOp.Id);
    var report=first with {Target=new(1036376,8680516,130,25),Cast=new(26,[],[],[])};
    R.SceneActor[] cast=[new(1036375,8680515,130,0),new(1036377,8680518,130,1),new(1036378,8680520,130,2),
        new(1036379,8680522,130,3),new(1036380,8680528,130,4),new(1036387,8680539,130,5)];
    var postVisit=report with {Key=next,Target=report.Target with {Slot=null},Cast=new(1,cast,made,[])};
    var post=new R.OpeningVisit(postVisit,0,false,0,true,true,null);
    long start;
    using(var svc=Open())
    {
        svc.CreateCharacter(Op(),"GLA");
        No(svc.TakePaglthan(Op(),k,take,true,true));
        svc.BeforeContactChain(Op(),69597,80);
        start=svc.GetInventorySnapshot(Op()).Gil;
        Check(!svc.GetInventorySnapshot(Op()).Slots.Any(s=>ids.Contains(s.ItemId)),"empty fixture");
        ledger=new(next,0,null,null,null);
        No(svc.TakePaglthan(Op(),next,post,true,true));
        ledger=new(k,0,null,null,null);
        No(svc.TakePaglthan(Op(),k,take,true));
        No(svc.TakePaglthan(Op(),k,take,null,true));
        No(svc.TakePaglthan(Op(),k,take,false,true));
        foreach(var v in new R.OpeningVisit?[]{null,take with {Offered=false},take with {OfferScene=1},
            take with {Accepted=null},take with {Prompt=prompt},take with {Visit=first with {Target=report.Target}},
            take with {Visit=first with {Target=first.Target with {Slot=1}}},take with {Visit=first with {Key=other}},
            take with {Visit=first with {Dispatched=false}},take with {Visit=first with {Cancelled=true}},
            take with {Visit=first with {Cast=new(1,[],[1022448],[])}},take with {Visit=first with {SeqZero=null}},
            take with {Visit=first with {Cast=first.Cast with {Created=[]}}}})
            No(svc.TakePaglthan(Op(),k,v,true,true));
        var accepted=svc.TakePaglthan(Op(),k,take,true,true);
        Check(accepted.Entry?.Seq==1,"accept "+accepted.Reason);
        No(svc.PaglthanContact(Op(),k,talk,null,true));
        ledger=new(k,1,null,null,null);
        No(svc.PaglthanContact(Op(),k,talk,null));
        foreach(var v in new R.SceneVisit[]{meet with {Key=other},meet with {Target=new(1036375,8680515,130,17)},
            meet with {Target=meet.Target with {Area=402}},meet with {Target=meet.Target with {Slot=4}},
            meet with {Cast=new(5,eight[..5],made,[])},meet with {Cast=new(5,eight,made.Distinct().ToArray(),[])},
            meet with {Cast=new(5,eight,[1022448,1003873,1022448],[])},meet with {Cast=new(11,eight,made,[])},
            meet with {Dispatched=false},meet with {Arrived=null},meet with {Finished=false},meet with {Cancelled=true}})
            No(svc.PaglthanContact(Op(),k,talk with {Visit=v},null,true));
        for(int i=0;i<eight.Length;i++)
        {
            var wrong=eight.ToArray();
            wrong[i]=wrong[i] with {Slot=99};
            No(svc.PaglthanContact(Op(),k,talk with {Visit=meet with {Cast=new(5,wrong,made,[])}},null,true));
        }
        No(svc.PaglthanContact(Op(),k,talk with {AL=1},null,true));
        No(svc.PaglthanContact(Op(),k,talk with {Flag=true},null,true));
        No(svc.PaglthanContact(Op(),k,talk with {Display=display},null,true));
        Check(svc.PaglthanContact(contactOp,k,talk,null,true).Entry?.Seq==2,"contact");
        No(svc.PaglthanContact(Op(),k,talk,null,true));
    }
    using(var svc=Open())
    {
        Check(svc.PaglthanContact(contactOp,k,talk,null,true).Entry?.Seq==2,"contact retry");
        ledger=new(k,2,null,null,null);
        No(svc.PaglthanContact(Op(),k,open,talk));
        No(svc.PaglthanContact(Op(),k,open,null,true));
        No(svc.PaglthanContact(Op(),k,open,talk with {Flag=true},true));
        foreach(var v in new R.PaglthanTalk?[]{null,open with {PriorId=null},open with {PriorId="missing"},
            open with {Visit=pilot with {Target=pilot.Target with {Slot=23}}},open with {Visit=pilot with {Cast=new(18,[],[],[])}},
            open with {Visit=pilot with {SeqZero=null}},open with {Display=null},open with {Display=display with {Seen=null}},
            open with {Display=display with {Message=prompt with {Content=78}}},
            open with {Display=display with {Message=prompt with {Image=975}}},
            open with {Display=display with {Message=prompt with {Method="OpenDawnUI"}}}})
            No(svc.PaglthanContact(Op(),k,v,talk,true));
        var ack=svc.PaglthanContact(pilotOp,k,open,talk,true);
        Check(ack.Entry?.Seq==3,"pilot "+ack.Reason);opened++;
    }
    var active=new S.Active(k.Owner,k.Actor,k.Quest,k.Attempt,93801+choice);
    var t=new S.Ticket(active,3,777,77,938);
    var wrongDuty=t with {Cfc=778,Content=78,Zone=939};
    var entry=new P.Entry(t,t,new(130,8680737,2011521,854316,0,1900784),true,true,true,true,938);
    var result=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",16,true,true,false);
    var actor=new E.Actor(t,8776,10077,12650);
    var last=new E.Last(actor,actor,true);
    var marks=Enumerable.Range(0,6).Select(i=>new E.Mark(t,28,i,25100+i,true)).ToArray();
    var evidence=new E.Evidence(marks,last,result);
    S.Win victory;
    var won=Op();
    using(var svc=Open())
    {
        Check(svc.PaglthanContact(pilotOp,k,open,talk,true).Entry?.Seq==3,"pilot retry");
        ledger=new(k,3,t,null,null);
        Hold(svc.PaglthanWon(Op(),k,open,pilotOp.Id,entry,evidence));
        Hold(svc.PaglthanWon(Op(),k,open,"missing",entry,evidence,true));
        Hold(svc.PaglthanWon(Op(),k,open with {PriorId="other"},pilotOp.Id,entry,evidence,true));
        foreach(var e in new P.Entry?[]{null,entry with {Object=entry.Object with {ArraySlot=1,Guide=721668}},
            entry with {Object=entry.Object with {Guide=721668}},entry with {Object=entry.Object with {Level=8680512}},
            entry with {Object=entry.Object with {Zone=402}},entry with {Object=entry.Object with {EObj=1036374}},
            entry with {ActualZone=130},entry with {Entered=wrongDuty},entry with {Selected=false},entry with {Accepted=null},
            entry with {InReach=false},entry with {Interacted=null}})
            Hold(svc.PaglthanWon(Op(),k,open,pilotOp.Id,e,evidence,true));
        foreach(var r in new S.Result[]{result with {Won=null},result with {Won=false},result with {Dispatched=null},
            result with {PriorFlag=true},result with {Family="OpenDawnUI"},result with {Listener=24},
            result with {Reported=wrongDuty},result with {Reported=t with {Session=active with {Instance=93812}}},
            result with {Entered=t with {Session=active with {Attempt=other.Attempt}}}})
            Hold(svc.PaglthanWon(Op(),k,open,pilotOp.Id,entry,evidence with {Verdict=r},true));
        foreach(var ev in new E.Evidence?[]{null,evidence with {Last=last with {DeathConfirmed=null}},
            evidence with {Last=last with {Defeated=actor with {RuntimeId=8777}}},
            evidence with {Last=last with {Appeared=actor with {NameId=10075}}},
            evidence with {Last=last with {Defeated=actor with {BaseId=12649}}},
            evidence with {Marks=marks[..5]},evidence with {Marks=marks.Reverse().ToArray()}})
            Hold(svc.PaglthanWon(Op(),k,open,pilotOp.Id,entry,ev,true));
        foreach(var wrong in new[]{actor with {RuntimeId=0},actor with {NameId=10075,BaseId=12649},
                                    actor with {Ticket=wrongDuty},actor with {NameId=12650,BaseId=10077}})
            Hold(svc.PaglthanWon(Op(),k,open,pilotOp.Id,entry,evidence with {Last=new(wrong,wrong,true)},true));
        for(int i=0;i<6;i++)
        {
            var copy=marks.ToArray();
            copy[i]=copy[i] with {Completed=false};
            Hold(svc.PaglthanWon(Op(),k,open,pilotOp.Id,entry,evidence with {Marks=copy},true));
            copy[i]=marks[i] with {Text=25106};
            Hold(svc.PaglthanWon(Op(),k,open,pilotOp.Id,entry,evidence with {Marks=copy},true));
        }
        var ack=svc.PaglthanWon(won,k,open,pilotOp.Id,entry,evidence,true);
        Check(ack.Entry?.Seq==4 && ack.Checkpoint!=null,"victory "+ack.Reason);wins++;victory=ack.Checkpoint!;
        Hold(svc.PaglthanWon(Op(),k,open,pilotOp.Id,entry,evidence,true));
    }
    var arrival=new S.Arrival(active,4,24,1,5020000,130,1,false,true,0);
    var back=new R.DirectBack(victory,arrival,25,[2482,2483],true);
    var returned=Op();
    using(var svc=Open())
    {
        Check(svc.PaglthanWon(won,k,open,pilotOp.Id,entry,evidence,true).Checkpoint==victory,"win retry");
        var fake=victory with {ReceiptId="absent"};
        ledger=new(k,4,t,fake,null);
        Hold(svc.PaglthanBack(Op(),k,back with {Victory=fake},true));
        ledger=new(k,4,t,victory,null);
        Hold(svc.PaglthanBack(Op(),k,back));
        foreach(var v in new R.DirectBack?[]{null,back with {BeforeScene=3},back with {Movies=[2483,2482]},
            back with {Movies=[2482]},back with {MovieEnded=null},back with {Arrival=arrival with {Kind=2}},
            back with {Arrival=arrival with {Source=5010000}},back with {Arrival=arrival with {Territory=938}},
            back with {Arrival=arrival with {Territory=402}},back with {Arrival=arrival with {Slot=16}},
            back with {Arrival=arrival with {Dispatched=false}},back with {Arrival=arrival with {Bit=2}},
            back with {Arrival=arrival with {PriorFlag=true}},back with {Arrival=arrival with {SeqZero=null}},
            back with {Arrival=arrival with {Session=active with {Instance=1}}}})
            Hold(svc.PaglthanBack(Op(),k,v,true));
        var ack=svc.PaglthanBack(returned,k,back,true);
        Check(ack.Entry?.Seq==255,"return "+ack.Reason);returns++;
        Hold(svc.PaglthanBack(Op(),k,back,true));
    }
    var proof=new T.Proof(t,255,25,1036376,130,8680516,26,0,true,true,true,true,choice);
    var pay=Op();
    using(var svc=Open())
    {
        Check(svc.PaglthanBack(returned,k,back,true).Entry?.Seq==255,"return retry");
        ledger=new(k,255,t,victory,"absent");
        No(svc.GivePaglthan(Op(),k,back,"absent",report,proof,true));
        ledger=new(k,255,t,victory,returned.Id);
        No(svc.GivePaglthan(Op(),k,back,returned.Id,report,proof));
        foreach(var bad in new T.Proof?[]{null,proof with {Choice=-1},proof with {Choice=3},proof with {Npc=1036374},
            proof with {Slot=18},proof with {Slot=11},proof with {Last=wrongDuty},proof with {Scene=19},
            proof with {ReachedReport=false},proof with {RewardAccepted=null},proof with {Completed=false},proof with {Dispatched=false}})
            No(svc.GivePaglthan(Op(),k,back,returned.Id,report,bad,true));
        foreach(var v in new R.SceneVisit?[]{null,postVisit,report with {Target=postVisit.Target},report with {Key=other},
            report with {Cast=postVisit.Cast},report with {Cancelled=true}})
            No(svc.GivePaglthan(Op(),k,back,returned.Id,v,proof,true));
        Check(!svc.GetQuestSnapshot(Op()).Completed.Contains(69598),"premature credit");
        var ack=svc.GivePaglthan(pay,k,back,returned.Id,report,proof,true);
        Check(ack.Cleared && ack.Reward is {Gil:0,Items.Count:1},"payment "+ack.Reason);paid++;
    }
    using(var svc=Open())
    {
        Check(svc.GivePaglthan(pay,k,back,returned.Id,report,proof,true).Accepted,"reward retry");
        No(svc.GivePaglthan(Op(),k,back,returned.Id,report,proof,true));
        No(svc.GivePaglthan(Op(),k,back,returned.Id,report,proof with {Choice=(choice+1)%3},true));
        var inv=svc.GetInventorySnapshot(Op());
        var earned=inv.Slots.Where(s=>ids.Contains(s.ItemId)).ToArray();
        Check(inv.Gil==start && earned.Sum(s=>s.Quantity)==1 &&
              earned.All(s=>s.ItemId==ids[choice] && !s.Hq),"one normal materia");
        prizes.Add(ids[choice]);
        var snapshot=svc.GetQuestSnapshot(Op());
        Check(snapshot.Completed.Contains(69598) && snapshot.Active.Count==0,"no auto-accept");
        ledger=new(next,0,null,null,null);
        No(svc.TakePaglthan(Op(),next,post,true));
        No(svc.TakePaglthan(Op(),next,post,null,true));
        No(svc.TakePaglthan(Op(),next,post with {Flag=true},true,true));
        No(svc.TakePaglthan(Op(),next,post with {AL=1},true,true));
        No(svc.TakePaglthan(Op(),next,post with {Accepted=null},true,true));
        foreach(var bad in new R.SceneVisit[]{postVisit with {SeqZero=null},postVisit with {SeqZero=1},
            postVisit with {Target=report.Target},postVisit with {Target=postVisit.Target with {Slot=18}},
            postVisit with {Cast=new(1,cast.Reverse().ToArray(),made,[])},
            postVisit with {Cast=new(1,cast[..5],made,[])},postVisit with {Cast=new(1,cast,made.Distinct().ToArray(),[])},
            postVisit with {Cancelled=true}})
            No(svc.TakePaglthan(Op(),next,post with {Visit=bad},true,true));
        var ack=svc.TakePaglthan(Op(),next,post,true,true);
        Check(ack.Entry is {Quest:69599,Seq:1},"next "+ack.Reason);following++;
        No(svc.TakePaglthan(Op(),next,post,true,true));
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,following,opened,wins,returns,prizes,next=69599}));
