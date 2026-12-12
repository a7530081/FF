using Reimagined.Runs;
using System.Text.Json;
using S=Reimagined.Runs.RunService;
var book=QuestCatalog.Load("data/original-client/quests/proposals/new-job-definitions.json");
var jobs=JobData.LoadManifest("data/jobs");
int routes=0,checks=0,n=0,rejected=0,credits=0;
Operation Op()=>new($"look-{++n}","test","10");
void Check(bool ok,string why){if(!ok)throw new Exception(why);checks++;}
using var cases=JsonDocument.Parse(File.ReadAllBytes("cases.json"));


foreach(int q in new[]{68101,70311,68801,69604,70389}){
    var rows=cases.RootElement.EnumerateArray().Where(r=>r.GetProperty("identity")[0].GetInt32()==q)
        .OrderBy(r=>r.GetProperty("identity")[1].GetInt32()).ToArray();
    string path=Path.GetFullPath($"look-{++routes}.json");
    S Open(){var s=new S(jobs,path);s.AttachQuests(book);return s;}
    S.JobLook Make(int j,Operation op){
        int V(string key)=>rows[j].GetProperty(key).GetInt32();
        int stage=rows[j].GetProperty("identity")[1].GetInt32();
        return new("test","10",op.Id,9,q,stage,stage-1,V("slot"),V("obj"),V("zone"),V("place"),0,1,true,true,true,false);
    }
    if(rows.Length==2)using(var orphan=new S(jobs,path+".orphan")){
        orphan.AttachQuests(book);orphan.CreateCharacter(Op(),"GLA");
        var o=Op();var late=Make(1,o);
        orphan.AtLastDuty(Op(),q,late.Stage);
        Check(orphan.ObserveJobLook(o,late,(_,_,_)=>late,true)==-1,"orphan");rejected++;
    }
    using(var s=Open()){
        s.CreateCharacter(Op(),"GLA");s.AtLastDuty(Op(),q,Make(0,Op()).Stage);
    }
    for(int j=0;j<rows.Length;j++){
        var op=Op();var e=Make(j,op);var other=rows.Length==2?Make(1-j,op):e with{ObjectId=0,Place=0,Stage=0,Slot=99,Todo=99};
        int next=rows[j].GetProperty("next").GetInt32();
        using(var s=Open()){
            void Bad(S.JobLook x){
                var o=Op();var bad=x with{Token=o.Id};
                Check(s.ObserveJobLook(o,bad,(_,_,_)=>bad,true)==-1,"invalid");rejected++;
            }
            foreach(var x in new[]{other,e with{Owner="other"},e with{Actor="12"},e with{Attempt=0},
                e with{Zone=1},e with{Place=other.Place},e with{ObjectId=other.ObjectId},e with{Stage=other.Stage},
                e with{Slot=other.Slot},e with{Todo=other.Todo},e with{Near=false},e with{Dispatched=false},
                e with{Success=false},e with{Cancelled=true},e with{Before=1},e with{After=0},e with{After=2}})Bad(x);
            if(j==1)Bad(e with{Attempt=10});
            int marker=rows[j].GetProperty("marker").GetInt32();
            if(marker!=e.Place)Bad(e with{Place=marker});
            Check(s.ObserveJobLook(op,e,(_,_,_)=>e)==-1,"off");
            Check(s.ObserveJobLook(op,e,null,true)==-1,"no host");
            Check(s.ObserveJobLook(op,e,(_,_,_)=>e with{Attempt=8},true)==-1,"host");
            Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==e.Stage,"unchanged");
            Check(s.ObserveJobLook(op,e,(_,_,_)=>e,true)==next,"credit");
            credits++;Bad(e);
        }
        using var after=Open();
        Check(after.ObserveJobLook(op,e,(_,_,_)=>e,true)==next,"retry after restart");
        Check(after.GetQuestSnapshot(Op()).Active.Single().Seq==next,"reopen");
    }
    if(q==69604){
        using var s=Open();
        var o=Op();
        var contact=new S.SplitContact("test","10",9,o.Id,69604,3,2,1039246,478,8907279,1,0,1,true,true,true,true,false,0,0,true,false);
        Check(s.ObserveSplitContact(o,contact,(_,_,_)=>contact,true)==4,"care after lookout");
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,routes,rejected,credits}));
