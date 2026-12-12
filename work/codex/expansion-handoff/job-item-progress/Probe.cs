using Reimagined.Runs;
using System.Text.Json;
using S=Reimagined.Runs.RunService;
var book=QuestCatalog.Load("guarded.json");
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int stages=0,checks=0,n=0,rejected=0,reports=0;
Operation Op()=>new($"items-{++n}","test","10");
void Check(bool ok,string why){if(!ok)throw new Exception(why);checks++;}
using var cases=JsonDocument.Parse(File.ReadAllBytes("cases.json"));
foreach(var row in cases.RootElement.EnumerateArray()){
    int I(string k)=>row.GetProperty(k).GetInt32();
    int q=I("q"),stage=I("stage"),after=I("after");
    var mode=row.GetProperty("mode").GetString()!;
    var lines=row.GetProperty("lines").EnumerateArray().Select(x=>{
        int qty=x[1].GetInt32();
        return new S.ItemProof(x[0].GetInt32(),qty,qty,mode=="use"?null:mode=="show"?qty:0);
    }).ToArray();
    var op=Op();
    var e=new S.ItemProgress("test","10",op.Id,7,41,q,stage,mode,I("target"),I("zone"),I("place"),
        true,true,true,false,mode=="use"?false:null,lines);
    bool resume=q==68115 && stage==6;
    S Open(string tag=""){
        var s=new S(jobs,Path.GetFullPath($"job-{q}-{(resume?5:stage)}{tag}.json"));
        s.AttachItems(items,starter);s.AttachQuests(book);return s;
    }
    if(resume){
        using var skip=Open("skip");skip.CreateCharacter(Op(),"GLA");skip.AtLastDuty(Op(),q,stage);
        Check(skip.ObserveItemProgress(op,e,(_,_,_)=>e,true)==-1,"missing show");
    }
    using(var s=Open()){
        if(!resume){s.CreateCharacter(Op(),"GLA");s.AtLastDuty(Op(),q,stage);}
        Check(s.ObserveItemProgress(op,e,(_,_,_)=>e)==-1,"disabled");
        Check(s.ObserveItemProgress(op,e,null,true)==-1,"no host");
        void Reject(S.ItemProgress x,bool stale=false){
            var u=Op();var bad=x with{Token=u.Id};
            Check(s.ObserveItemProgress(u,bad,(_,_,_)=>stale?bad with{Instance=42}:bad,true)==-1,"bad "+q);rejected++;
        }
        Reject(e,true);
        foreach(var x in new[]{e with{Attempt=0},e with{Instance=0},e with{Actor="11"},e with{Active=false},
            e with{Zone=0},e with{Place=0},e with{Target=0},e with{Mode="bad"},e with{Cancelled=true},
            e with{Resolved=false},e with{Dispatched=false},e with{PriorFlag=true},e with{Lines=[]}})Reject(x);
        if(resume)Reject(e with{Attempt=8});
        if(mode=="use")Reject(e with{PriorFlag=null});
        for(int i=0;i<lines.Length;i++){
            Reject(e with{Lines=lines.Where((_,j)=>j!=i).ToArray()});
            foreach(var line in new[]{lines[i] with{Held=0},lines[i] with{Offered=0},lines[i] with{After=9},lines[i] with{Item=0}}){
                var bad=lines.ToArray();bad[i]=line;Reject(e with{Lines=bad});
            }
        }
        Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==stage,"unchanged");
        Check(s.ObserveItemProgress(op,e,(_,_,_)=>e with{Lines=lines.ToArray()},true)==after,"record "+q+" "+stage);
    }
    using var back=Open();
    Check(back.ObserveItemProgress(op,e,(_,_,_)=>e,true)==after,"retry");
    var o=Op();var dup=e with{Token=o.Id};
    Check(back.ObserveItemProgress(o,dup,(_,_,_)=>dup,true)==-1,"duplicate");
    var p=back.GetQuestSnapshot(Op()).Active.Single();
    Check(p.Seq==after,"saved");
    if(mode=="show")Check(p.Counters["UI8BH"]==1,"retained");
    foreach(var t in row.GetProperty("talks").EnumerateArray()){
        Check(back.GetQuestSnapshot(Op()).Active.Single().Seq==t[0].GetInt32(),"pre talk");
        Check(back.QuestTalk(Op(),q,t[1].GetInt32()).Accepted,"talk "+q);
    }
    Check(back.GetQuestSnapshot(Op()).Active.Single().Seq==I("end"),"end");
    if(I("end")==255){
        var claim=Op();var result=back.QuestComplete(claim,q,I("npc"),0);
        Check(result.Accepted && result.Cleared,"report "+q+" "+result.Reason);
        Check(back.QuestComplete(claim,q,I("npc"),0).Accepted,"retry claim");
        Check(!back.QuestComplete(Op(),q,I("npc"),0).Accepted,"twice");reports++;
    }else Check(!back.QuestComplete(Op(),q,I("npc"),0).Accepted,"premature");
    stages++;
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,stages,rejected,reports}));
