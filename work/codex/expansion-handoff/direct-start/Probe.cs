#nullable enable
using Reimagined.Runs;
using R=Reimagined.Runs.RunService;
using S=Reimagined.Runs.StoryDuty;
using E=Reimagined.Runs.DutyObjective;
using T=Reimagined.Runs.DutyTurnIn;
using P=Reimagined.Runs.PhysicalDuty;
using System.Text.Json;
using System.Security.Cryptography;

var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
var data=JsonSerializer.Deserialize<Case[]>(File.ReadAllBytes("direct.json"),new JsonSerializerOptions(JsonSerializerDefaults.Web))!;
var opts=new JsonSerializerOptions {PropertyNamingPolicy=JsonNamingPolicy.CamelCase,WriteIndented=true};
int n=0,checks=0,denied=0,paid=0,following=0,targets=0,archive=0;
Operation Op()=>new($"dt-start-{++n}","offline","10");
void Check(bool ok,string what){if(!ok)throw new InvalidDataException(what);checks++;}
void No(QuestOutcome q){Check(!q.Accepted && q.Reward==null,"unexpected change "+q.Op);denied++;}
void Hold(S.Ack a){Check(!a.Accepted && a.Entry==null && a.Checkpoint==null,"unexpected battle");denied++;}
var paths=new List<object>();
foreach(var c in data)
foreach(int pick in c.Options.Length==0?new[]{-1}:Enumerable.Range(0,c.Options.Length))
{
    var k=new R.RouteKey("offline","10",c.Quest,31);
    var next=k with {Quest=c.Following,Attempt=32};
    var active=new S.Active(k.Owner,k.Actor,k.Quest,k.Attempt,501);
    var t=new S.Ticket(active,1,c.Cfc,c.Content,c.Zone);
    R.RouteLedger? ledger=null;
    R Open(bool host=true)
    {
        var svc=new R(jobs,Path.GetFullPath($"route-1-{c.Quest}-{pick}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        if(host)svc.AttachRouteLedger((o,u,q)=>o==k.Owner && u==k.Actor && q==ledger?.Key.Quest?ledger:null);
        return svc;
    }
    R.OpeningVisit Offer(int i)
    {
        var v=c.Visits[i];
        return new(new(i==0?k:next,v.Issuer,new(v.Scene,v.Bound,v.Created,v.Movies),0,true,true,true,false),
                  0,false,0,true,true,i==0?c.Prompt:null);
    }
    void Accept(R svc,R.RouteKey route,R.OpeningVisit first)
    {
        var v=first.Visit;
        var a=v.Cast;
        No(svc.TakeDirect(Op(),route,first));
        foreach(var bad in new[]{v with {Key=route with {Attempt=20}},v with {Target=v.Target with {Level=v.Target.Level+1}},
            v with {Target=v.Target with {Slot=0}},v with {Target=v.Target with {Npc=v.Target.Npc+1}},
            v with {Target=v.Target with {Area=c.Zone}},v with {Arrived=false},v with {Dispatched=null},
            v with {Finished=false},v with {Cancelled=true},v with {SeqZero=null},v with {Cast=a with {Scene=0}},
            v with {Cast=a with {Bound=[v.Target]}},v with {Cast=a with {Created=[0]}},v with {Cast=a with {Movies=[1]}}})
            No(svc.TakeDirect(Op(),route,first with {Visit=bad},true));
        if(a.Bound.Length>0)
            No(svc.TakeDirect(Op(),route,first with {Visit=v with {Cast=a with {Bound=a.Bound.Reverse().ToArray()}}},true));
        foreach(var bad in new[]{first with {AL=1},first with {Flag=true},first with {Offered=false},
            first with {OfferScene=1},first with {Accepted=null},first with {Prompt=first.Prompt==null?c.Prompt:null}})
            No(svc.TakeDirect(Op(),route,bad,true));
        var take=Op();
        var reply=svc.TakeDirect(take,route,first,true);
        Check(reply.Accepted && reply.Entry?.Seq==1,"accept "+route.Quest+" "+reply.Reason);
        Check(svc.TakeDirect(take,route,first,true).Accepted,"retry offer");
        No(svc.TakeDirect(Op(),route,first,true));
    }
    long before;
    using(var svc=Open())
    {
        svc.CreateCharacter(Op(),"GLA");
        ledger=new(k,0,null,null,null);
        No(svc.TakeDirect(Op(),k,Offer(0),true));
        svc.BeforeContactChain(Op(),c.Prior,c.Minimum);
        before=svc.GetInventorySnapshot(Op()).Gil;
        ledger=new(next,0,null,null,null);
        No(svc.TakeDirect(Op(),next,Offer(1),true));
        ledger=new(k,0,null,null,null);
    }
    using(var svc=Open(false))No(svc.TakeDirect(Op(),k,Offer(0),true));
    using(var svc=Open())Accept(svc,k,Offer(0));
    var entry=new P.Entry(t,t,c.Door,true,true,true,true,c.Zone);
    var show=new P.Display(k.Owner,k.Actor,k.Attempt,c.Quest,1,c.Prompt,true);
    var verdict=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",c.Slot,true,true,false);
    var actor=new E.Actor(t,701,c.Candidate[0],c.Candidate[1]);
    var obj=new E.Evidence(c.Texts.Select((text,i)=>new E.Mark(t,c.Goal,i,text,true)).ToArray(),new(actor,actor,true),verdict);
    var victory=Op();
    S.Win checkpoint;
    using(var svc=Open())
    {
        Hold(svc.DirectWon(Op(),k,entry,show,obj,true));
        ledger=new(k,1,t,null,null);
        Hold(svc.DirectWon(Op(),k,entry,show,obj));
        Hold(svc.DirectWon(Op(),k with {Attempt=30},entry,show,obj,true));
        Hold(svc.DirectWon(Op(),k,entry with {Object=c.Door with {Zone=c.Zone}},show,obj,true));
        Hold(svc.DirectWon(Op(),k,entry with {Interacted=false},show,obj,true));
        Hold(svc.DirectWon(Op(),k,entry,show with {Seen=false},obj,true));
        Hold(svc.DirectWon(Op(),k,entry,show with {Message=c.Prompt with {Scene=0}},obj,true));
        foreach(var bad in new[]{obj with {Verdict=verdict with {Won=false}},
            obj with {Verdict=verdict with {Listener=c.AreaSlot}},obj with {Last=obj.Last with {DeathConfirmed=false}},
            obj with {Last=obj.Last with {Defeated=actor with {RuntimeId=702}}},obj with {Marks=obj.Marks[1..]},
            obj with {Marks=obj.Marks.Reverse().ToArray()}})
            Hold(svc.DirectWon(Op(),k,entry,show,bad,true));
        for(int i=0;i<c.Texts.Length;i++)
        {
            var v=obj.Marks.ToArray();
            v[i]=v[i] with {Completed=false};
            Hold(svc.DirectWon(Op(),k,entry,show,obj with {Marks=v},true));targets++;
        }
        var win=svc.DirectWon(victory,k,entry,show,obj,true);
        Check(win.Accepted && win.Entry?.Seq==2 && win.Checkpoint!=null,"victory "+win.Reason);
        checkpoint=win.Checkpoint!;
    }
    var arrival=new S.Arrival(active,2,c.AreaSlot,1,5020000,c.Area,1,false,true,0);
    var back=new R.DirectBack(checkpoint,arrival,c.Before,[c.Movie],true);
    var leave=Op();
    S.Ack confirmed;
    using(var svc=Open())
    {
        Hold(svc.DirectReturned(Op(),k,back,true));
        ledger=new(k,2,t,checkpoint,null);
        Hold(svc.DirectReturned(Op(),k,back));
        foreach(var bad in new[]{back with {BeforeScene=c.Scene},back with {Movies=[]},back with {MovieEnded=null},
            back with {Victory=checkpoint with {ReceiptId="other"}},back with {Arrival=arrival with {Kind=2}},
            back with {Arrival=arrival with {Territory=c.Zone}},back with {Arrival=arrival with {SeqZero=2}}})
            Hold(svc.DirectReturned(Op(),k,bad,true));
        confirmed=svc.DirectReturned(leave,k,back,true);
        Check(confirmed.Accepted && confirmed.Entry?.Seq==255,"back "+confirmed.Reason);
    }
    var proof=new T.Proof(t,255,c.ReceiverSlot,c.Npc,c.ReceiverArea,c.Level,c.Scene,0,true,true,true,true,pick);
    var visit=new R.SceneVisit(k,new(c.Npc,c.Level,c.ReceiverArea,c.ReceiverSlot),new(c.Scene,[],[],[]),0,true,true,true,false);
    var pay=Op();
    using(var svc=Open())
    {
        No(svc.DeliverDirect(Op(),k,back,leave.Id,visit,proof,true));
        ledger=new(k,255,t,checkpoint,leave.Id);
        No(svc.DeliverDirect(Op(),k,back,leave.Id,visit,proof));
        No(svc.DeliverDirect(Op(),k,back,"other",visit,proof,true));
        No(svc.DeliverDirect(Op(),k,back with {Arrival=arrival with {SeqZero=3}},leave.Id,visit,proof,true));
        foreach(var v in new[]{visit with {Arrived=false},visit with {Cancelled=true},visit with {Finished=false},
            visit with {Target=c.Visits[1].Issuer},visit with {SeqZero=null},visit with {Target=visit.Target with {Area=c.Zone}}})
            No(svc.DeliverDirect(Op(),k,back,leave.Id,v,proof,true));
        foreach(var bad in new[]{proof with {Choice=c.Options.Length},proof with {Scene=c.Before},proof with {Completed=false},
            proof with {RewardAccepted=false},proof with {Last=t with {Session=active with {Instance=510}}}})
            No(svc.DeliverDirect(Op(),k,back,leave.Id,visit,bad,true));
        Check(svc.GetInventorySnapshot(Op()).Gil==before && svc.GetQuestSnapshot(Op()).Active.Single().Seq==255,"premature");
        if(pick==3)
        {
            for(int j=0;j<10;j++)svc.GetQuestSnapshot(Op());
            No(svc.DeliverDirect(Op(),k,back,leave.Id,visit,proof,true));
            var request=new {kind="story-duty",leave.CharacterId,active,result=(S.Result?)null,checkpoint,arrival,returning=true};
            var digest=Convert.ToHexString(SHA256.HashData(JsonSerializer.SerializeToUtf8Bytes(request,opts)));
            svc.AttachAfterContactHistory((owner,u,id,hash)=>
            {
                if(owner!=k.Owner || u!=k.Actor || id!=leave.Id || hash!=digest)return null;
                archive++;
                return JsonSerializer.Serialize(confirmed,opts);
            });
            No(svc.DeliverDirect(Op(),k,back with {Arrival=arrival with {SeqZero=3}},leave.Id,visit,proof,true));
        }
        var ack=svc.DeliverDirect(pay,k,back,leave.Id,visit,proof,true);
        Check(ack.Accepted && ack.Cleared && ack.Reward?.Gil==c.Gil,"pay "+ack.Reason);paid++;
    }
    using(var svc=Open())
    {
        Check(svc.DeliverDirect(pay,k,back,leave.Id,visit,proof,true).Accepted,"claim retry");
        No(svc.DeliverDirect(Op(),k,back,leave.Id,visit,proof,true));
        var inventory=svc.GetInventorySnapshot(Op());
        var done=svc.GetQuestSnapshot(Op());
        Check(inventory.Gil-before==c.Gil && done.Completed.Order().SequenceEqual([c.Prior,c.Quest]) && !done.Active.Any(),"once");
        Check(!svc.ListCharacters("offline").Single().AttunedAetherCurrentIds.Any(),"no field current");
        for(int i=0;i<c.Options.Length;i++)
        {
            var option=c.Options[i];
            var got=inventory.Slots.Where(s=>s.ItemId==option.Item);
            Check(got.Sum(s=>s.Quantity)==(pick==i?option.Count:0) && got.All(s=>s.Hq==option.Hq),"choice");
        }
        ledger=new(next,0,null,null,null);
        Accept(svc,next,Offer(1));
        following++;
    }
    paths.Add(new{id=c.Quest,pick,stages=new[]{1,2,255},c.Cfc,c.Area,c.Gil,following=c.Following});
}
Check(archive==1,"archive");
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,following,targets,archive,paths}));
record Visit(R.SceneActor Issuer,int Scene,R.SceneActor[] Bound,int[] Created,int[] Movies);
record Option(int Item,int Count,bool Hq);
record Case(int Quest,int Prior,int Minimum,int Following,Visit[] Visits,P.Entrance Door,P.Open Prompt,
            int Cfc,int Content,int Zone,int Slot,int Area,int AreaSlot,int Npc,int Level,int ReceiverArea,
            int ReceiverSlot,int Scene,int Before,int Movie,int Goal,int[] Texts,int[] Candidate,int Gil,Option[] Options);
