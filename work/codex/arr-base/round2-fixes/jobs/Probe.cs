using Reimagined.Runs;
using System.Text.Json;
using R=Reimagined.Runs.RunService;
var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/playable.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int serial=0,checks=0,paid=0,level4=0,deaths=0;
Operation Op()=>new($"starter-{++serial}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
var routes=JsonSerializer.Deserialize<R.StarterClass[]>(File.ReadAllText("starter.json"))!;
foreach(var p in routes){
    string job=p.Job;
    Check(R.StarterRoute(job)==null,"default");
    foreach(int xp in new[]{109,110}){
        var file=Path.GetFullPath($"{job}-{xp}.json");
        R Open(){
            var svc=new R(jobs,file);
            svc.AttachItems(items,starter);svc.AttachQuests(book);
            return svc;
        }
        using(var s=Open()){
            s.CreateCharacter(Op(),job);
            s.StarterFixture(Op(),xp);
            Check(!s.StarterVisit(Op(),job,0,p.Issuer,p.Scenes[0],true).Accepted,"off");
            Check(!s.StarterVisit(Op(),job,0,p.Issuer,p.Scenes[0],null,true).Accepted,"unknown");
            Check(!s.StarterVisit(Op(),job,0,p.Issuer,999,true,true).Accepted,"wrong scene");
            var a=s.StarterVisit(Op(),job,0,p.Issuer,p.Scenes[0],true,true);
            Check(a.Entry?.Seq==1,job+" accept "+a.Reason);
            Check(!s.QuestAccept(Op(),p.Join,p.Issuer).Accepted,"alias");
            Check(!s.StarterVisit(Op(),job,1,0,p.Scenes[1],true,true).Accepted,"wrong mentor");
            Check(s.StarterVisit(Op(),job,1,p.Mentor,p.Scenes[1],true,true).Entry?.Seq==2,"talk");
            Check(!s.StarterVisit(Op(),job,255,p.Receiver,p.Scenes[2],true,true).Accepted,"early");
            foreach(var t in p.Hunts){
                Check(!s.StarterDefeat(Op(),job,t.NameId,t.BaseId,0,1,true,true).Accepted,"zone");
                Check(!s.StarterDefeat(Op(),job,t.NameId,0,t.Zones[0],1,true,true).Accepted,"base");
                Check(!s.StarterDefeat(Op(),job,t.NameId,t.BaseId,t.Zones[0],1,false,true).Accepted,"credit");
                for(int i=1;i<=t.Count;i++){
                    int id=++deaths;
                    var op=Op();
                    var got=s.StarterDefeat(op,job,t.NameId,t.BaseId,t.Zones[0],id,true,true);
                    Check(got.Accepted && (got.Entry?.Seq==255 || got.Entry?.Counters[t.Counter]==i),job+" kill "+got.Reason);
                    Check(s.StarterDefeat(op,job,t.NameId,t.BaseId,t.Zones[0],id,true,true).Accepted,"retry");
                    Check(!s.StarterDefeat(Op(),job,t.NameId,t.BaseId,t.Zones[0],id,true,true).Accepted,"duplicate");
                }
            }
        }
        var turn=Op();
        using(var s=Open()){
            Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==255,"resume");
            var r=s.StarterVisit(turn,job,255,p.Receiver,p.Scenes[2],true,true);
            Check(r.Cleared && r.Reward?.Exp==190 && r.Reward.Items.SequenceEqual(book.Find(p.Quest)!.Rewards.Items),job+" pay "+r.Reason);
            paid++;
        }
        using(var s=Open()){
            Check(s.StarterVisit(turn,job,255,p.Receiver,p.Scenes[2],true,true).Accepted,"payment retry");
            Check(!s.StarterVisit(Op(),job,255,p.Receiver,p.Scenes[2],true,true).Accepted,"double payment");
            var snap=s.GetQuestSnapshot(Op());
            Check(snap.Level==(xp==110?4:3) && s.StarterFixture(Op())==(xp+190)%300 && snap.Completed.Contains(p.Quest),"threshold");
            if(snap.Level==4)level4++;
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,paid,level4,deaths}));
