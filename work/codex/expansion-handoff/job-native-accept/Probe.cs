using Reimagined.Runs;
using System.Text.Json;
using S=Reimagined.Runs.RunService;
using E=Reimagined.Runs.RunService.ObjectSet;
var book=QuestCatalog.Load("guarded.json");
var fullCatalogFailures=new Dictionary<string,string>();
using(var manifest=JsonDocument.Parse(File.ReadAllBytes("data/jobs/catalog-manifest.json"))){
    var all=manifest.RootElement.GetProperty("files").EnumerateArray().Select(x=>Path.Combine("data/jobs",x.GetString()!)).ToArray();
    foreach(var job in new[]{"MCH","DRK","RDM"}){
        var files=all[..^3].Append(job+".json").ToArray();
        try{SkillCatalog.Load(files[0],files[1..]);}
        catch(InvalidDataException ex) when(ex.Message.StartsWith("E-handler:")){fullCatalogFailures.Add(job,ex.Message);}
    }
}
var jobs=JobData.LoadManifest("data/jobs");
var inventory=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int reports=0,stages=0,checks=0,n=0,credited=0,rejected=0;
void Check(bool ok,string why){if(!ok)throw new Exception(why);checks++;}
Operation Op()=>new($"single-{++n}","test","10");
using var cases=JsonDocument.Parse(File.ReadAllBytes("cases.json"));

