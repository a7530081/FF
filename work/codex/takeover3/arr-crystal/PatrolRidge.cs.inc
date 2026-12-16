// Synthetic arrival, enemies, scene confirmation and menu choices from ridge-events.
// 67146 uses the proposed report object. Its live interaction is still open.
void VerifyRidge(Func<R> open,int attempt)
{
    var cases=JsonSerializer.Deserialize<JsonElement[]>(File.ReadAllText("ridge.json"))!;
    int Number(JsonElement x,string name)=>x.GetProperty(name).GetInt32();
    if(attempt is <1 or >30 || !cases.Select(x=>Number(x,"Id")).SequenceEqual([67145,67146,67147]))
        throw new InvalidDataException("ridge cases");
    foreach(var row in cases)
    {
        var p=new {
            Id=Number(row,"Id"),Issuer=Number(row,"Issuer"),Talk=Number(row,"Talk"),
            Npc=Number(row,"Npc"),Level=Number(row,"Level"),Scene=Number(row,"Scene"),Gil=Number(row,"Gil"),
            Items=row.GetProperty("Items").EnumerateArray().Select(x=>new {
                Id=Number(x,"Id"),Count=Number(x,"Count"),Hq=x.GetProperty("Hq").GetBoolean()
            }).ToArray(),
            Waves=row.GetProperty("Waves").EnumerateArray().Select(w=>new {
                Range=Number(w,"Range"),Stage=Number(w,"Stage"),Slot=Number(w,"Slot"),
                Targets=w.GetProperty("Targets").Deserialize<int[][]>()!
            }).ToArray()
        };
        void RidgeCheck(bool ok,string why)
        {
            if(!ok)throw new InvalidDataException($"{p.Id}/{attempt}: {why}");
        }
        RidgeCheck(p.Items.Length==(p.Id==67146?4:5) && p.Items.All(x=>x.Id==5825
            ? !x.Hq && x.Count==5 : x.Hq && x.Count==1),"items");
        RidgeCheck(p.Waves.Length==(p.Id==67145?0:2),"waves");
        int run=(attempt-1)%(p.Id==67146?16:p.Id==67147?24:5);
        int pick=run%p.Items.Length;
        int? menu=p.Id==67146?run/4+1:null;
        var k=new R.RouteKey("offline","10",p.Id,attempt);
        InventorySnapshot baseline;
        long balance;
        var ticket=Op();
        var last=p.Waves.LastOrDefault();
        var claim=new R.RidgeEvent(k,ticket.Id,398,last==null?2:3,last?.Range??5856636,-1,p.Npc,p.Level,
            last?.Targets.Length??0,null,true,false,pick,p.Scene,true,menu);
        void Reject(R r,R.RidgeEvent e,bool stale=false){
            var o=Op();
            var v=e with {Token=o.Id};
            RidgeCheck(!r.Ridge(o,v,_=>stale?e:v,true).Accepted,"denial "+v);
        }
        void Credit(R r,R.RidgeEvent e,int next){
            var o=new Operation(e.Token,k.Owner,k.Actor);
            Reject(r,e with {Area=397});Reject(r,e with {Cancelled=true});Reject(r,e,true);
            RidgeCheck(!r.Ridge(o,e,_=>throw new Exception()).Accepted,"off");
            var result=r.Ridge(o,e,_=>e,true);
            RidgeCheck(result.Accepted && result.Entry?.Seq==next,"credit "+e);
            RidgeCheck(r.Ridge(o,e,_=>throw new Exception(),true).Accepted,"retry");
            Reject(r,e);
        }
        using(var r=open()){
            baseline=r.GetInventorySnapshot(Op());
            balance=baseline.Gil;
            var accept=r.QuestAccept(Op(),p.Id,p.Issuer);
            RidgeCheck(accept.Accepted,"accept "+accept.Reason);
            if(p.Id==67145){
                var a=new R.RidgeEvent(k,Op().Id,398,1,5856636,2,5020000,5856636,0,false,true,false,Zero:0);
                Reject(r,a with {Zero=1});Reject(r,a with {Zero=null});Reject(r,a with {Level=5912488});
                Credit(r,a,2);
                RidgeCheck(!r.QuestTalk(Op(),p.Id,p.Talk).Accepted,"bypass talk");
                Reject(r,claim);
                var t=new R.RidgeEvent(k,Op().Id,398,2,5856636,3,p.Talk,5856209,0,false,true,false);
                Reject(r,t with {PriorFlag=true});Credit(r,t,2);
            }else RidgeCheck(r.QuestTalk(Op(),p.Id,p.Talk).Accepted,"talk");
        }
        foreach(var w in p.Waves){
            var start=new R.RidgeEvent(k,Op().Id,398,w.Stage,w.Range,w.Slot,5000000,w.Range,0,false,true,false);
            using(var r=open()){
                Reject(r,start with {PriorFlag=true});Reject(r,start with {Range=w.Range+1});
                if(w.Stage==3)Reject(r,start with {Key=k with {Attempt=999}});
                Reject(r,start with {Slot=w.Slot+1,Actor=w.Targets[0][0],Level=w.Targets[0][1],PriorFlag=null});
                Credit(r,start,w.Stage);
            }
            var rest=Enumerable.Range(0,w.Targets.Length).ToList();
            int rank=w.Stage==2?run:(p.Id==67146?run/6:23-run);
            for(int i=0;rest.Count>0;i++){
                using var r=open();
                int j=rest[rank%rest.Count];rank/=rest.Count;rest.Remove(j);
                var x=w.Targets[j];
                var death=start with {Token=Op().Id,Slot=w.Slot+1+j,Actor=x[0],Level=x[1],AL=i,PriorFlag=null};
                Reject(r,claim);Reject(r,death with {Level=w.Targets[(j+1)%w.Targets.Length][1]});
                Reject(r,death with {Key=k with {Attempt=999}});Reject(r,death with {AL=i+1});
                Credit(r,death,rest.Count==0?3:w.Stage);
                Reject(r,death with {AL=i+1});
            }
        }
        using(var r=open()){
            RidgeCheck(!r.QuestComplete(Op(),p.Id,p.Npc,pick).Accepted,"bypass");
            Reject(r,claim with {ReportReady=null});Reject(r,claim with {Scene=0});
            Reject(r,claim with {Choice=9});Reject(r,claim with {Key=k with {Attempt=999}});
            if(p.Id==67146){
                Reject(r,claim with {Actor=2005490});Reject(r,claim with {Actor=1011916});
                Reject(r,claim with {Level=5856591});Reject(r,claim with {Level=5895238});
                Reject(r,claim with {Menu=null});Reject(r,claim with {Menu=5});
            }
            RidgeCheck(r.GetInventorySnapshot(Op()).Gil==balance,"early");
            var done=r.Ridge(ticket,claim,_=>claim,true);
            RidgeCheck(done.Accepted && done.Cleared && done.Reward?.Gil==p.Gil,"pay "+done.Reason);
        }
        using(var r=open()){
            RidgeCheck(r.Ridge(ticket,claim,_=>throw new InvalidDataException("re-read payment"),true).Cleared,"retry payment");
            Reject(r,claim);
            var saved=r.GetQuestSnapshot(Op());
            RidgeCheck(saved.Completed.Contains(p.Id) && !saved.Active.Any(x=>x.Quest==p.Id),"completion");
        }
        VerifySettlement(open,baseline,p.Gil,p.Items.Select(v=>v.Id).ToArray(),pick);
    }
}
