using Reimagined.Runs;
using System.Text.Json;
var book=QuestCatalog.Load("data/original-client/quests/proposals/new-job-definitions.json");
var jobs=JobData.LoadManifest("data/jobs");
int checks=0,n=0,allowed=0,blocked=0,wrong=0,total=0;
Operation Op()=>new($"gate-{++n}","test","10");
void Check(bool ok,string why){if(!ok)throw new Exception(why);checks++;}
var absent=new[]{"MCH","DRK","RDM"}.Where(code=>!jobs.Kits.ContainsKey(code)||jobs.Jobs.Count(j=>j.Id==code)!=1).ToArray();
using var cases=JsonDocument.Parse(File.ReadAllBytes("cases.json"));
foreach(var row in cases.RootElement.EnumerateArray()){
    int I(string name)=>row.GetProperty(name).GetInt32();
    int q=I("q"),npc=I("issuer"),level=I("level");
    var prev=row.GetProperty("prev").EnumerateArray().Select(x=>x.GetInt32()).ToArray();
    var allow=row.GetProperty("allow").GetBoolean();
    total++;
    foreach(bool on in new[]{false,true}){
        var path=Path.GetFullPath($"gate-{q}-{on}.json");
        RunService Open(){
            var s=on?new RunService(jobs,path){EnforceReviewedJobAcceptance=true}:new RunService(jobs,path);
            s.AttachQuests(book);return s;
        }
        var op=Op();
        using(var s=Open()){
            s.CreateCharacter(Op(),"GLA");
            s.MockPrereqs(Op(),level-1,prev);
            Check(s.QuestAccept(Op(),q,npc).Reason=="level","low "+q);
            s.MockPrereqs(Op(),level,prev);
            Check(s.QuestAccept(Op(),q,0).Reason=="wrong-npc","npc "+q);
            var a=s.QuestAccept(op,q,npc);
            Check(a.Accepted==(!on||allow),"accept "+q+" "+a.Reason);
            if(on && !allow){
                Check(a.Reason=="class","block "+q);blocked++;
                if(q is 67242 or 67599 or 68120)wrong++;
            }else{
                Check(a.Entry?.AcceptJob==1,"job "+q);
                if(on)allowed++;
            }
        }
        using var back=Open();
        Check(back.QuestAccept(op,q,npc).Accepted==(!on||allow),"retry");
        Check(back.GetQuestSnapshot(Op()).Active.Count==(!on||allow?1:0),"saved");
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,@checked=total,allowed,blocked,wrong,absent}));
