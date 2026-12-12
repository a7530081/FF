using Reimagined.Runs;
using System.Text.Json;
using S=Reimagined.Runs.RunService;
var book=QuestCatalog.Load("data/original-client/quests/proposals/new-job-definitions.json");
var jobs=JobData.LoadManifest("data/jobs");
int routes=0,checks=0,n=0,rejected=0,credits=0;
Operation Op()=>new($"items-{++n}","test","10");
void Check(bool ok,string why){if(!ok)throw new Exception(why);checks++;}
using var cases=JsonDocument.Parse(File.ReadAllBytes("cases.json"));


foreach(var row in cases.RootElement.EnumerateArray()){
    int q=row.GetProperty("identity")[0].GetInt32();
    int start=row.GetProperty("identity")[1].GetInt32();
    var path=Path.GetFullPath($"count-{++routes}.json");
    S Open(){var s=new S(jobs,path);s.AttachQuests(book);return s;}
    using(var s=Open()){s.CreateCharacter(Op(),"GLA");s.AtLastDuty(Op(),q,start);}
    foreach(var r in row.GetProperty("routes").EnumerateArray()){
        int V(int i)=>r[i].GetInt32();
        int stage=V(0);
        bool drop=q==67596 && stage==3,trade=stage!=start;
        int times=drop?3:1;
        for(int i=0;i<times;i++){
            var op=Op();
            int before=trade?V(6):i,after=drop?i+1:q==67596?0:1;
            var e=new S.ItemCountEvent("test","10",op.Id,8,q,stage,V(1),V(2),V(3),V(4),V(5),V(7),
                drop?77+i:0,before,after,trade?V(6):0,true,true,false,trade);
            int next=i+1==times?stage+1:stage;
            using(var s=Open()){
                void Bad(S.ItemCountEvent x){
                    var o=Op();var bad=x with{Token=o.Id};
                    Check(s.ObserveJobItemCount(o,bad,(_,_,_)=>bad,true)==-1,"invalid "+stage);rejected++;
                }
                foreach(var x in new[]{e with{Actor="12"},e with{Owner="other"},e with{Stage=255},e with{Attempt=0},
                    e with{Zone=0},e with{Place=1},e with{Slot=99},e with{Target=0},e with{Condition=11},
                    e with{Item=0},e with{Trade=!trade},e with{Offered=9},e with{Active=false},e with{Successful=false},
                    e with{Cancelled=true},e with{Before=9},e with{After=9},e with{Source=drop?0:1}})Bad(x);
                if(trade||i>0)Bad(e with{Attempt=9});
                if(trade)Bad(e with{After=after==0?1:0});
                if(drop && i>0)Bad(e with{Source=77});
                Check(s.ObserveJobItemCount(op,e,(_,_,_)=>e)==-1,"off");
                Check(s.ObserveJobItemCount(op,e,(_,_,_)=>e with{Attempt=10},true)==-1,"host");
                Check(s.ObserveJobItemCount(op,e,(_,_,_)=>e,true)==next,"credit");
                credits++;Bad(e);
            }
            using var afterOpen=Open();
            Check(afterOpen.ObserveJobItemCount(op,e,(_,_,_)=>e,true)==next,"retry");
            var p=afterOpen.GetQuestSnapshot(Op()).Active.Single();
            Check(p.Seq==next && p.Counters.GetValueOrDefault("UI8BH")==after,"quantity");
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,routes,rejected,credits}));
