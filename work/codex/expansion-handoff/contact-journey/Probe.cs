#nullable enable
using System.Text.Json;
using Reimagined.Runs;
using M=Reimagined.Runs.ContactPrologue;
using P=Reimagined.Runs.PhysicalDuty;
using B=Reimagined.Runs.PairedAdmission;
using E=Reimagined.Runs.DutyObjective;
using S=Reimagined.Runs.StoryDuty;
using D=Reimagined.Runs.DutyContact;
using R=Reimagined.Runs.RunService;
var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
var cases=JsonSerializer.Deserialize<Case[]>(File.ReadAllBytes("contacts.json"),new JsonSerializerOptions(JsonSerializerDefaults.Web))!;
int n=0,wins=0,returns=0,objectives=0,archiveHits=0,checks=0,paid=0,next=0,denied=0;
var paths=new List<object>();
Operation Op()=>new($"later-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void Hold(S.Ack ack){Check(!ack.Accepted && ack.Entry==null,"unexpected battle");denied++;}
void No(QuestOutcome reply){Check(!reply.Accepted && reply.Reward==null,"unexpected change "+reply.Op);denied++;}
foreach(var c in cases)
foreach(var key in c.Quest==69313?new int?[]{51,52}:new int?[]{null})
foreach(int pick in c.Options.Length>0?Enumerable.Range(0,c.Options.Length):new[]{-1})
{
    int id=c.Quest;
    bool late=id==70481;
    var seq=new List<int>();
    var s=new M.Session("offline","10",id,20);
    bool paired=late;
    B.Snapshot? ledger=null;
    B.FirstLeg? previous=null;
    RunService Open()
    {
        var svc=new RunService(jobs,Path.GetFullPath($"through-{id}-{key}-{pick}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachPairedAdmission((owner,actor,q)=>owner==s.Owner && actor==s.Actor && q==s.Quest?ledger:null);
        return svc;
    }
    void At(RunService svc,int stage)
    {
        var log=svc.GetQuestSnapshot(Op());
        Check(log.Active.Single().Seq==stage && log.Completed.SequenceEqual([c.Prior]),$"{id} at {stage}");
        seq.Add(stage);
    }
    long start;
    using(var svc=Open())
    {
        svc.CreateCharacter(Op(),"GLA");
        svc.BeforeContactChain(Op(),c.Prior,c.LevelRequired);
        start=svc.GetInventorySnapshot(Op()).Gil;
    }
    foreach(var item in c.Actions)
    using(var svc=Open())
    {
        bool initial=item.Stage==0;
        var w=new R.Prelude(s,item.Stage,item.Person,item.Scene,late?0:null,late||!initial?0:null,late||!initial?false:null,
            true,true,true,false,initial?0:null,initial?true:null,item.Movie,item.Prompt,item.People);
        No(svc.StartJourney(Op(),s,w));
        foreach(var v in new[]{w with {Scene=item.Scene+1},w with {Done=false},w with {Cancelled=true},
            w with {Arrived=null},w with {Dispatched=false},w with {Npc=item.Person with {Slot=999}},
            w with {Npc=item.Person with {Level=item.Person.Level+1}},w with {Session=s with {Attempt=3}},
            w with {Npc=item.Person with {Npc=late?1048145:1033831}},w with {AL=1},w with {Flag=true}})
            No(svc.StartJourney(Op(),s,v,true));
        if(initial)No(svc.StartJourney(Op(),s,w with {Offered=false},true));
        if(late)
        {
            No(svc.StartJourney(Op(),s,w with {SeqZero=1},true));
            No(svc.StartJourney(Op(),s,w with {Cast=item.People.Reverse().ToArray()},true));
        }
        if(item.Movie!=null)No(svc.StartJourney(Op(),s,w with {Movie=null},true));
        if(item.Prompt!=null)No(svc.StartJourney(Op(),s,w with {Open=null},true));
        var request=Op();
        var ack=svc.StartJourney(request,s,w,true);
        Check(ack.Accepted && svc.StartJourney(request,s,w,true).Accepted,$"start {id}/{item.Stage} "+ack.Reason);
        No(svc.StartJourney(Op(),s,w,true));
        At(svc,item.Stage+1);
    }
    S.Active last=null!;
    S.Ticket ended=null!;
    foreach(var leg in c.Legs)
    {
        var a=new S.Active(s.Owner,s.Actor,id,s.Attempt,1000+leg.Cfc);
        var t=new S.Ticket(a,leg.Stage,leg.Cfc,leg.Content,leg.Zone);
        var door=new P.Entry(t,t,leg.Obj,true,true,true,true,leg.Zone);
        var display=leg.Expected==null?null:new P.Display(s.Owner,s.Actor,s.Attempt,id,leg.Stage,leg.Expected,true);
        var result=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",leg.Slot,true,true,false);
        var back=new S.Arrival(a,leg.Stage+1,leg.AreaSlot,1,5020000,leg.Area,1,false,true,leg.Zero?0:null);
        E.Evidence? proof=null;
        int[] movies=paired && leg.Stage==4?[3375,3376,3377]:[];
        if(leg.Candidate!=null)
        {
            var actor=new E.Actor(t,456,leg.Candidate![0],leg.Candidate[1]);
            objectives++;
            proof=new(leg.Texts.Select((txt,i)=>new E.Mark(t,leg.Todo,i,txt,true)).ToArray(),new E.Last(actor,actor,true),result);
        }
        ledger=new B.Snapshot(s.Attempt,leg.Stage,t,previous,null);
        S.Win committed;
        using(var svc=Open())
        {
            Hold(svc.JourneyVictory(Op(),s,a,leg.Stage,door,display,result,proof,movies));
            Hold(svc.JourneyVictory(Op(),s,a,leg.Stage,door with {Object=leg.Obj with {Level=leg.Obj.Level+1}},display,result,proof,movies,true));
            Hold(svc.JourneyVictory(Op(),s,a,leg.Stage,door,display,result with {Won=false},proof,movies,true));
            Hold(svc.JourneyVictory(Op(),s,a,leg.Stage,door,display,result with {Listener=leg.Slot+1},proof,movies,true));
            Hold(svc.JourneyVictory(Op(),s with {Attempt=19},a,leg.Stage,door,display,result,proof,movies,true));
            Hold(svc.JourneyVictory(Op(),s,a,leg.Stage,door,display! with {Seen=false},result,proof,movies,true));
            if(proof!=null)
            {
                Hold(svc.JourneyVictory(Op(),s,a,leg.Stage,door,display,result,null,movies,true));
                Hold(svc.JourneyVictory(Op(),s,a,leg.Stage,door,display,result,
                    proof with {Last=proof.Last with {DeathConfirmed=false}},movies,true));
            }
            if(movies.Length>0)
                Hold(svc.JourneyVictory(Op(),s,a,leg.Stage,door,display,result,null,movies.Reverse().ToArray(),true));
            if(previous!=null)
            {
                ledger=ledger with {First=null};
                Hold(svc.JourneyVictory(Op(),s,a,leg.Stage,door,display,result,null,movies,true));
                ledger=ledger with {First=previous};
            }
            var op=Op();
            var won=svc.JourneyVictory(op,s,a,leg.Stage,door,display,result,proof,movies,true);
            Check(won.Accepted && won.Checkpoint!=null,$"battle {id}/{leg.Stage} "+won.Reason);
            committed=won.Checkpoint!;
            wins++;
            At(svc,leg.Stage+1);
        }
        ledger=ledger with {Stage=leg.Stage+1,Pending=committed};
        using(var svc=Open())
        {
            S.Ack Return(Operation op,S.Arrival z)=>paired?svc.PairedDutyReturned(op,a,committed,z,true):
                svc.StoryDutyReturned(op,a,committed,z,true);
            Hold(Return(Op(),back with {Territory=leg.Zone}));
            Hold(Return(Op(),back with {Slot=paired && leg.Stage==4?17:leg.AreaSlot+1}));
            var op=Op();
            var arrived=Return(op,back);
            Check(arrived.Accepted,"return "+arrived.Reason);
            At(svc,leg.Stage+2);
            if(paired && leg.Stage==2)previous=new B.FirstLeg(committed,op.Id,back,arrived);
            returns++;
        }
        last=a;ended=t;
    }
    var current=last;
    var first=new D.Talk(ended,c.After,c.Npc,c.Level,c.Place,c.Contact,c.Scene,c.NeedsZero?0:null,0,false,true,true,true,false,null,c.Speaker,c.Guests);
    var e=new R.LaterEvent(current,c.Following,c.Second,c.SecondScene,late?0:null,0,false,true,true,false,true,c.Movie,c.Created,c.Cast);
    var r=new R.LaterReport(current,255,c.End,c.EndScene,late?0:null,true,true,true,true,pick,c.EndCast);
    var f=new R.NewOffer(current.Owner,current.Actor,id,id+1,c.End with {Slot=null},true,true,true,true,0,1,0,0,false,key,late?1047302:null,c.NextCast);
    var contact=Op();
    var second=Op();
    var pay=Op();
    QuestOutcome observed;
    using(var svc=Open())
    {
        No(svc.OfferAfterSecond(Op(),f,true));
        No(svc.SecondContact(Op(),current,contact.Id,first,e,true));
        var proof=svc.StoryDutyTalk(contact,current,first,true);
        Check(proof.Accepted && proof.Entry?.Seq==c.Following,"first");
        At(svc,c.Following);
    }
    using(var svc=Open())
    {
        No(svc.SecondContact(Op(),current,contact.Id,first,e));
        No(svc.SecondContact(Op(),current,"missing",first,e,true));
        No(svc.SecondContact(Op(),current,contact.Id,first with {Scene=c.SecondScene},e,true));
        No(svc.SecondReport(Op(),current,contact.Id,first,second.Id,e,r,true));
        foreach(var bad in new[]{e with {Session=current with {Attempt=82}},e with {Stage=c.After},e with {AL=1},e with {Flag=true},
            e with {Target=c.Second with {Npc=late?1051089:1034132}},e with {Target=c.Second with {Slot=late?41:37}},
            e with {Target=c.Second with {Zone=c.End.Zone}},e with {Target=c.Second with {Level=c.Level}},
            e with {Dispatched=null},e with {Completed=false},e with {Cancelled=true},e with {TargetConfirmed=false},
            e with {Scene=late?42:40},e with {Movie=late?3377:null},e with {Created=late?null:1034132}})
            No(svc.SecondContact(Op(),current,contact.Id,first,bad,true));
        if(late)
            foreach(var bad in new[]{e with {SeqZero=null},e with {SeqZero=7},e with {Scene=43},e with {Scene=44},
                e with {Cast=c.Cast.Reverse().ToArray()},e with {Cast=c.Cast.Skip(1).ToArray()}})
                No(svc.SecondContact(Op(),current,contact.Id,first,bad,true));
        else No(svc.SecondContact(Op(),current,contact.Id,first,e with {Target=new(1033853,8370898,813,36)},true));
        Check(svc.GetQuestSnapshot(Op()).Active.Single().Seq==c.Following,"held");
        var reply=observed=svc.SecondContact(second,current,contact.Id,first,e,true);
        Check(reply.Accepted && reply.Entry?.Seq==255,$"second {id} "+reply.Reason);
    }
    using(var svc=Open())
    {
        At(svc,255);
        Check(svc.SecondContact(second,current,contact.Id,first,e,true).Accepted,"retry second");
        No(svc.SecondContact(Op(),current,contact.Id,first,e,true));
        No(svc.SecondReport(Op(),current,contact.Id,first,second.Id,e,r));
        No(svc.SecondReport(Op(),current,contact.Id,first,"absent",e,r,true));
        No(svc.SecondReport(Op(),current,contact.Id,first,contact.Id,e,r,true));
        No(svc.SecondReport(Op(),current,"other",first,second.Id,e,r,true));
        No(svc.SecondReport(Op(),current,contact.Id,first with {Level=c.Second.Level},second.Id,e,r,true));
        foreach(var v in new[]{r with {Session=current with {Instance=99}},r with {Stage=c.Following},r with {Target=c.Second},
            r with {Target=c.End with {Slot=0}},r with {Target=c.End with {Zone=c.Place}},r with {Scene=c.SecondScene},
            r with {Arrived=false},r with {Dispatched=null},r with {RewardAccepted=false},r with {Completed=null},
            r with {Choice=c.Options.Length}})
            No(svc.SecondReport(Op(),current,contact.Id,first,second.Id,e,v,true));
        if(late)
            foreach(var v in new[]{r with {SeqZero=null},r with {SeqZero=255},r with {Cast=c.NextCast},r with {Choice=-1}})
                No(svc.SecondReport(Op(),current,contact.Id,first,second.Id,e,v,true));
        No(svc.OfferAfterSecond(Op(),f,true));
        Check(svc.GetQuestSnapshot(Op()).Active.Single().Seq==255 && svc.GetInventorySnapshot(Op()).Gil==start,"no credit");
        // Force the eight-receipt window to roll over before trying the attached history.
        for(int i=0;i<10;i++)svc.GetQuestSnapshot(Op());
        No(svc.SecondReport(Op(),current,contact.Id,first,second.Id,e,r,true));
        var opts=new JsonSerializerOptions{PropertyNamingPolicy=JsonNamingPolicy.CamelCase,WriteIndented=true};
        var request=new {kind="second-contact",second.CharacterId,a=current,firstId=contact.Id,first,e};
        var hash=Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(JsonSerializer.SerializeToUtf8Bytes(request,opts)));
        var json=JsonSerializer.Serialize(observed,opts);
        int hits=archiveHits;
        svc.AttachAfterContactHistory((owner,actor,k,digest)=>
        {
            if(owner!=second.OwnerId || actor!=second.CharacterId || k!=second.Id || digest!=hash)return null;
            archiveHits++;
            return json;
        });
        No(svc.SecondReport(Op(),current,"other",first,second.Id,e,r,true));
        No(svc.SecondReport(Op(),current,contact.Id,first,second.Id+"-other",e,r,true));
        No(svc.SecondReport(Op(),current,contact.Id,first with {Slot=0},second.Id,e,r,true));
        Check(archiveHits==hits,"wrong archive lookup");
        var ack=svc.SecondReport(pay,current,contact.Id,first,second.Id,e,r,true);
        Check(ack.Accepted && ack.Cleared && ack.Reward?.Gil==c.Gil,$"complete {id} "+ack.Reason);
        Check(archiveHits==hits+1,"archive match");
        paid++;
    }
    using(var svc=Open())
    {
        Check(svc.SecondReport(pay,current,contact.Id,first,second.Id,e,r,true).Accepted,"payment retry");
        No(svc.SecondReport(Op(),current,contact.Id,first,second.Id,e,r,true));
        var state=svc.GetQuestSnapshot(Op());
        var snap=svc.GetInventorySnapshot(Op());
        Check(snap.Gil-start==c.Gil && state.Completed.Order().SequenceEqual([c.Prior,id]) && !state.Active.Any(),"saved once");
        for(int i=0;i<c.Options.Length;i++)
        {
            var v=c.Options[i];
            var lines=snap.Slots.Where(s=>s.ItemId==v.Item);
            Check(lines.Sum(s=>s.Quantity)==(i==pick?v.Count:0) && lines.All(s=>s.Hq==v.Hq),"items");
        }
        No(svc.OfferAfterSecond(Op(),f));
        foreach(var bad in new[]{f with {Issuer=c.End},f with {OfferScene=1},f with {Arrived=false},f with {Accepted=false},
            f with {Offered=false},f with {Dispatched=false},f with {MenuKey=late?51:null},f with {SeqZero=null},
            f with {AL=1},f with {Flag=null},f with {Actor="11"},f with {Created=late?null:1047302}})
            No(svc.OfferAfterSecond(Op(),bad,true));
        if(late)No(svc.OfferAfterSecond(Op(),f with {Cast=c.EndCast},true));
        var follow=svc.OfferAfterSecond(Op(),f,true);
        Check(follow.Accepted && follow.Entry?.Seq==1,$"next {id} "+follow.Reason);
        next++;
        paths.Add(new{id,pick,key,stages=seq,gil=snap.Gil-start,option=pick>=0?c.Options[pick]:null,following=id+1});
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,paid,next,denied,wins,returns,objectives,archiveHits,paths}));
record Case(int Quest,int Prior,int LevelRequired,ActionRow[] Actions,Leg[] Legs,int Stage,int Content,int Zone,int Cfc,int Slot,int Area,int AreaSlot,bool Zero,int After,
    int Npc,int Level,int Place,int Contact,int Scene,bool NeedsZero,int? Speaker,D.Guest[] Guests,int Following,
    R.PersonAt Second,int SecondScene,int? Movie,int? Created,R.PersonAt[] Cast,R.PersonAt End,int EndScene,
    R.PersonAt[] EndCast,R.PersonAt[] NextCast,Option[] Options,long Gil);
record Option(int Item,int Count,bool Hq);
record ActionRow(int Stage,R.PersonAt Person,int Scene,int? Movie,P.Open? Prompt,R.PersonAt[] People);
record Leg(int Stage,int Cfc,int Content,int Zone,int Slot,int Area,int AreaSlot,bool Zero,P.Entrance Obj,
    P.Open? Expected,int[]? Candidate,int Todo,int[] Texts);
