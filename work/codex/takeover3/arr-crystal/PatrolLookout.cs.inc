// Continue the same synthetic character from VerifyPeak. Host observations are simulated.
void VerifyLookout(Func<R> open,int attempt,int permutation)
{
    const int id=67154;
    void LookCheck(bool ok,string why)
    {
        if(!ok)throw new InvalidDataException($"67154 attempt {attempt}: {why}");
    }
    void LookNo(QuestOutcome r)=>LookCheck(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");
    LookCheck(permutation is >=0 and <6,"permutation");
    var order=new[]{"012","021","102","120","201","210"}[permutation];
    var key=new R.RouteKey("offline","10",id,attempt+1);
    R.RouteLedger? host=null;
    R.RidgeTrace? trace=null;
    R.Lookout? seen=null;
    R OpenLookout()
    {
        var svc=open();
        svc.AttachRouteLedger((o,c,q)=>o==key.Owner && c==key.Actor && q==id?host:null);
        svc.AttachRidge((k,s)=>k==key && s==trace?.Stage?trace:null);
        svc.AttachLookout((k,op)=>k==key?seen:null);
        return svc;
    }
    long initial;
    int[] completed;
    int lookCount=0;
    using(var svc=OpenLookout())
    {
        var log=svc.GetQuestSnapshot(Op());
        completed=log.Completed.ToArray();
        LookCheck(log.Active.Single() is {Quest:67154,Seq:1} && completed.Contains(67153) && !completed.Contains(id),"peak handoff");
        initial=svc.GetInventorySnapshot(Op()).Gil;
    }
    void Visit(int stage,R.SceneActor target,int[] scenes,R.SceneActor[] bound,int[] made,int[] films,int next){
        bool final=stage==255;
        host=new(key,stage,null,null,null);
        var v=new R.SceneVisit(key,target,new(scenes.Last(),bound,made,[]),0,true,true,true,false);
        var good=new R.RidgeTrace(key,stage,scenes,films,true,true,false,final?null:0,final?null:false,final?true:null,final?true:null);
        var op=Op();
        using(var svc=OpenLookout()){
            trace=good;
            LookNo(svc.RidgeContact(Op(),key,stage,v));
            foreach(var bad in new[]{v with {Target=target with {Level=5858220}},v with {Target=target with {Slot=23}},
                v with {Target=target with {Area=403}},v with {Cancelled=true},v with {Dispatched=false},
                v with {Cast=v.Cast with {Bound=[target]}},v with {Cast=v.Cast with {Created=[1]}}})
                LookNo(svc.RidgeContact(Op(),key,stage,bad,true));
            foreach(var bad in new[]{good with {Key=key with {Attempt=90}},good with {Scenes=[]},good with {Movies=[1]},
                good with {Reward=false},good with {Cleared=false},good with {Dispatched=null},good with {Success=false}}){
                trace=bad;LookNo(svc.RidgeContact(Op(),key,stage,v,true));
            }
            trace=good;
            LookCheck(svc.GetInventorySnapshot(Op()).Gil==initial,"early gil");
            var ack=svc.RidgeContact(op,key,stage,v,true);
            LookCheck(ack.Accepted && (final?ack.Cleared && ack.Reward?.Gil==449:ack.Entry?.Seq==next),"visit "+id+"/"+stage+" "+ack.Reason);
        }
        using(var svc=OpenLookout()){
            LookCheck(svc.RidgeContact(op,key,stage,v,true).Accepted,"retry");
            LookNo(svc.RidgeContact(Op(),key,stage,v,true));
        }
    }
    Visit(1,new(1013195,5864414,400,2),[4],[],[],[],2);
    host=new(key,2,null,null,null);
    for(int j=0;j<3;j++){
        int i=order[j]-'0';
        var good=new R.Lookout(key,2005450+i,5858214+i,400,5+i,50,new[]{"UI8BL","UI8AL","UI8BH"}[i],i+1,false,0,1,j,j+1,true,false);
        var op=Op();
        using(var svc=OpenLookout()){
            seen=null;
            LookNo(svc.RidgeLook(Op(),key,good,true));
            foreach(var bad in new[]{good with {Level=5858220},good with {Field="UI8AH"},good with {Bit=0},
                good with {Area=401},good with {Slot=8},good with {Action=0},good with {PriorFlag=true},good with {After=0},
                good with {AHAfter=0},good with {Confirmed=null},good with {Cancelled=true}}){
                seen=bad;LookNo(svc.RidgeLook(Op(),key,bad,true));
            }
            seen=good;
            LookNo(svc.RidgeLook(Op(),key,good));
            var ack=svc.RidgeLook(op,key,good,true);
            LookCheck(ack.Entry?.Seq==(j==2?255:2),"look "+ack.Reason);
            lookCount++;
        }
        using(var svc=OpenLookout()){
            LookCheck(svc.RidgeLook(op,key,good,true).Accepted,"look retry");
            LookNo(svc.RidgeLook(Op(),key,good,true));
            if(j<2){
                seen=good with {AHBefore=j+1,AHAfter=j+2};
                LookNo(svc.RidgeLook(Op(),key,seen,true));
            }
        }
    }
    Visit(255,new(1012664,5858217,400,11),[16],[],[],[],0);
    using(var svc=OpenLookout())
    {
        var log=svc.GetQuestSnapshot(Op());
        LookCheck(!log.Active.Any() && log.Completed.Order().SequenceEqual(completed.Append(id).Order()),"saved history");
        LookCheck(lookCount==3 && svc.GetInventorySnapshot(Op()).Gil-initial==449,"paid once");
    }
}
