using Reimagined.Runs;
using System.Text.Json;
using S=Reimagined.Runs.RunService;
var book=QuestCatalog.Load("data/original-client/quests/proposals/new-job-definitions.json");
var jobs=JobData.LoadManifest("data/jobs");
int routes=0,checks=0,n=0,rejected=0,credits=0;
Operation Op()=>new($"say-{++n}","test","10");
void Check(bool ok,string why){if(!ok)throw new Exception(why);checks++;}
using var cases=JsonDocument.Parse(File.ReadAllBytes("cases.json"));

foreach(var row in cases.RootElement.EnumerateArray()){
    int V(string k)=>row.GetProperty(k).GetInt32();
    int q=row.GetProperty("identity")[0].GetInt32(), stage=row.GetProperty("identity")[1].GetInt32();
    string word=row.GetProperty("word").GetString()!;
    foreach(string message in new[]{word,"test_private_761"+word+"!"}){
        string path=Path.GetFullPath($"say-{++routes}.json");
        S Open(){var s=new S(jobs,path);s.AttachQuests(book);return s;}
        using(var s=Open()){
            s.CreateCharacter(Op(),"GLA");s.AtLastDuty(Op(),q,stage);
            var op=Op();
            var e=new S.JobSay("test","10",op.Id,9,q,stage,V("obj"),V("zone"),V("place"),
                row.GetProperty("resultKey").GetString()!,true,true,true,true,false,false,true);
            void Bad(S.JobSay x,string? text=null){
                var o=Op();var bad=x with{Token=o.Id};
                Check(s.ObserveJobSay(o,bad,(_,_,_)=>(bad,text??message),true)==-1,"bad");rejected++;
            }
            foreach(var x in new[]{e with{Owner="other"},e with{Actor="12"},e with{Attempt=0},e with{Zone=1},
                e with{Place=V("marker")},e with{ObjectId=q==67594?2009979:2006305},e with{Stage=stage+1},
                e with{Quest=q==67594?68757:67594},e with{ResultKey="other"},e with{Near=false},
                e with{SayChannel=false},e with{Accepted=false},e with{Success=false},e with{Cancelled=true},
                e with{FlagBefore=true},e with{FlagAfter=false}})Bad(x);
            Bad(e,"");Bad(e,word[..1]);Bad(e,word.Insert(1," "));
            Check(s.ObserveJobSay(op,e,(_,_,_)=>(e,message))==-1,"off");
            Check(s.ObserveJobSay(op,e,null,true)==-1,"no host");
            Check(s.ObserveJobSay(op,e,(_,_,_)=>(e with{Attempt=8},message),true)==-1,"host");
            Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==stage,"unchanged");
            for(int i=0;i<2;i++)Check(s.ObserveJobSay(op,e,(_,_,_)=>(e,message),true)==V("next"),"credit/retry");
            credits++;Bad(e);
        }
        using var after=Open();
        Check(after.GetQuestSnapshot(Op()).Active.Single().Seq==V("next"),"reopen");
        Check(!File.ReadAllText(path).Contains("test_private_761"),"privacy");
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,routes,rejected,credits}));
