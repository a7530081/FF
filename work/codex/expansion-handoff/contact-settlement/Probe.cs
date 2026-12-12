using System.Text.Json;
using Reimagined.Runs;
using S=Reimagined.Runs.StoryDuty;
using D=Reimagined.Runs.DutyContact;
var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
var cases=JsonSerializer.Deserialize<Case[]>(File.ReadAllBytes("contacts.json"),new JsonSerializerOptions(JsonSerializerDefaults.Web))!;
int n=0,checks=0,paid=0,held=0,high=0,next=0,expired=0,denied=0;
var paths=new List<object>();
Operation Op()=>new($"contact-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome reply){Check(!reply.Accepted && reply.Reward==null,"unexpected change");denied++;}
foreach(var c in cases)
{
    int id=c.Quest;
    var a=new S.Active("offline","10",id,101,2000+c.Cfc);
    var t=new S.Ticket(a,c.Stage,c.Cfc,c.Content,c.Zone);
    var verdict=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",c.Slot,true,true,false);
    var arrival=new S.Arrival(a,c.Stage+1,c.AreaSlot,1,5020000,c.Area,1,false,true,c.Zero?0:null);
    var talk=new D.Talk(t,c.After,c.Npc,c.Level,c.Place,c.Contact,c.Scene,c.NeedsZero?0:null,0,false,true,true,true,false,null,c.Speaker,c.Guests);
    var following=new RunService.Following(a.Owner,a.Actor,id,c.Next,c.Issuer,c.IssuerLevel,c.IssuerArea,true,true,true);
    foreach(int pick in c.Options.Length>0 ? Enumerable.Range(0,c.Options.Length) : new[]{-1})
    {
        var claim=new RunService.ContactClaim(a,255,c.Receiver,c.Marker,c.ReceiverArea,c.EndSlot,c.EndScene,c.EndZero?0:null,true,true,true,true,pick);
        RunService Open()
        {
            var svc=new RunService(jobs,Path.GetFullPath($"report-{id}-{pick}.json"));
            svc.AttachItems(items,starter);
            svc.AttachQuests(book);
            return svc;
        }
        var contact=Op();
        var pay=Op();
        QuestOutcome proof;
        long start;
        using(var svc=Open())
        {
            svc.CreateCharacter(Op(),"GLA");
            svc.TestReport(Op(),id,c.Stage);
            start=svc.GetInventorySnapshot(Op()).Gil;
            No(svc.AcceptFollowingContact(Op(),following,true));
            var win=svc.StoryDutyWon(Op(),a,verdict,true);
            Check(win.Accepted && svc.StoryDutyReturned(Op(),a,win.Checkpoint,arrival,true).Entry?.Seq==c.After,"return");
            No(svc.SettleContact(Op(),a,contact.Id,talk,claim,true));
            proof=svc.StoryDutyTalk(contact,a,talk,true);
            Check(proof.Accepted && proof.Entry?.Seq==255,"talk");
        }
        using(var svc=Open())
        {
            No(svc.SettleContact(Op(),a,contact.Id,talk,claim));
            No(svc.AcceptFollowingContact(Op(),following,true));
            foreach(var wrong in new[]{
                claim with {Session=a with {Attempt=102}},claim with {Session=a with {Instance=5}},
                claim with {Session=a with {Actor="11"}},claim with {Stage=c.After},claim with {Npc=c.Npc},
                claim with {Level=c.Level},claim with {Area=c.ReceiverArea+1},claim with {Slot=c.Contact},
                claim with {Scene=c.Scene},claim with {Arrived=false},claim with {Dispatched=null},
                claim with {RewardAccepted=null},claim with {Completed=false},claim with {Pick=c.Options.Length}})
                No(svc.SettleContact(Op(),a,contact.Id,talk,wrong,true));
            if(c.EndZero)
                foreach(var z in new int?[]{null,-1,255,256})No(svc.SettleContact(Op(),a,contact.Id,talk,claim with {SeqZero=z},true));
            if(!c.Ok)
            {
                No(svc.SettleContact(Op(),a,contact.Id,talk,claim,true));
                No(svc.SettleContact(Op(),a,contact.Id,talk,claim with {Completed=true,RewardAccepted=true},true));
                held++;
            }
            else
            {
                No(svc.SettleContact(Op(),a,"uncommitted",talk,claim,true));
                No(svc.SettleContact(Op(),a,contact.Id,talk with {SeqZero=1},claim,true));
                var other=a with {Attempt=102};
                No(svc.SettleContact(Op(),other,contact.Id,talk with {Last=t with {Session=other}},claim with {Session=other},true));
                if(id==70907)
                {
                    for(int k=0;k<12;k++)svc.GetQuestSnapshot(Op());
                    No(svc.SettleContact(Op(),a,contact.Id,talk,claim,true));
                    svc.TestHistory(contact,a,talk,proof);
                    No(svc.SettleContact(Op(),a,contact.Id,talk with {SeqZero=1},claim,true));
                    expired++;
                }
                var ack=svc.SettleContact(pay,a,contact.Id,talk,claim,true);
                Check(ack.Accepted && ack.Cleared && ack.Reward?.Gil==c.Gil,$"claim {id} "+ack.Reason);
                if(pick>=0)
                {
                    var selected=c.Options[pick];
                    Check(ack.Reward!.Changed.Any(s=>s.ItemId==selected.ItemId && s.Quantity==selected.Count && s.Hq==selected.Hq),"quality");
                    if(selected.Hq)high++;
                    try{svc.SettleContact(pay,a,contact.Id,talk,claim with {Pick=(pick+1)%c.Options.Length},true);Check(false,"pick conflict");}
                    catch(RuleException ex){Check(ex.Code=="operation-conflict","conflict");}
                }
                paid++;
            }
        }
        using(var svc=Open())
        {
            Check(svc.SettleContact(pay,a,contact.Id,talk,claim,true).Accepted==c.Ok,"retry");
            No(svc.SettleContact(Op(),a,contact.Id,talk,claim,true));
            var state=svc.GetQuestSnapshot(Op());
            var snapshot=svc.GetInventorySnapshot(Op());
            Check(snapshot.Gil-start==(c.Ok?c.Gil:0),"gil");
            if(!c.Ok)
            {
                Check(state.Active.Single().Seq==255 && !state.Completed.Any(),"held");
                No(svc.QuestAccept(Op(),c.Next,c.Issuer));
            }
            else
            {
                Check(!state.Active.Any() && state.Completed.SequenceEqual([id]),"no auto follow");
                for(int i=0;i<c.Options.Length;i++)
                {
                    var option=c.Options[i];
                    var lines=snapshot.Slots.Where(v=>v.ItemId==option.ItemId);
                    Check(lines.Sum(v=>v.Quantity)==(i==pick?option.Count:0) && lines.All(v=>v.Hq==option.Hq),"inventory");
                }
                No(svc.AcceptFollowingContact(Op(),following));
                foreach(var wrong in new[]{following with {Npc=c.Npc},following with {Accepted=false},following with {Offered=null},
                    following with {Arrived=false},following with {Level=c.IssuerLevel+1},following with {Area=c.IssuerArea+1}})
                    No(svc.AcceptFollowingContact(Op(),wrong,true));
                var follow=svc.AcceptFollowingContact(Op(),following,true);
                Check(follow.Accepted && follow.Entry?.Seq==book.Find(c.Next)!.NextSeq(0),$"follow {id} "+follow.Reason);
                next++;
            }
            paths.Add(new{id,pick,gil=snapshot.Gil-start,option=pick>=0?c.Options[pick]:null,following=c.Ok?c.Next:0});
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,paid,held,high,next,denied,expired,paths}));
record Case(int Quest,int Stage,int Content,int Zone,int Cfc,int Slot,int Area,int AreaSlot,bool Zero,int After,
    int Npc,int Level,int Place,int Contact,int Scene,bool NeedsZero,int? Speaker,D.Guest[] Guests,
    bool Ok,int Receiver,int ReceiverArea,int Marker,int EndSlot,int EndScene,bool EndZero,long Gil,
    Option[] Options,int Next,int Issuer,int IssuerLevel,int IssuerArea);
record Option(int ItemId,int Count,bool Hq);