IEnumerable<int[]> Permute(int[] input){
    if(input.Length==0){yield return [];yield break;}
    foreach(var i in input)foreach(var tail in Permute(input.Where(x=>x!=i).ToArray()))yield return [i,..tail];
}
foreach(var entry in cases.RootElement.EnumerateArray()){
    int q=entry.GetProperty("identity")[0].GetInt32(),stage=entry.GetProperty("identity")[1].GetInt32();
    int next=entry.GetProperty("next").GetInt32();
    var groups=entry.GetProperty("groups").EnumerateArray().ToArray();
    int[] items=entry.GetProperty("items").EnumerateArray().Select(x=>x[0].GetInt32()).ToArray();
    stages++;
    foreach(var order in Permute(Enumerable.Range(0,groups.Length).ToArray()))
    foreach(var assignment in Permute(items)){
        var path=Path.GetFullPath($"set-{++credited}.json");
        RunService Open(){
            var s=new RunService(jobs,path){EnforceReviewedJobAcceptance=true};s.AttachItems(inventory,starter);s.AttachQuests(book);return s;
        }
        var op=Op();
        int mask=0;
        var visits=order.Select((j,i)=>{
            var g=groups[j];
            int V(string k)=>g.GetProperty(k).GetInt32();
            long encounter=100+j;
            var kills=g.GetProperty("enemies").EnumerateArray().Select((x,r)=>
                new RunService.JobEnemyReceipt(encounter,x[0].GetInt32(),x[1].GetInt32(),r+1,r+1,r,r+1,true,true,true)).ToArray();
            var before=mask;mask|=1<<(V("bit")-1);
            int item=items.Length switch {0=>0,1=>items[0],_=>assignment[i]};
            int prior=items.Length==1?i:0;
            return new RunService.PointVisit(V("obj"),V("slot"),V("zone"),V("place"),V("bit"),V("area"),
                before,mask,true,true,false,kills.Length>0?encounter:0,kills,item,prior,item>0?prior+1:0);
        }).ToArray();
        var e=new E("test","10",5,op.Id,q,stage,true,true,visits);

        var d=entry.GetProperty("delivery");
        int D(string k)=>d.GetProperty(k).GetInt32();
        var tx=Op();
        var lines=d.GetProperty("lines").EnumerateArray().Select(x=>new S.ItemProof(x[0].GetInt32(),x[1].GetInt32(),x[1].GetInt32(),0)).ToArray();
        var trade=new S.ItemProgress("test","10",tx.Id,5,41,q,next,"trade",D("target"),D("zone"),D("place"),true,true,true,false,null,lines);
        void Contact(int seq){
            using var s=Open();
            var v=entry.GetProperty("contacts").EnumerateArray().Single(x=>x.GetProperty("identity")[1].GetInt32()==seq);
            int I(int j)=>v.GetProperty("identity")[j].GetInt32();
            var o=Op();
            var a=new S.JobContact("test","10",5,o.Id,q,seq,I(2),I(3),I(4),I(5),0,false,true,true,true,true,false,false);
            Check(s.ObserveJobContact(o,a,(_,_,_)=>a,true)==v.GetProperty("next").GetInt32(),"contact");
        }
        using(var s=Open()){
            s.CreateCharacter(Op(),"GLA");
            var issuer=entry.GetProperty("issuer").GetInt32();
            Check(!s.QuestAccept(Op(),q,issuer).Accepted,"early");
            s.BeforeFirst(Op(),entry.GetProperty("prev").GetInt32(),entry.GetProperty("level").GetInt32());
            Check(s.QuestAccept(Op(),q,issuer).Reason=="class","wrong class");
            var job=entry.GetProperty("job").GetString()!;
            s.GrantUnlockFlag(Op(),entry.GetProperty("flag").GetString()!);
            s.UnlockJob(Op(),job);s.SelectJob(Op(),job);
            s.TestLevel(Op(),entry.GetProperty("level").GetInt32()-1);
            Check(s.QuestAccept(Op(),q,issuer).Reason=="level","low");
            s.TestLevel(Op(),entry.GetProperty("level").GetInt32());
            var a=s.QuestAccept(Op(),q,issuer);
            Check(a.Entry?.AcceptJob==entry.GetProperty("native").GetInt32(),"accept job "+q+" "+a.Reason);
            Check(a.Entry?.Seq==1,"accept "+q+" "+a.Reason);
        }
        using(var s=Open()){
            var snap=s.GetQuestSnapshot(Op());
            int id=entry.GetProperty("native").GetInt32();
            Check(snap.JobId==id && snap.Active.Single().AcceptJob==id,"saved native");
        }
        if(stage==2)Contact(1);
        using(var s=Open()){
            Check(s.ObserveItemProgress(tx,trade,(_,_,_)=>trade,true,true)==-1,"early trade");
            Check(s.ObserveObjectSet(op,e,(_,_,_)=>e,true,true)==next,"collect");
        }
        using(var s=Open()){
            Check(s.ObserveObjectSet(op,e,(_,_,_)=>e,true,true)==next,"retry collect");
            var p=s.GetQuestSnapshot(Op()).Active.Single();
            foreach(var line in d.GetProperty("lines").EnumerateArray())
                Check(p.Counters[line[2].GetString()!]==line[1].GetInt32(),"count");
            foreach(var x in new[]{trade with{Attempt=6},trade with{Lines=lines.Skip(1).ToArray()},trade with{Cancelled=true}}){
                var u=Op();var bad=x with{Token=u.Id};
                Check(s.ObserveItemProgress(u,bad,(_,_,_)=>bad,true,true)==-1,"bad trade");rejected++;
            }
            var off=Op();var skip=trade with{Token=off.Id};
            Check(s.ObserveItemProgress(off,skip,(_,_,_)=>skip,true)==-1,"no bypass");
            tx=Op();trade=trade with{Token=tx.Id};
            Check(s.ObserveItemProgress(tx,trade,(_,_,_)=>trade,true,true)==D("after"),"trade");
        }
        using(var s=Open()){
            Check(s.ObserveItemProgress(tx,trade,(_,_,_)=>trade,true,true)==D("after"),"retry");
            var u=Op();var dup=trade with{Token=u.Id};
            Check(s.ObserveItemProgress(u,dup,(_,_,_)=>dup,true,true)==-1,"dup");
            var p=s.GetQuestSnapshot(Op()).Active.Single();
            Check(p.Seq==D("after") && p.Counters.GetValueOrDefault("UI8BH")==0,"spent");
        }
        if(q==67242){
            int flags=0;
            foreach(int j in order){
                using var s=Open();var u=Op();
                var a=new S.JobInterview("test","10",5,u.Id,q,3,17+j,1014799+j,418,new[]{5918685,5918691,5918692}[j],j+1,flags,flags|(1<<j),true,true,true,true,false);
                flags|=1<<j;
                Check(s.ObserveJobInterview(u,a,(_,_,_)=>a,true)==(flags==7?4:3),"interview");
            }
            using var t=Open();Check(t.QuestTalk(Op(),q,1014577).Accepted,"talk");
        }
        if(q==68120){
            int I(int j)=>entry.GetProperty("pair").GetProperty("identity")[j].GetInt32();
            var u=Op();var v=Op();
            var enemy=new S.JobEnemyReceipt(42,I(12),I(13),101,101,0,1,true,true,true);
            var a=new S.JobPickup("test","10",5,u.Id,q,4,I(2),I(3),I(4),I(5),I(6),true,true,true,0,1,42,enemy);
            var b=new S.JobDelivery(a,v.Id,5,I(7),I(8),I(9),I(10),I(11),I(2),1,0,1,true,true,true);
            using(var s=Open())Check(s.ObserveJobPickup(u,a,(_,_,_)=>a,true)==5,"pickup");
            using(var s=Open())Check(s.ObserveJobDelivery(v,b,(_,_,_)=>b,true)==255,"delivery");
        }else{
            var obj=entry.GetProperty("event");
            int I(int j)=>obj.GetProperty("identity")[j].GetInt32();
            var kills=obj.GetProperty("enemies").EnumerateArray().Select((x,i)=>new S.JobEnemyReceipt(42,x[0].GetInt32(),x[1].GetInt32(),100+i,100+i,i,i+1,true,true,true)).ToArray();
            var u=Op();
            var a=new S.JobObjectEvent("test","10",5,u.Id,42,q,I(1),I(2),I(3),I(4),I(5),I(6),0,true,false,true,true,false,true,kills);
            using var s=Open();
            Check(s.ObserveJobObjectEvent(u,a,(_,_,_)=>a,true)==obj.GetProperty("next").GetInt32(),"event");
        }
        if(q==67599){
            var r=entry.GetProperty("battle").GetProperty("route");
            int I(int j)=>r[j].GetInt32();
            var u=Op();
            var w=new S.JobWin("test","10",5,41,u.Id,q,I(0),I(1),I(2),r[3].GetString()!,I(4),true,true,true,true,true,false);
            var a=new S.ReleasedJobWin(w,5,41,true,false);
            using(var s=Open())Check(s.ObserveDirectJobWin(u,a,(_,_,_)=>a,true)==6,"win");
            Contact(6);
        }
        using(var s=Open()){
            var claim=Op();var result=s.QuestComplete(claim,q,D("npc"),0);
            Check(result.Accepted && result.Cleared,"report "+q+" "+result.Reason);
            Check(s.QuestComplete(claim,q,D("npc"),0).Accepted,"retry claim");
            Check(!s.QuestComplete(Op(),q,D("npc"),0).Accepted,"twice");reports++;
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{fullCatalogFailures,checks,stages,credited,rejected,reports}));
