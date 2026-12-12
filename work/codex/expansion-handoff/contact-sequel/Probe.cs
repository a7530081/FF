using System.Text.Json;
using Reimagined.Runs;
using S=Reimagined.Runs.StoryDuty;
using D=Reimagined.Runs.DutyContact;
using R=Reimagined.Runs.RunService;
var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
var cases=JsonSerializer.Deserialize<Case[]>(File.ReadAllBytes("contacts.json"),new JsonSerializerOptions(JsonSerializerDefaults.Web))!;
int n=0,checks=0,paid=0,next=0,denied=0;
var paths=new List<object>();
Operation Op()=>new($"later-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome reply){Check(!reply.Accepted && reply.Reward==null,"unexpected change "+reply.Op);denied++;}
foreach(var c in cases)
foreach(var key in c.Quest==69313?new int?[]{51,52}:new int?[]{null})
foreach(int pick in c.Options.Length>0?Enumerable.Range(0,c.Options.Length):new[]{-1})
{
    int id=c.Quest;
    bool late=id==70481;
    var a=new S.Active("offline","10",id,81,100+c.Cfc);
    var t=new S.Ticket(a,c.Stage,c.Cfc,c.Content,c.Zone);
    var verdict=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",c.Slot,true,true,false);
    var back=new S.Arrival(a,c.Stage+1,c.AreaSlot,1,5020000,c.Area,1,false,true,c.Zero?0:null);
    var first=new D.Talk(t,c.After,c.Npc,c.Level,c.Place,c.Contact,c.Scene,c.NeedsZero?0:null,0,false,true,true,true,false,null,c.Speaker,c.Guests);
    var e=new R.LaterEvent(a,c.Following,c.Second,c.SecondScene,late?0:null,0,false,true,true,false,true,c.Movie,c.Created,c.Cast);
    var r=new R.LaterReport(a,255,c.End,c.EndScene,late?0:null,true,true,true,true,pick,c.EndCast);
    var f=new R.NewOffer(a.Owner,a.Actor,id,id+1,c.End with {Slot=null},true,true,true,true,0,1,0,0,false,key,late?1047302:null,c.NextCast);
    R Open()
    {
        var svc=new R(jobs,Path.GetFullPath($"new-{id}-{key}-{pick}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        return svc;
    }
    var contact=Op();
    var second=Op();
    var pay=Op();
    long start;
    using(var svc=Open())
    {
        svc.CreateCharacter(Op(),"GLA");
        svc.TestReport(Op(),id,c.Stage);
        start=svc.GetInventorySnapshot(Op()).Gil;
        No(svc.OfferAfterSecond(Op(),f,true));
        var win=svc.StoryDutyWon(Op(),a,verdict,true);
        Check(win.Accepted && svc.StoryDutyReturned(Op(),a,win.Checkpoint,back,true).Entry?.Seq==c.After,"return");
        No(svc.SecondContact(Op(),a,contact.Id,first,e,true));
        var proof=svc.StoryDutyTalk(contact,a,first,true);
        Check(proof.Accepted && proof.Entry?.Seq==c.Following,"first");
    }
    using(var svc=Open())
    {
        No(svc.SecondContact(Op(),a,contact.Id,first,e));
        No(svc.SecondContact(Op(),a,"missing",first,e,true));
        No(svc.SecondContact(Op(),a,contact.Id,first with {Scene=c.SecondScene},e,true));
        No(svc.SecondReport(Op(),a,contact.Id,first,second.Id,e,r,true));
        foreach(var bad in new[]{e with {Session=a with {Attempt=82}},e with {Stage=c.After},e with {AL=1},e with {Flag=true},
            e with {Target=c.Second with {Npc=late?1051089:1034132}},e with {Target=c.Second with {Slot=late?41:37}},
            e with {Target=c.Second with {Zone=c.End.Zone}},e with {Target=c.Second with {Level=c.Level}},
            e with {Dispatched=null},e with {Completed=false},e with {Cancelled=true},e with {TargetConfirmed=false},
            e with {Scene=late?42:40},e with {Movie=late?3377:null},e with {Created=late?null:1034132}})
            No(svc.SecondContact(Op(),a,contact.Id,first,bad,true));
        if(late)
            foreach(var bad in new[]{e with {SeqZero=null},e with {SeqZero=7},e with {Scene=43},e with {Scene=44},
                e with {Cast=c.Cast.Reverse().ToArray()},e with {Cast=c.Cast.Skip(1).ToArray()}})
                No(svc.SecondContact(Op(),a,contact.Id,first,bad,true));
        else No(svc.SecondContact(Op(),a,contact.Id,first,e with {Target=new(1033853,8370898,813,36)},true));
        Check(svc.GetQuestSnapshot(Op()).Active.Single().Seq==c.Following,"held");
        var reply=svc.SecondContact(second,a,contact.Id,first,e,true);
        Check(reply.Accepted && reply.Entry?.Seq==255,$"second {id} "+reply.Reason);
    }
    using(var svc=Open())
    {
        Check(svc.SecondContact(second,a,contact.Id,first,e,true).Accepted,"retry second");
        No(svc.SecondContact(Op(),a,contact.Id,first,e,true));
        No(svc.SecondReport(Op(),a,contact.Id,first,second.Id,e,r));
        No(svc.SecondReport(Op(),a,contact.Id,first,"absent",e,r,true));
        No(svc.SecondReport(Op(),a,contact.Id,first,contact.Id,e,r,true));
        No(svc.SecondReport(Op(),a,"other",first,second.Id,e,r,true));
        No(svc.SecondReport(Op(),a,contact.Id,first with {Level=c.Second.Level},second.Id,e,r,true));
        foreach(var v in new[]{r with {Session=a with {Instance=99}},r with {Stage=c.Following},r with {Target=c.Second},
            r with {Target=c.End with {Slot=0}},r with {Target=c.End with {Zone=c.Place}},r with {Scene=c.SecondScene},
            r with {Arrived=false},r with {Dispatched=null},r with {RewardAccepted=false},r with {Completed=null},
            r with {Choice=c.Options.Length}})
            No(svc.SecondReport(Op(),a,contact.Id,first,second.Id,e,v,true));
        if(late)
            foreach(var v in new[]{r with {SeqZero=null},r with {SeqZero=255},r with {Cast=c.NextCast},r with {Choice=-1}})
                No(svc.SecondReport(Op(),a,contact.Id,first,second.Id,e,v,true));
        No(svc.OfferAfterSecond(Op(),f,true));
        Check(svc.GetQuestSnapshot(Op()).Active.Single().Seq==255 && svc.GetInventorySnapshot(Op()).Gil==start,"no credit");
        var ack=svc.SecondReport(pay,a,contact.Id,first,second.Id,e,r,true);
        Check(ack.Accepted && ack.Cleared && ack.Reward?.Gil==c.Gil,$"complete {id} "+ack.Reason);
        paid++;
    }
    using(var svc=Open())
    {
        Check(svc.SecondReport(pay,a,contact.Id,first,second.Id,e,r,true).Accepted,"payment retry");
        No(svc.SecondReport(Op(),a,contact.Id,first,second.Id,e,r,true));
        var state=svc.GetQuestSnapshot(Op());
        var snap=svc.GetInventorySnapshot(Op());
        Check(snap.Gil-start==c.Gil && state.Completed.SequenceEqual([id]) && !state.Active.Any(),"saved once");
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
        paths.Add(new{id,pick,key,gil=snap.Gil-start,option=pick>=0?c.Options[pick]:null,following=id+1});
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,paid,next,denied,paths}));
record Case(int Quest,int Stage,int Content,int Zone,int Cfc,int Slot,int Area,int AreaSlot,bool Zero,int After,
    int Npc,int Level,int Place,int Contact,int Scene,bool NeedsZero,int? Speaker,D.Guest[] Guests,int Following,
    R.PersonAt Second,int SecondScene,int? Movie,int? Created,R.PersonAt[] Cast,R.PersonAt End,int EndScene,
    R.PersonAt[] EndCast,R.PersonAt[] NextCast,Option[] Options,long Gil);
record Option(int Item,int Count,bool Hq);
