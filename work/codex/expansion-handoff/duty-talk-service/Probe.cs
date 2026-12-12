using System.Text.Json;
using Reimagined.Runs;
using S=Reimagined.Runs.StoryDuty;
using T=Reimagined.Runs.DutyContact;
var cases=JsonSerializer.Deserialize<Case[]>(File.ReadAllBytes("cases.json"),new JsonSerializerOptions(JsonSerializerDefaults.Web))!;
var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var paths=new List<object>();
var kinds=new Dictionary<string,int>();
int n=0,checks=0,moved=0,blocked=0,rejected=0;
Operation Op()=>new($"talk-{++n}","offline","10");
foreach(var c in cases)
{
    int id=c.Quest;
    var a=new S.Active("offline","10",id,21,1000+c.Cfc);
    var t=new S.Ticket(a,c.Stage,c.Cfc,c.Content,c.Zone);
    var e=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",c.Slot,true,true,false);
    var z=new S.Arrival(a,c.Stage+1,c.AreaSlot,1,5020000,c.Area,1,false,true,c.Zero?0:null);
    var p=new T.Talk(t,c.After,c.Npc,c.Level,c.Place,c.Contact,c.Scene,c.NeedsZero?0:null,
        0,false,true,true,true,false,c.Choice?true:null,c.Speaker,c.Guests);
    void Check(bool ok,string label){if(!ok)throw new InvalidDataException($"{id} {label}"); checks++;}
    RunService Open()
    {
        var svc=new RunService(jobs,Path.GetFullPath($"trial-{id}.json"));
        svc.AttachQuests(book);
        return svc;
    }
    using(var svc=Open())
    {
        svc.CreateCharacter(Op(),"GLA");
        svc.AtLastDuty(Op(),id,c.Stage);
        var win=svc.StoryDutyWon(Op(),a,e,true);
        Check(win.Accepted,"victory");
        Check(!svc.StoryDutyTalk(Op(),a,p,true).Accepted,"before return");
        var ret=svc.StoryDutyReturned(Op(),a,win.Checkpoint,z,true);
        Check(ret.Accepted && ret.Entry?.Seq==c.After,"return");
    }
    var confirm=Op();
    using(var svc=Open())
    {
        Check(!svc.StoryDutyTalk(Op(),a,p).Accepted,"off");
        var bad=new List<T.Talk>{
            p with {Last=t with {Session=a with {Actor="11"}}},p with {Last=t with {Session=a with {Attempt=20}}},
            p with {Last=t with {Session=a with {Instance=22}}},p with {Last=t with {Cfc=c.Cfc+1}},
            p with {Stage=c.After+1},p with {Npc=c.Npc+1},p with {Npc=book.Find(id)!.ReceiverNpc},
            p with {Level=c.Level+1},p with {Area=c.Place+1},p with {Slot=c.Contact+1},p with {Scene=c.Scene+1},
            p with {UI8AL=null},p with {UI8AL=1},p with {FirstFlag=true},p with {FirstFlag=null},
            p with {Returned=null},p with {Returned=false},p with {Dispatched=false},p with {Dispatched=null},
            p with {Completed=false},p with {Completed=null},p with {Cancelled=true},p with {Cancelled=null},
            p with {Agreed=false},p with {LocalSpeaker=c.Npc}
        };
        if(c.NeedsZero)bad.AddRange([p with {SeqZero=null},p with {SeqZero=c.After},p with {SeqZero=256}]);
        if(c.Choice)bad.Add(p with {Agreed=null});
        if(c.Place!=c.Area)bad.Add(p with {Area=c.Area});
        if(c.Guests.Length>0)
        {
            bad.AddRange([p with {Guests=[]},p with {Guests=c.Guests.Reverse().ToArray()},p with {LocalSpeaker=null}]);
            for(int i=0;i<c.Guests.Length;i++)
            {
                var wrong=c.Guests.ToArray();
                wrong[i]=wrong[i] with {Npc=c.Npc};
                bad.Add(p with {Guests=wrong});
                bad.Add(p with {Npc=c.Guests[i].Npc});
            }
        }
        foreach(var b in bad)
        {
            Check(!svc.StoryDutyTalk(Op(),a,b,true).Accepted,"false proof");
            rejected++;
        }
        Check(svc.GetQuestSnapshot(Op()).Active.Single().Seq==c.After,"held");
        var result=svc.StoryDutyTalk(confirm,a,p,true);
        Check(result.Accepted==c.Candidate,"eligibility "+result.Reason);
        if(c.Candidate)
        {
            Check(result.Entry?.Seq==c.Following && !result.Cleared && result.Reward==null,"one step");
            kinds[c.Kind]=kinds.GetValueOrDefault(c.Kind)+1;
            moved++;
        }
        else blocked++;
    }
    using(var svc=Open())
    {
        Check(svc.StoryDutyTalk(confirm,a,p,true).Accepted==c.Candidate,"receipt");
        Check(!svc.StoryDutyTalk(Op(),a,p,true).Accepted,"duplicate");
        var log=svc.GetQuestSnapshot(Op());
        int after=log.Active.Single().Seq;
        Check(log.Completed.Count==0 && after==(c.Candidate?c.Following:c.After),"no reward");
        paths.Add(new{id,c.Cfc,c.Area,c.Place,c.Scene,before=c.After,after,c.Kind,c.Candidate});
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,moved,blocked,rejected,kinds,paths}));
record Case(int Quest,int Stage,int Content,int Zone,int Cfc,int Slot,int Area,int AreaSlot,bool Zero,int After,
    int Npc,int Level,int Place,int Contact,int Scene,bool NeedsZero,bool Choice,int? Speaker,T.Guest[] Guests,
    int Following,string Kind,bool Candidate);
