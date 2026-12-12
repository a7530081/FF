using System.Text.Json;
using Reimagined.Runs;
using S=Reimagined.Runs.StoryDuty;
using P=Reimagined.Runs.PhysicalDuty;
using B=Reimagined.Runs.PairedAdmission;
using D=Reimagined.Runs.DutyContact;
using E=Reimagined.Runs.DutyObjective;
using M=Reimagined.Runs.ContactPrologue;

var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
var cases=JsonSerializer.Deserialize<Case[]>(File.ReadAllBytes("contacts.json"),new JsonSerializerOptions(JsonSerializerDefaults.Web))!;
var paths=new List<object>();
int checks=0,denied=0,serial=0,wins=0,returns=0,high=0;
Operation Op()=>new($"route-{++serial}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome ack){Check(!ack.Accepted && ack.Reward==null,"unexpected change");denied++;}
void Hold(S.Ack ack){Check(!ack.Accepted && ack.Entry==null,"unexpected battle");denied++;}
M.Person[] Actors(int a,int l,int slot)=>Enumerable.Range(0,6).Select(i=>new M.Person(a+i,l+i,1192,slot+i)).ToArray();
foreach(var c in cases)
foreach(int pick in c.Options.Length>0?Enumerable.Range(0,c.Options.Length):new[]{-1})
{
    int id=c.Quest;
    var seq=new List<int>();
    var s=new M.Session("offline","10",id,20);
    bool paired=id==70907;
    B.Snapshot? ledger=null;
    B.FirstLeg? previous=null;
    RunService Open()
    {
        var svc=new RunService(jobs,Path.GetFullPath($"complete-{id}-{pick}.json"));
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
    var offer=new M.Offer(s,new(c.Start,c.StartLevel,c.StartZone,null),0,1,true,true,true,
        id==67152?null:0,id==67152?null:0,id==67152?null:false,paired?Actors(1054570,11860610,0):[]);
    var follow=new RunService.Following(s.Owner,s.Actor,id,c.Next,c.Issuer,c.IssuerLevel,c.IssuerArea,true,true,true);
    long start;
    using(var svc=Open())
    {
        svc.CreateCharacter(Op(),"GLA");
        No(svc.ContactOffer(Op(),s,offer,true));
        svc.BeforeContactChain(Op(),c.Prior,c.LevelRequired);
        start=svc.GetInventorySnapshot(Op()).Gil;
        No(svc.ContactOffer(Op(),s,offer));
        No(svc.ContactOffer(Op(),s,offer with {Issuer=offer.Issuer with {Npc=c.Start+1}},true));
        No(svc.ContactOffer(Op(),s,offer with {Accepted=false},true));
        No(svc.ContactOffer(Op(),s,offer with {Session=s with {Attempt=19}},true));
        if(id!=67152)No(svc.ContactOffer(Op(),s,offer with {SeqZero=null},true));
        if(paired)No(svc.ContactOffer(Op(),s,offer with {Bindings=offer.Bindings.Reverse().ToArray()},true));
        var accepted=svc.ContactOffer(Op(),s,offer,true);
        Check(accepted.Accepted,$"accept {id} "+accepted.Reason);
        At(svc,1);
        No(svc.AcceptFollowingContact(Op(),follow,true));
    }
    using(var svc=Open())
    {
        void Advance(M.Step e,params M.Step[] bad)
        {
            No(svc.ContactPrologueStep(Op(),s,e));
            foreach(var v in bad.Concat(new[]{e with {Dispatched=null},e with {Succeeded=false},e with {Cancelled=true},
                     e with {Area=e.Area+1},e with {Slot=e.Slot+1},e with {Session=s with {Attempt=21}}}))
                No(svc.ContactPrologueStep(Op(),s,v,true));
            var action=Op();
            var ack=svc.ContactPrologueStep(action,s,e,true);
            Check(ack.Accepted && svc.ContactPrologueStep(action,s,e,true).Accepted,$"{id} step {e.Stage} "+ack.Reason);
            No(svc.ContactPrologueStep(Op(),s,e,true));
            At(svc,e.Stage+1);
        }
        if(id==67152)
        {
            var area=new M.Step(s,1,462,0,5020000,0,null,null,null,null,null,false,true,true,false,null,[],1);
            var range=new M.Step(s,2,462,2,5000000,5857247,6,20031,null,null,0,false,true,true,false,null,[]);
            Advance(area,range,area with {PlayerKind=2},area with {Level=5857232},area with {Flag=true});
            Advance(range,range with {Level=5857750},range with {Source=2005446},range with {AL=1},range with {Flag=null});
        }
        if(id==68025)
        {
            var gate=new M.Step(s,1,613,1,2007853,6913792,null,null,null,null,null,null,true,true,false,null,[]);
            Advance(gate,gate with {Level=6913924},gate with {Source=2008026},gate with {Scene=4,OpenContent=20004});
        }
        if(paired)
        {
            var talk=new M.Step(s,1,1192,6,1054576,11860618,8,102,1467,0,0,false,true,true,false,1054043,Actors(1054577,11860619,7));
            Advance(talk,talk with {Source=1054571},talk with {Bindings=offer.Bindings},talk with {LocalActor=1054577},
                talk with {OpenContent=20104},talk with {SeqZero=1},talk with {Image=1468});
        }
    }
    S.Active last=null!;
    S.Ticket ended=null!;
    foreach(var leg in c.Legs)
    {
        var a=new S.Active(s.Owner,s.Actor,id,s.Attempt,1000+leg.Cfc);
        var t=new S.Ticket(a,leg.Stage,leg.Cfc,leg.Content,leg.Zone);
        var e=new P.Entry(t,t,leg.Obj,true,true,true,true,leg.Zone);
        var display=leg.Expected==null?null:new P.Display(s.Owner,s.Actor,s.Attempt,id,leg.Stage,leg.Expected,true);
        var result=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",leg.Slot,true,true,false);
        var back=new S.Arrival(a,leg.Stage+1,leg.AreaSlot,1,5020000,leg.Area,1,false,true,leg.Zero?0:null);
        E.Evidence? proof=null;
        if(paired && leg.Stage==2)
        {
            var actor=new E.Actor(t,456,leg.Candidate![0],leg.Candidate[1]);
            proof=new(leg.Texts.Select((txt,i)=>new E.Mark(t,leg.Todo,i,txt,true)).ToArray(),new E.Last(actor,actor,true),result);
        }
        ledger=new B.Snapshot(s.Attempt,leg.Stage,t,previous,null);
        S.Win committed;
        using(var svc=Open())
        {
            Hold(svc.ContactBattleWon(Op(),s,a,leg.Stage,e,display,result,proof));
            Hold(svc.ContactBattleWon(Op(),s,a,leg.Stage,e with {Object=leg.Obj with {Level=leg.Obj.Level+1}},display,result,proof,true));
            Hold(svc.ContactBattleWon(Op(),s,a,leg.Stage,e,display,result with {Won=false},proof,true));
            Hold(svc.ContactBattleWon(Op(),s,a,leg.Stage,e,display,result with {Listener=leg.Slot+1},proof,true));
            Hold(svc.ContactBattleWon(Op(),s with {Attempt=19},a,leg.Stage,e,display,result,proof,true));
            if(display==null)
            {
                Check(id==68025,"unknown prompt");
                var other=new P.Display(s.Owner,s.Actor,s.Attempt,id,leg.Stage,new(4,"LogMessageContentOpen",20004,1),true);
                Hold(svc.ContactBattleWon(Op(),s,a,leg.Stage,e,other,result,proof,true));
            }
            else Hold(svc.ContactBattleWon(Op(),s,a,leg.Stage,e,display with {Seen=false},result,proof,true));
            if(proof!=null)Hold(svc.ContactBattleWon(Op(),s,a,leg.Stage,e,display,result,null,true));
            if(previous!=null)
            {
                ledger=ledger with {First=null};
                Hold(svc.ContactBattleWon(Op(),s,a,leg.Stage,e,display,result,null,true));
                ledger=ledger with {First=previous};
            }
            var op=Op();
            var won=svc.ContactBattleWon(op,s,a,leg.Stage,e,display,result,proof,true);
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
            Hold(Return(Op(),back with {Slot=paired && leg.Stage==4?21:leg.AreaSlot+1}));
            var op=Op();
            var arrived=Return(op,back);
            Check(arrived.Accepted,"return "+arrived.Reason);
            At(svc,leg.Stage+2);
            if(paired && leg.Stage==2)previous=new B.FirstLeg(committed,op.Id,back,arrived);
            returns++;
        }
        last=a;ended=t;
    }
    var contact=new D.Talk(ended,c.After,c.Npc,c.Level,c.Place,c.Contact,c.Scene,c.NeedsZero?0:null,0,false,true,true,true,false,null,c.Speaker,c.Guests);
    var claim=new RunService.ContactClaim(last,255,c.Receiver,c.Marker,c.ReceiverArea,c.EndSlot,c.EndScene,c.EndZero?0:null,true,true,true,true,pick);
    var contactOp=Op();
    var payment=Op();
    using(var svc=Open())
    {
        No(svc.StoryDutyTalk(Op(),last,contact with {Npc=c.Receiver},true));
        Check(svc.StoryDutyTalk(contactOp,last,contact,true).Accepted,"talk");
        At(svc,255);
    }
    using(var svc=Open())
    {
        No(svc.SettleContact(Op(),last,contactOp.Id,contact,claim with {Arrived=false},true));
        if(c.Place!=c.ReceiverArea)No(svc.SettleContact(Op(),last,contactOp.Id,contact,claim with {Area=c.Place},true));
        var settled=svc.SettleContact(payment,last,contactOp.Id,contact,claim,true);
        Check(settled.Cleared && settled.Reward?.Gil==c.Gil,$"turn-in {id} "+settled.Reason);
    }
    using(var svc=Open())
    {
        Check(svc.SettleContact(payment,last,contactOp.Id,contact,claim,true).Accepted,"paid retry");
        No(svc.SettleContact(Op(),last,contactOp.Id,contact,claim,true));
        var inv=svc.GetInventorySnapshot(Op());
        Check(inv.Gil-start==c.Gil && !svc.GetQuestSnapshot(Op()).Active.Any(),"balance");
        foreach(var opt in c.Options)
        {
            var chosen=opt.Slot==pick;
            Check(inv.Slots.Where(v=>v.ItemId==opt.ItemId).Sum(v=>v.Quantity)==(chosen?opt.Count:0),"item");
            if(chosen)
            {
                Check(inv.Slots.Any(v=>v.ItemId==opt.ItemId && v.Hq==opt.Hq),"hq");
                if(opt.Hq)high++;
            }
        }
        No(svc.AcceptFollowingContact(Op(),follow with {Accepted=false},true));
        var next=svc.AcceptFollowingContact(Op(),follow,true);
        Check(next.Accepted && next.Entry?.Seq==book.Find(c.Next)!.NextSeq(0),"following "+next.Reason);
        paths.Add(new{id,pick,stages=seq,gil=inv.Gil-start,following=c.Next});
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,wins,returns,high,paths}));
record Case(int Quest,int Prior,int LevelRequired,int Start,int StartLevel,int StartZone,Leg[] Legs,int After,
    int Npc,int Level,int Place,int Contact,int Scene,bool NeedsZero,int? Speaker,D.Guest[] Guests,
    int Receiver,int ReceiverArea,int Marker,int EndSlot,int EndScene,bool EndZero,long Gil,
    Option[] Options,int Next,int Issuer,int IssuerLevel,int IssuerArea);
record Option(int Slot,int ItemId,int Count,bool Hq);
record Leg(int Stage,int Cfc,int Content,int Zone,int Slot,int Area,int AreaSlot,bool Zero,P.Entrance Obj,
    P.Open? Expected,int[]? Candidate,int Todo,int[] Texts);
