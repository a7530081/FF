using System.Security.Cryptography;
using System.Text.Json;
using Reimagined.Runs;
using S=Reimagined.Runs.StoryDuty;
using D=Reimagined.Runs.DutyContact;
using T=Reimagined.Runs.TerritoryDispatch;
using L=Reimagined.Runs.RunService.LunarOpen;
var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
var opts=new JsonSerializerOptions { PropertyNamingPolicy=JsonNamingPolicy.CamelCase,WriteIndented=true };
int n=0,checks=0,rejected=0;
var paths=new List<object>();
Operation Op()=>new($"replay-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
var first=new S.Active("offline","10",70284,101,501);
var second=first with {Instance=502};
var t=new S.Ticket(first,1,823,91,1164);
var u=new S.Ticket(second,5,964,20091,1168);
var victory=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",5,true,true,false);
var final=new S.Result(u,u,u,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",31,true,true,false);
var back=new S.Arrival(first,2,12,1,5020000,1184,1,false,true,0);
var talk=new D.Talk(t,3,1045667,10110405,1184,16,17,0,0,false,true,true,true,false,true,null,[]);
var witness=new T.Witness("10",70284,4,101,23,0,true,5020000,1,1181,1,false);
var end=new S.Arrival(second,6,37,1,5020000,1162,1,false,true,0);
var q=book.Find(70284)!;
Check(q.Rewards.Gil==3505 && q.Rewards.OptionalItems.Count==4,"catalog");
foreach(int pick in Enumerable.Range(0,4))
{
    RunService Open()
    {
        var svc=new RunService(jobs,Path.GetFullPath($"route-{pick}.json"));
        svc.AttachQuests(book);
        svc.AttachItems(items,starter);
        return svc;
    }
    long start;
    var contact=Op();
    var opening=Op();
    var g=new L(first,contact.Id,talk,witness,25,20091,true,true);
    var pay=new DutyTurnIn.Proof(u,255,42,1045671,1162,10110311,43,0,true,true,true,true,pick);
    QuestOutcome seen;
    using(var svc=Open())
    {
        svc.CreateCharacter(Op(),"GLA");
        Check(q.Previous.SequenceEqual([70283]) && q.IssuerNpc==1045662,"previous");
        Check(book.Find(70285)!.Previous.SequenceEqual([70284]) && book.Find(70285)!.IssuerNpc==1045674,"next");
        Check(!svc.QuestAccept(Op(),70284,1045662).Accepted,"no prerequisite");
        svc.BeforeContactChain(Op(),70283,90);
        Check(!svc.QuestAccept(Op(),70284,1045671).Accepted,"wrong issuer");
        var accepted=svc.QuestAccept(Op(),70284,1045662);
        Check(accepted.Accepted && accepted.Entry?.Seq==1,"accept "+accepted.Reason);
        Check(!svc.QuestAccept(Op(),70285,1045674).Accepted,"early next");
        start=svc.GetInventorySnapshot(Op()).Gil;
        Check(!svc.OpenLunarDuty(Op(),g,true).Accepted,"early");
        var win=svc.StoryDutyWon(Op(),first,victory,true);
        Check(win.Entry?.Seq==2,"first win");
        Check(!svc.StoryDutyReturned(Op(),first,win.Checkpoint,back with {Territory=1164},true).Accepted,"same name cave");
        Check(svc.StoryDutyReturned(Op(),first,win.Checkpoint,back,true).Entry?.Seq==3,"back");
        Check(!svc.StoryDutyTalk(Op(),first,talk with {Cancelled=true},true).Accepted,"cancel");
        Check(!svc.StoryDutyTalk(Op(),first,talk with {Agreed=false},true).Accepted,"negative");
        seen=svc.StoryDutyTalk(contact,first,talk,true);
        Check(seen.Entry?.Seq==4,"talk");
    }
    using(var svc=Open())
    {
        Check(!svc.OpenLunarDuty(Op(),g).Accepted,"default");
        foreach(var bad in new[]{
            g with {Area=witness with {Territory=1168}},g with {Area=witness with {Territory=1184}},
            g with {Area=witness with {Source=1045667}},g with {Area=witness with {Source=2013408}},
            g with {Area=witness with {Source=2013409}},g with {Area=witness with {Slot=24}},
            g with {Area=witness with {Slot=25}},g with {Area=witness with {Slot=26}},
            g with {Area=witness with {Attempt=102}},g with {Area=witness with {SeqZero=4}},
            g with {Area=witness with {SeqZero=null}},g with {Area=witness with {Dispatched=null}},
            g with {Area=witness with {PriorFlag=true}},g with {Area=witness with {Bit=2}},
            g with {Scene=24},g with {Scene=26},g with {Scene=28},g with {Content=91},
            g with {SceneCompleted=false},g with {OpenObserved=null}})
        {
            Check(!svc.OpenLunarDuty(Op(),bad,true).Accepted,"invalid area or scene");
            rejected++;
        }
        var other=first with {Instance=503};
        foreach(var bad in new[]{g with {TalkId="not-issued"},g with {Conversation=talk with {Agreed=false}},
            g with {First=other,Conversation=talk with {Last=t with {Session=other}}}})
        {
            Check(!svc.OpenLunarDuty(Op(),bad,true).Accepted,"false talk");
            rejected++;
        }
        Check(!svc.SecondLunarWon(Op(),second,opening.Id,g,final,true).Accepted,"too early");
        Check(svc.GetQuestSnapshot(Op()).Active.Single().Seq==4,"still at 4");
        if(pick==3)
        {
            for(int k=0;k<12;k++)svc.GetQuestSnapshot(Op());
            Check(!svc.OpenLunarDuty(Op(),g,true).Accepted,"expired talk");
            // Trusted in-memory host archive with the committed talk and its original request only.
            var active=first;
            var payload=new {kind="story-duty-talk",contact.CharacterId,active,t=talk};
            var digest=Convert.ToHexString(SHA256.HashData(JsonSerializer.SerializeToUtf8Bytes(payload,opts)));
            svc.AttachAfterContactHistory((owner,actor,id,h)=>owner=="offline" && actor=="10" &&
                id==contact.Id && digest==h ? JsonSerializer.Serialize(seen,opts) : null);
            Check(!svc.OpenLunarDuty(Op(),g with {Conversation=talk with {SeqZero=1}},true).Accepted,"wrong archived hash");
        }
        var ack=svc.OpenLunarDuty(opening,g,true);
        Check(ack.Accepted && ack.Entry?.Seq==5,"opening "+pick+" "+ack.Reason);
        Check(svc.OpenLunarDuty(opening,g,true).Accepted,"opening retry");
        Check(!svc.OpenLunarDuty(Op(),g,true).Accepted,"duplicate");
    }
    using(var svc=Open())
    {
        Check(!svc.SecondLunarWon(Op(),second,opening.Id,g,final).Accepted,"default win");
        var wrong=u with {Session=first};
        Check(!svc.SecondLunarWon(Op(),first,opening.Id,g,final with {Registered=wrong,Entered=wrong,Reported=wrong},true).Accepted,"reuse");
        Check(!svc.SecondLunarWon(Op(),second,opening.Id,g,victory,true).Accepted,"first as second");
        Check(!svc.SecondLunarWon(Op(),second,contact.Id,g,final,true).Accepted,"contact as opening");
        Check(!svc.SecondLunarWon(Op(),second,opening.Id,g with {Area=witness with {SeqZero=1}},final,true).Accepted,"different proof");
        Check(!svc.SecondLunarWon(Op(),second,opening.Id,g,final with {Won=false},true).Accepted,"defeat");
        var ack=svc.SecondLunarWon(Op(),second,opening.Id,g,final,true);
        Check(ack.Accepted && ack.Entry?.Seq==6,"second "+ack.Reason);
        Check(!svc.StoryDutyReward(Op(),second,pay,true).Accepted,"early payment");
        Check(!svc.StoryDutyReturned(Op(),second,ack.Checkpoint,end with {Territory=1181},true).Accepted,"not back");
        Check(svc.StoryDutyReturned(Op(),second,ack.Checkpoint,end,true).Entry?.Seq==255,"report");
    }
    var claim=Op();
    var wanted=q.Rewards.OptionalItems[pick];
    using(var svc=Open())
    {
        Check(!svc.StoryDutyReward(Op(),first,pay,true).Accepted,"wrong session");
        var ack=svc.StoryDutyReward(claim,second,pay,true);
        Check(ack.Accepted && ack.Reward?.Gil==3505 && ack.Reward.Items.SequenceEqual([wanted]),"one choice");
    }
    using(var svc=Open())
    {
        Check(svc.StoryDutyReward(claim,second,pay,true).Accepted && !svc.StoryDutyReward(Op(),second,pay,true).Accepted,"retry");
        Check(svc.GetInventorySnapshot(Op()).Gil-start==3505 && svc.GetQuestSnapshot(Op()).Completed.Order().SequenceEqual([70283,70284]),"balance");
        var next=svc.QuestAccept(Op(),70285,1045674);
        Check(next.Accepted && next.Entry?.Seq==book.Find(70285)!.NextSeq(0),"follow "+next.Reason);
        paths.Add(new{pick,wanted,history=pick==3,stages=new[]{0,1,2,3,4,5,6,255},gil=3505,following=70285});
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,rejected,paths}));
