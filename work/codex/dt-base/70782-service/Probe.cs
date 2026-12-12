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
int n=0,checks=0,denied=0;
Operation Op()=>new($"topics70782-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Reward==null && !r.Cleared,"credited");denied++;}
void Hold(S.Ack r){Check(!r.Accepted && r.Checkpoint==null && r.Entry==null,"duty changed");denied++;}
int paid=0,following=0,wins=0,grants=0,trades=0;
int[] ids=[41757,41761,41768,41769];
int[][] orders=[[0,1,2],[2,0,1],[1,2,0],[2,1,0],[1,0,2],[0,2,1]];
int[] levels=[11040491,11040563,11040623],scenes=[7,9,10],rows=[59,64,70];
string[] fields=["BH","BL","CH"];
for(int run=0;run<orders.Length;run++)
{
    int pick=run%4;
    var key=new R.RouteKey("offline","10",70782,1000+run);
    var next=key with {Quest=70783,Attempt=2000+run};
    R.RouteLedger? host=new(key,0,null,null,null);
    R.TopicLedger? ledger=null;
    R Open()
    {
        var svc=new R(jobs,Path.GetFullPath($"topics70782-{run}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,u,q)=>o==key.Owner && u==key.Actor && q==host?.Key.Quest?host:null);
        svc.AttachTopicLedger(k=>k==key?ledger:null);
        return svc;
    }
    R.WalkVisit Visit(R.SceneActor actor,int scene,R.SceneActor[] cast,int count=0)=>
        new(new(key,actor,new(scene,cast,[],[]),0,true,true,true,false),[],[],count,false,null,null,null,null);
    var issuer=new R.SceneActor(1052202,11040241,1186,null);
    var offer=new R.WalkOffer(Visit(issuer,1,[new(1052198,11040229,1186,0),new(1052199,11040230,1186,1),
        new(1052200,11040232,1186,2),new(1052201,11040239,1186,3),new(1052203,11040243,1186,4)]),0,true,true,true);
    long balance;
    using(var svc=Open())
    {
        svc.CreateCharacter(Op(),"GLA");
        No(svc.TopicOffer(Op(),key,offer,true));
        svc.BeforeContactChain(Op(),70781,100);
        balance=svc.GetInventorySnapshot(Op()).Gil;
        No(svc.TopicOffer(Op(),key,offer));
        No(svc.TopicOffer(Op(),key,offer with {Eligible=null},true));
        var v=offer.Event.Visit;
        foreach(var bad in new[]{v with {SeqZero=null},v with {Cancelled=true},v with {Target=issuer with {Slot=0}},
            v with {Cast=v.Cast with {Bound=[]}},v with {Dispatched=null},v with {Arrived=false}})
            No(svc.TopicOffer(Op(),key,offer with {Event=offer.Event with {Visit=bad}},true));
        var start=Op();
        Check(svc.TopicOffer(start,key,offer,true).Entry?.Seq==1,"offer");
        Check(svc.TopicOffer(start,key,offer,true).Accepted,"offer retry");
    }
    var receipts=new List<R.TopicGrant>();
    var tradeVisit=Visit(new(1048161,10414091,1207,8),12,[]);
    host=new(key,1,null,null,null);
    for(int i=0;i<3;i++)
    {
        using var svc=Open();
        int index=orders[run][i];
        var actor=new R.SceneActor(1052204+index,levels[index],1191,5+index);
        var e=Visit(actor,scenes[index],[],i);
        var v=e.Visit;
        var op=Op();
        var g=new R.TopicGrant(key,op.Id,actor,scenes[index],rows[index],i,i+1,index+1,true,2003712+index,1,fields[index],true);
        ledger=null;
        No(svc.TopicFound(op,key,e,true));
        foreach(var bad in new[]{g with {Key=next},g with {Key=key with {Attempt=99}},
            g with {Key=key with {Actor="11"}},g with {Id="another"},g with {Before=3},g with {After=i},
            g with {Bit=4},g with {FlagSet=false},g with {Item=2003712+(index+1)%3},g with {Count=0},
            g with {Count=2},g with {Credited=null},g with {Credited=false},g with {Field=fields[(index+2)%3]},
            g with {TextRow=60},g with {Scene=8},g with {Actor=actor with {Slot=15}}})
        {
            ledger=new([..receipts,bad],null);
            No(svc.TopicFound(op,key,e,true));
        }
        if(i>0)
        {
            var stale=Op();
            var prior=receipts[0];
            var duplicate=prior with {Id=stale.Id,Before=i,After=i+1};
            ledger=new([..receipts,duplicate],null);
            No(svc.TopicFound(stale,key,Visit(prior.Actor,prior.Scene,[],i),true));
            var forged=Op();
            var altered=receipts.ToArray();
            altered[0]=prior with {Id="uncommitted"};
            ledger=new([..altered,g with {Id=forged.Id}],null);
            No(svc.TopicFound(forged,key,e,true));
        }
        ledger=new([..receipts,g],null);
        No(svc.TopicFound(op,key,e));
        No(svc.TopicFound(op,key,e with {Flag=true},true));
        No(svc.TopicFound(op,key,e with {AL=3},true));
        foreach(var bad in new[]{v with {Target=actor with {Level=11125603}},v with {Target=actor with {Area=1207}},
            v with {Target=actor with {Slot=16}},v with {Cancelled=true},v with {SeqZero=null},v with {Finished=false},
            v with {Cast=v.Cast with {Scene=8}},v with {Cast=v.Cast with {Scene=11}},
            v with {Cast=v.Cast with {Scene=21}},v with {Cast=v.Cast with {Scene=22}}})
            No(svc.TopicFound(op,key,e with {Visit=bad},true));
        var found=svc.TopicFound(op,key,e,true);
        Check(found.Entry?.Seq==(i==2?2:1) && found.Entry.Counters.GetValueOrDefault("UI8AL")==(i==2?0:i+1),
            "grant "+run+" "+i+" "+found.Reason);
        grants++;
        Check(svc.TopicFound(op,key,e,true).Accepted,"grant retry");
        var repeat=Op();
        ledger=new([..receipts,g with {Id=repeat.Id}],null);
        No(svc.TopicFound(repeat,key,e,true));
        receipts.Add(g);
        host=new(key,2,null,null,null);
        ledger=new(receipts.ToArray(),null);
        No(svc.TopicExchange(Op(),key,tradeVisit,true));
        host=new(key,1,null,null,null);
    }
    var debits=receipts.OrderBy(g=>g.Item).Select((g,j)=>new R.TopicDebit(j+1,g.Item,1,g.Id)).ToArray();
    var commit=Op();
    var trade=new R.TopicTrade(key,commit.Id,tradeVisit.Visit.Target,12,"event",debits,1,true,false,14,3523,true);
    host=new(key,2,null,null,null);
    using(var svc=Open())
    {
        R.TopicDebit[] Wrong(int j,R.TopicDebit bad){var s=debits.ToArray();s[j]=bad;return s;}
        foreach(var bad in new[]{trade with {Key=next},trade with {Key=key with {Attempt=0}},trade with {Result=0},
            trade with {Committed=null},trade with {Committed=false},trade with {Cancelled=true},trade with {Cancelled=null},
            trade with {Movie=3524},trade with {MovieScene=12},trade with {Ended=false},trade with {Mode="inventory"},
            trade with {Id="old"},trade with {Actor=issuer},trade with {Slots=debits[..2]},
            trade with {Slots=debits.Reverse().ToArray()},trade with {Slots=[]}})
        {
            ledger=new(receipts.ToArray(),bad);
            No(svc.TopicExchange(commit,key,tradeVisit,true));
        }
        for(int j=0;j<3;j++)
        {
            int otherSlot=(j+1)%3;
            foreach(var bad in new[]{debits[j] with {Count=2},debits[j] with {Item=debits[otherSlot].Item},
                debits[j] with {Slot=0},debits[j] with {SourceId=debits[otherSlot].SourceId}})
            {
                ledger=new(receipts.ToArray(),trade with {Slots=Wrong(j,bad)});
                No(svc.TopicExchange(commit,key,tradeVisit,true));
            }
        }
        ledger=new(receipts.Take(2).ToArray(),trade);
        No(svc.TopicExchange(commit,key,tradeVisit,true));
        var forged=Op();
        var fake=receipts.Select(g=>g with {Id="fake"+g.Item}).ToArray();
        ledger=new(fake,trade with {Id=forged.Id,Slots=debits.Select(d=>d with {SourceId="fake"+d.Item}).ToArray()});
        No(svc.TopicExchange(forged,key,tradeVisit,true));
        ledger=new(receipts.ToArray(),trade);
        No(svc.TopicExchange(commit,key,tradeVisit));
        No(svc.TopicExchange(commit,key,tradeVisit with {Flag=true},true));
        No(svc.TopicExchange(commit,key,tradeVisit with {AL=3},true));
        No(svc.TopicExchange(commit,key,Visit(new(1048083,10414065,1186,null),12,[]),true));
        No(svc.TopicExchange(commit,key,tradeVisit with {Visit=tradeVisit.Visit with {Cancelled=true}},true));
        var exchanged=svc.TopicExchange(commit,key,tradeVisit,true);
        Check(exchanged.Entry?.Seq==3,"trade "+run+" "+exchanged.Reason);
        trades++;
    }
    var prompt=new P.Open(23,"InstanceDungeonOpenDisplay",100,1358);
    var talk=Visit(new(1052207,11040793,1191,17),23,[new(1052208,11040805,1191,18),
        new(1052209,11040818,1191,19),new(1052210,11040822,1191,20),new(1052211,11040828,1191,21),
        new(1052212,11040830,1191,22)]);
    talk=talk with {Hidden=[1052240],Visit=talk.Visit with {Cast=talk.Visit.Cast with {Created=[1047302]}},Prompt=prompt};
    using(var svc=Open())
    {
        Check(svc.TopicExchange(commit,key,tradeVisit,true).Accepted,"exchange retry");
        var again=Op();
        ledger=new(receipts.ToArray(),trade with {Id=again.Id});
        No(svc.TopicExchange(again,key,tradeVisit,true));
        host=new(key,3,null,null,null);
        No(svc.TopicTalk(Op(),key,talk,true));
        ledger=new(receipts.ToArray(),trade);
        No(svc.TopicTalk(Op(),key,talk));
        var v=talk.Visit;
        foreach(var bad in new[]{talk with {AL=1},talk with {Hidden=[]},talk with {Prompt=null},
            talk with {Visit=v with {Target=trade.Actor}},talk with {Visit=v with {Cast=v.Cast with {Bound=[]}}},
            talk with {Visit=v with {Cast=v.Cast with {Created=[]}}},talk with {Visit=v with {Cancelled=true}}})
            No(svc.TopicTalk(Op(),key,bad,true));
        var talked=svc.TopicTalk(Op(),key,talk,true);
        Check(talked.Entry?.Seq==4,"contact "+run+" "+talked.Reason);
        No(svc.TopicTalk(Op(),key,talk,true));
    }
    var active=new S.Active(key.Owner,key.Actor,key.Quest,key.Attempt,821+run);
    var t=new S.Ticket(active,4,1008,100,1242);
    var entry=new P.Entry(t,t,new(1191,11107555,2014476,854936,0,1900859),true,true,true,true,1242);
    var display=new P.Display(key.Owner,key.Actor,key.Attempt,key.Quest,4,prompt,true);
    var verdict=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",25,true,true,false);
    var lastActor=new E.Actor(t,311,13610,17996);
    var marks=Enumerable.Range(0,6).Select(i=>new E.Mark(t,87,i,40900+i,true)).ToArray();
    var evidence=new E.Evidence(marks,new(lastActor,lastActor,true),verdict);
    var other=lastActor with {RuntimeId=312};
    var changed=evidence with {Last=new(other,other,true)};
    S.Win win;
    using(var svc=Open())
    {
        host=new(key,4,t,null,null);
        Hold(svc.TopicWon(Op(),key,entry,display,evidence));
        Hold(svc.TopicWon(Op(),key,entry,display,null,true));
        Hold(svc.TopicWon(Op(),key,entry,display with {Seen=false},evidence,true));
        Hold(svc.TopicWon(Op(),key,entry with {Object=entry.Object with {Level=7934299}},display,evidence,true));
        Hold(svc.TopicWon(Op(),key,entry with {ActualZone=1191},display,evidence,true));
        foreach(var bad in new[]{evidence with {Marks=marks[..5]},evidence with {Marks=marks.Reverse().ToArray()},
            evidence with {Last=new(lastActor,other,true)},evidence with {Last=new(lastActor,lastActor,null)},
            evidence with {Verdict=verdict with {Won=false}},evidence with {Verdict=verdict with {Listener=11}},
            evidence with {Verdict=verdict with {Reported=t with {Session=active with {Instance=999}}}}})
            Hold(svc.TopicWon(Op(),key,entry,display,bad,true));
        for(int j=0;j<6;j++)
        {
            var failed=marks.ToArray();
            failed[j]=failed[j] with {Completed=false};
            Hold(svc.TopicWon(Op(),key,entry,display,evidence with {Marks=failed},true));
        }
        var ok=svc.TopicWon(Op(),key,entry,display,evidence,true);
        Check(ok.Entry?.Seq==5 && ok.Checkpoint!=null,"won "+ok.Reason);win=ok.Checkpoint!;wins++;
    }
    var arrival=new S.Arrival(active,5,33,1,5020000,1254,1,false,true,0);
    var back=new R.DirectBack(win,arrival,38,[3524],true);
    var leave=Op();
    using(var svc=Open())
    {
        host=new(key,5,t,win,null);
        Hold(svc.TopicBack(Op(),key,back,evidence));
        Hold(svc.TopicBack(Op(),key,back,changed,true));
        Hold(svc.TopicBack(Op(),key,back,null,true));
        foreach(var wrong in new[]{arrival with {Kind=2},arrival with {Territory=1242},arrival with {PriorFlag=true},
            arrival with {Source=1052240},arrival with {Dispatched=null},arrival with {Slot=6}})
            Hold(svc.TopicBack(Op(),key,back with {Arrival=wrong},evidence,true));
        foreach(var order in new int[][]{[],[3523],[3523,3524],[3524,3524]})
            Hold(svc.TopicBack(Op(),key,back with {Movies=order},evidence,true));
        Hold(svc.TopicBack(Op(),key,back with {MovieEnded=null},evidence,true));
        Check(svc.TopicBack(leave,key,back,evidence,true).Entry?.Seq==255,"return");
    }
    var npc=new R.SceneActor(1052213,11041018,1254,35);
    var report=Visit(npc,40,[new(1052214,11041020,1254,36),new(1052215,11041021,1254,37),
        new(1052216,11041022,1254,38),new(1052217,11041023,1254,39),new(1052218,11041024,1254,40)]).Visit;
    var proof=new T.Proof(t,255,35,1052213,1254,11041018,40,0,true,true,true,true,pick);
    var pay=Op();
    using(var svc=Open())
    {
        host=new(key,255,t,win,leave.Id);
        No(svc.TopicReport(Op(),key,back,leave.Id,evidence,report,proof));
        No(svc.TopicReport(Op(),key,back,leave.Id,changed,report,proof,true));
        No(svc.TopicReport(Op(),key,back,leave.Id,evidence,talk.Visit,proof,true));
        No(svc.TopicReport(Op(),key,back,"foreign",evidence,report,proof,true));
        No(svc.TopicReport(Op(),key,back,leave.Id,evidence,report with {Cast=report.Cast with {Bound=[]}},proof,true));
        foreach(var bad in new[]{proof with {RewardAccepted=false},proof with {Choice=-1},proof with {Choice=4},
            proof with {Completed=false},proof with {Npc=1052207},proof with {SeqZero=null},proof with {Slot=17}})
            No(svc.TopicReport(Op(),key,back,leave.Id,evidence,report,bad,true));
        var held=svc.GetInventorySnapshot(Op());
        Check(held.Gil==balance && !held.Slots.Any(i=>ids.Contains(i.ItemId)),"early payment");
        var ok=svc.TopicReport(pay,key,back,leave.Id,evidence,report,proof,true);
        Check(ok.Cleared && ok.Reward?.Gil==3261,"pay "+ok.Reason);
        paid++;
    }
    using(var svc=Open())
    {
        Check(svc.TopicReport(pay,key,back,leave.Id,evidence,report,proof,true).Accepted,"pay retry");
        No(svc.TopicReport(Op(),key,back,leave.Id,evidence,report,proof with {Choice=(pick+1)%4},true));
        var inv=svc.GetInventorySnapshot(Op());
        var earned=inv.Slots.Where(i=>ids.Contains(i.ItemId)).ToArray();
        Check(inv.Gil==balance+3261 && earned.Sum(i=>i.Quantity)==1 &&
              earned.All(i=>i.ItemId==ids[pick] && !i.Hq),"reward once");
        var post=Visit(new(1052217,11041023,1254,null),1,[new(1052213,11041018,1254,0),new(1052214,11041020,1254,1),
            new(1052215,11041021,1254,2),new(1052216,11041022,1254,3),new(1052218,11041024,1254,4)]);
        var v=post.Visit with {Key=next};
        var follow=new R.WalkOffer(post with {Visit=v},0,true,true,true);
        host=new(next,0,null,null,null);
        No(svc.TopicOffer(Op(),next,follow));
        No(svc.TopicOffer(Op(),next,follow with {Eligible=null},true));
        No(svc.TopicOffer(Op(),next,follow with {Accepted=null},true));
        foreach(var bad in new[]{v with {Target=npc},v with {Cast=v.Cast with {Bound=v.Cast.Bound[..3]}},
            v with {Key=key},v with {Target=v.Target with {Slot=39}},v with {Cancelled=true},v with {SeqZero=null}})
            No(svc.TopicOffer(Op(),next,follow with {Event=follow.Event with {Visit=bad}},true));
        var accepted=svc.TopicOffer(Op(),next,follow,true);
        Check(accepted.Entry?.Quest==70783 && accepted.Entry.Seq==1,"next "+accepted.Reason);
        following++;
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,following,grants,trades,wins,
    orders=orders.Select(order=>string.Join("",order)).ToArray(),picks=orders.Select((_,i)=>ids[i%4]).ToArray()}));
