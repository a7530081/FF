// Existing patrol-events and multi-talk proposals only, in the disposable Runs build.
void VerifySettlement(Func<R> open, InventorySnapshot before, int gil, int[] options, int pick)
{
    using var svc=open();
    var after=svc.GetInventorySnapshot(Op());
    if(after.Gil-before.Gil!=gil)throw new InvalidDataException("persisted gil");
    foreach(var item in options)
    foreach(bool hq in new[]{false,true})
    {
        int Qty(InventorySnapshot bag)=>bag.Slots.Where(x=>x.ItemId==item && x.Hq==hq).Sum(x=>x.Quantity);
        int delta=item==options[pick] && hq==(item!=5825)?(hq?1:5):0;
        if(Qty(after)-Qty(before)!=delta)throw new InvalidDataException($"reward {item}/{hq}");
    }
}

void VerifyRescue(Func<R> open,int attempt,int permutation,int pick)
{
    var key=new R.RouteKey("offline","10",67123,attempt);
    string order=new[]{"012","021","102","120","201","210"}[permutation];
    void Require(bool ok,string what)
    {
        if(!ok)throw new InvalidDataException($"67123 {order}/{pick} {what}");
    }
    var report=Op();
    var claim=new R.PatrolEvent(key,report.Id,397,4,5856600,-1,1012340,5856583,3,null,true,false,pick,26,true);
    void Reject(R r,R.PatrolEvent e,bool stale=false)
    {
        var op=Op();
        var row=e with {Token=op.Id};
        Require(!r.Patrol(op,row,_=>stale?e:row,true).Accepted,"invalid receipt");
    }
    R.PatrolEvent Death(int j,int count)=>new(key,Op().Id,397,4,5856600,5+j,4377+j,5856587+j,count,null,true,false);
    InventorySnapshot before;
    using(var svc=open())
    {
        before=svc.GetInventorySnapshot(Op());
        foreach(int npc in new[]{1012334,1012404,1012338})
            Require(svc.QuestTalk(Op(),67123,npc).Accepted,$"talk {npc}");
        var op=Op();
        var trigger=new R.PatrolEvent(key,op.Id,397,4,5856600,4,5000000,5856600,0,false,true,false);
        Reject(svc,Death(0,0));
        Reject(svc,trigger with {Range=5856623,Level=5856623});
        Reject(svc,trigger with {PriorFlag=true});
        Require(!svc.Patrol(op,trigger,_=>trigger).Accepted,"default");
        Require(svc.Patrol(op,trigger,_=>trigger,true).Accepted,"trigger");
        Reject(svc,trigger);
    }
    for(int i=0;i<3;i++)
    {
        var row=Death(order[i]-'0',i);
        var op=new Operation(row.Token,key.Owner,key.Actor);
        using(var svc=open())
        {
            Reject(svc,claim);
            Reject(svc,row with {Level=5856623});
            Reject(svc,row with {Key=key with {Attempt=attempt+1}});
            Reject(svc,row with {AL=i+1});
            Reject(svc,row with {Cancelled=true});
            Reject(svc,row,true);
            Require(svc.Patrol(op,row,_=>row,true).Accepted,"receipt");
        }
        using var retry=open();
        Require(retry.Patrol(op,row,_=>throw new Exception(),true).Accepted,"idempotence");
        Reject(retry,row with {AL=i+1});
    }
    using(var svc=open())
    {
        Require(!svc.QuestComplete(Op(),67123,1012340,pick).Accepted,"ordinary completion");
        Reject(svc,claim with {ReportReady=null});
        Reject(svc,claim with {Rescue=null});
        Reject(svc,claim with {Rescue=1});
        Reject(svc,claim with {Choice=4});
        Reject(svc,claim with {Level=0});
        Reject(svc,claim,true);
        Require(svc.QuestAccept(Op(),67124,book.Find(67124)!.IssuerNpc).Reason=="prerequisite","early next");
        Require(svc.GetInventorySnapshot(Op()).Gil==before.Gil,"early payment");
        Require(svc.Patrol(report,claim,_=>claim,true).Cleared,"synthetic report");
    }
    using(var svc=open())
    {
        Require(svc.Patrol(report,claim,_=>throw new Exception(),true).Cleared,"retry report");
        Reject(svc,claim);
    }
    VerifySettlement(open,before,658,[10810,10894,10936,5825],pick);
    using var next=open();
    Require(next.QuestAccept(Op(),67124,book.Find(67124)!.IssuerNpc).Accepted,"67124");
}

void VerifyNorthern(Func<R> open,int answer,int pick)
{
    var path=JsonSerializer.Deserialize<R.NorthernTalkPath>(File.ReadAllText("northern.json"))!;
    var key=new R.RouteKey("offline","10",67127,1+pick+5*(answer-1));
    void Require(bool ok,string why)
    {
        if(!ok)throw new InvalidDataException($"67127 {answer}/{pick} {why}");
    }
    InventorySnapshot before;
    using(var svc=open())before=svc.GetInventorySnapshot(Op());
    foreach(var s in path.Steps.Skip(1))
    {
        bool end=s.Stage==255;
        int? menu=s.Menu==0?null:answer,choice=end?pick:null;
        var visit=new R.SceneVisit(key,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),0,true,true,true,false);
        var good=new R.NorthernTalkObservation(key,s.Stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            end?null:0,null,end?null:false,menu,choice,end?true:null,end?true:null);
        R Attach()
        {
            var svc=open();
            svc.AttachRouteLedger((o,c,q)=>new(key,s.Stage,null,null,null));
            svc.AttachNorthernTalk((x,t)=>good);
            return svc;
        }
        var op=Op();
        using(var svc=Attach())
        {
            void Deny(R.NorthernTalkObservation bad)
            {
                svc.AttachNorthernTalk((x,t)=>bad);
                Require(!svc.NorthernTalkVisit(Op(),key,s.Stage,visit,bad.Answer,bad.Choice,true).Accepted,"incorrect acceptance");
            }
            Deny(good with {Cancelled=true});
            Deny(good with {Scenes=[-1]});
            if(menu!=null)
                foreach(int? bad in new int?[]{null,0,3,4})Deny(good with {Answer=bad});
            if(end)Deny(good with {Choice=5});
        }
        using(var svc=Attach())
        {
            Require(svc.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==67127).Seq==s.Stage,"progress after rejection");
            Require(!svc.NorthernTalkVisit(Op(),key,s.Stage,visit,menu,choice).Accepted,"default");
            var result=svc.NorthernTalkVisit(op,key,s.Stage,visit,menu,choice,true);
            Require(result.Accepted && (end?result.Cleared:result.Entry?.Seq==(s.Stage==1?2:255)),$"stage {s.Stage} {result.Reason}");
        }
        using(var svc=Attach())
        {
            Require(svc.NorthernTalkVisit(op,key,s.Stage,visit,menu,choice,true).Accepted,"retry");
            Require(!svc.NorthernTalkVisit(Op(),key,s.Stage,visit,menu,choice,true).Accepted,"duplicate");
        }
    }
    VerifySettlement(open,before,461,[10698,10740,10782,10866,5825],pick);
}
