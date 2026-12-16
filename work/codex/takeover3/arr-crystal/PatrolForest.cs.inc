// Forest receipts are simulated. Continue the existing character without seeding a predecessor.
void VerifyForest(Func<R> open,int id,int attempt)
{
    void ForestCheck(bool ok,string why)
    {
        if(!ok)throw new InvalidDataException($"forest {id} attempt {attempt}: {why}");
    }
    ForestCheck(id is 67161 or 67162 or 67164 && attempt is >=1 and <=30,"inputs");
    var p=JsonSerializer.Deserialize<ForestPlan[]>(File.ReadAllBytes("forest.json"))!.Single(x=>x.Id==id);
    ForestCheck(p.Items.Length==(id==67161?5:4) && p.Items.All(x=>x.Id==5825
        ? x.Count==5 && !x.Hq : x.Count==1 && x.Hq),"options");
    int run=attempt-1;
    int pick=run%p.Items.Length;
    var k=new R.RouteKey("offline","10",id,attempt);
    R ForestOpen(){
        var svc=open();
        svc.AttachForestContacts(true);
        return svc;
    }
    InventorySnapshot before;
    int[] completed;
    using(var r=ForestOpen()){
        before=r.GetInventorySnapshot(Op());
        var history=r.GetQuestSnapshot(Op());
        completed=history.Completed.ToArray();
        ForestCheck(!history.Active.Any() && completed.Contains(id-1) && !completed.Contains(id),"prior");
        if(id==67161)ForestCheck(!r.QuestAccept(Op(),67162,1013202).Accepted,"early accept");
    }
    var claim=new R.ForestEvent(k,Op().Id,400,255,p.Slot,p.Npc,p.Level,0,0,0,null,true,false,p.Scene,pick);
    void Reject(R r,R.ForestEvent e,bool stale=false){
        var o=Op();var v=e with {Token=o.Id};
        ForestCheck(!r.ForestVisit(o,v,_=>stale?e:v,true).Accepted,"reject "+v);
    }
    void Credit(R r,R.ForestEvent e,int next){
        var o=new Operation(e.Token,k.Owner,k.Actor);
        Reject(r,e with {Area=398});Reject(r,e,true);Reject(r,e with {Cancelled=true});
        Reject(r,e with {Bit=3});Reject(r,e with {Level=0});
        ForestCheck(!r.ForestVisit(o,e,_=>throw new Exception()).Accepted,"off");
        ForestCheck(r.ForestVisit(o,e,_=>e,true).Entry?.Seq==next,"credit "+e);
        ForestCheck(r.ForestVisit(o,e,_=>throw new Exception(),true).Accepted,"retry");
        Reject(r,e);
    }
    using(var r=ForestOpen()){
        ForestCheck(r.QuestAccept(Op(),id,p.Issuer).Accepted,"accept");
        if(id==67162){
            ForestCheck(!r.QuestTalk(Op(),id,1012759).Accepted,"talk bypass");
            Credit(r,new(k,Op().Id,400,1,3,1012759,5862292,0,0,1,false,true,false),2);
        }
    }
    R.ForestEvent Start(ForestGroup g)=>new(k,Op().Id,400,g.Stage,g.Slot,5000000,g.Range,g.Range,0,g.Bit,false,true,false);
    R.ForestEvent Hit(ForestGroup g,int j,int count)=>Start(g) with {
        Actor=g.Points[j][0],Level=g.Points[j][1],Slot=g.Slot+j+1,Before=count,PriorFlag=null};
    if(id==67162){
        var pattern=new[]{"aAbB","baAB","abAB","abBA","bBaA","baBA"}[run%6];
        int hits=0;
        foreach(char symbol in pattern){
            using var r=ForestOpen();
            var g=p.Groups[char.ToLowerInvariant(symbol)=='a'?0:1];
            var other=p.Groups[g.Bit==1?1:0];
            Reject(r,claim);
            if(char.IsLower(symbol)){
                Reject(r,Hit(g,0,0));Reject(r,Start(g) with {PriorFlag=true});
                Credit(r,Start(g),2);
            }else{
                var h=Hit(g,0,0);
                Reject(r,h with {Level=other.Points[0][1]});Reject(r,h with {Bit=other.Bit});
                Reject(r,h with {Range=other.Range});Reject(r,h with {Key=k with {Attempt=999}});
                Credit(r,h,++hits==2?255:2);
            }
        }
    }else{
        int rank=run%(id==67161?12:24);
        foreach(var g in p.Groups){
            using(var r=ForestOpen()){
                Reject(r,Hit(g,0,0));Reject(r,Start(g) with {PriorFlag=true});
                Credit(r,Start(g),g.Stage);
            }
            var left=Enumerable.Range(0,g.Points.Length).ToList();
            for(int i=0;left.Count>0;i++){
                using var r=ForestOpen();
                int j=left[rank%left.Count];rank/=left.Count;left.Remove(j);
                var h=Hit(g,j,i);
                Reject(r,claim);Reject(r,h with {Level=g.Points[(j+1)%g.Points.Length][1]});
                Reject(r,h with {Key=k with {Attempt=999}});Reject(r,h with {Before=i+1});
                Credit(r,h,left.Count>0?g.Stage:g.Stage==p.Groups.Length?255:g.Stage+1);
                Reject(r,h with {Before=i+1});
            }
        }
    }
    using(var r=ForestOpen()){
        Reject(r,claim with {Scene=0});Reject(r,claim with {Choice=9});
        Reject(r,claim with {Key=k with {Attempt=999}});
        ForestCheck(!r.QuestComplete(Op(),id,p.Npc,pick).Accepted,"claim bypass");
        ForestCheck(r.GetInventorySnapshot(Op()).Gil==before.Gil,"early");
        var o=new Operation(claim.Token,k.Owner,k.Actor);
        var done=r.ForestVisit(o,claim,_=>claim,true);
        ForestCheck(done.Cleared && done.Reward?.Gil==p.Gil,"pay");
        ForestCheck(r.ForestVisit(o,claim,_=>throw new Exception(),true).Cleared,"retry");
    }
    using(var r=ForestOpen()){
        Reject(r,claim);
        var history=r.GetQuestSnapshot(Op());
        ForestCheck(!history.Active.Any() && history.Completed.Order().SequenceEqual(completed.Append(id).Order()),"saved history");
        var same=new Operation(claim.Token,k.Owner,k.Actor);
        ForestCheck(r.ForestVisit(same,claim,_=>throw new Exception(),true).Cleared,"persisted retry");
    }
    VerifySettlement(open,before,p.Gil,p.Items.Select(x=>x.Id).ToArray(),pick);
}
// RECORDS
record ForestPlan(int Id,int Issuer,int Npc,int Level,int Slot,int Scene,int Gil,ForestItem[] Items,ForestGroup[] Groups);
record ForestGroup(int Stage,int Slot,int Range,int Bit,int[][] Points);
record ForestItem(int Id,int Count,bool Hq);
