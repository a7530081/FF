using Reimagined.Runs;
using System.Text.Json;
using W=Reimagined.Runs.RunService.JobWin;
using R=Reimagined.Runs.RunService.SiteCredit;
var book=QuestCatalog.Load("guarded.json");
var normal=QuestCatalog.Load("data/original-client/quests/proposals/new-job-definitions.json");
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int runs=0,credits=0,routes=0,checks=0,n=0,rejected=0;
Operation Op()=>new($"rt-{++n}","test","10");
void Check(bool ok,string why){if(!ok)throw new Exception(why);checks++;}
using var cases=JsonDocument.Parse(File.ReadAllBytes("cases.json"));
foreach(var row in cases.RootElement.EnumerateArray()){

    int I(string k)=>row.GetProperty(k).GetInt32();
    int q=I("q"),seq=I("seq"),need=I("need"),after=I("after");
    routes++;
    var sites=row.GetProperty("sites").EnumerateArray().ToArray();
    for(int start=0;start<sites.Length;start++){
        runs++;
        RunService Open(){
            var s=new RunService(jobs,Path.GetFullPath($"sites-{runs}.json"));
            s.AttachItems(items,starter);s.AttachQuests(book);return s;
        }
        using(var s=Open()){
            s.CreateCharacter(Op(),"GLA");s.AtLastDuty(Op(),q,seq);
        }
        for(int i=0;i<need;i++){
            int V(int j)=>sites[(start+i)%sites.Length][j].GetInt32();
            var o=Op();
            var e=new R("test","10",o.Id,7,q,seq,V(0),V(1),V(2),V(3),V(4),false,i,i+1,true,false,true);
            int expected=i+1==need?after:seq;
            using(var s=Open()){
                Check(!s.QuestInteract(Op(),q,e.Object).Accepted,"click");
                Check(s.ObserveJobSite(o,e,(_,_,_)=>e)==-1,"off");
                Check(s.ObserveJobSite(o,e,null,true)==-1,"host");
                foreach(var x in new[]{e with{AlreadySet=true},e with{AlreadySet=null},e with{Cancelled=true},
                    e with{Completed=false},e with{FlagConfirmed=false},e with{Territory=0},e with{Level=0},
                    e with{Instance=0},e with{Actor="11"},e with{Bit=0},e with{After=i},e with{Emote=1}}){
                    var u=Op();var bad=x with{Token=u.Id};
                    Check(s.ObserveJobSite(u,bad,(_,_,_)=>bad,true)==-1,"bad");rejected++;
                }
                Check(s.ObserveJobSite(o,e,(_,_,_)=>e,true)==expected,"credit "+q);credits++;
            }
            using var back=Open();
            Check(back.ObserveJobSite(o,e,(_,_,_)=>e,true)==expected,"retry");
            var v=Op();var repeat=e with{Token=v.Id,Before=i+1,After=i+2};
            Check(back.ObserveJobSite(v,repeat,(_,_,_)=>repeat,true)==-1,"repeat");
            var p=back.GetQuestSnapshot(Op()).Active.Single();
            Check(p.Seq==expected && (expected!=seq || p.Counters["UI8AL"]==i+1),"saved");
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,routes,runs,credits,rejected}));
