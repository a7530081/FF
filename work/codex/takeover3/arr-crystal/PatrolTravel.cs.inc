// Synthetic travel contacts and arrival receipts. Movie dispatch is not simulated here.
void VerifyTravel(Func<R> open,int id,int attempt)
{
    void TravelCheck(bool ok,string why){
        if(!ok)throw new InvalidDataException($"travel {id} attempt {attempt}: {why}");
    }
    TravelCheck(id is 67165 or 67166 or 67168 or 67173 or 67182 or 67191 or 67192 && attempt is >=1 and <=30,"inputs");
    var p=JsonSerializer.Deserialize<PatrolTravelPlan[]>(File.ReadAllBytes("travel.json"))!.Single(x=>x.Id==id);
    TravelCheck(p.Gil==(id==67165?1014:id==67166?1509:id==67168?845:id==67173?712:id==67182?502:id==67191?792:507),"reward");
    int[] choices=id switch {
        67173=>[10701,10743,10785,10869,5825],
        67191=>[10590,10602,10626,20396,5632],
        67192=>[10608,10596,10620,10668,5682],
        _=>[]
    };
    TravelCheck(p.Items.Select(x=>x.Id).SequenceEqual(choices) &&
        p.Items.All(x=>x.Count==(x.Id==5825?5:1) && x.Hq==(x.Id is not (5825 or 5632 or 5682))),"choices");
    int pick=choices.Length==0?-1:(attempt-1)%choices.Length;
    var k=new R.RouteKey("offline","10",id,attempt);
    R TravelOpen(){
        var svc=open();
        svc.AttachTravelContacts(true);
        return svc;
    }
    R.TravelProof Visit(PatrolTravelPoint x,int count)=>new(k,Op().Id,x.Stage,x.Npc,x.Level,x.Area,x.Slot,
        x.Marker,x.Origin,x.Bit,x.Action,x.Scene,count,x.Bit==0?null:false,true,false,
        x.Npc==5020000 && id!=67168?0:null,x.Stage==255?pick:null);
    var claim=Visit(p.Rows.Last(),0);
    QuestOutcome Send(R r,R.TravelProof e,bool stale=false){
        var o=new Operation(e.Token,k.Owner,k.Actor);
        return r.TravelContact(o,e,_=>stale?null:e,true,e.Action==23?"say":null,e.Action==23?"真理已死":null);
    }
    void Reject(R r,R.TravelProof e,bool stale=false){
        var ack=Send(r,e with {Token=Op().Id},stale);
        TravelCheck(!ack.Accepted && ack.Entry==null && !ack.Cleared && ack.Reward==null,"denial "+e);
    }
    int[] completed;
    InventorySnapshot before;
    long balance;
    using(var r=TravelOpen()){
        var history=r.GetQuestSnapshot(Op());
        completed=history.Completed.ToArray();
        TravelCheck(completed.Contains(id-1) && !completed.Contains(id),"prior");
        before=r.GetInventorySnapshot(Op());
        balance=before.Gil;
        if(id==67165){
            TravelCheck(history.Active.Single() is {Quest:67165,Seq:1},"handoff");
        }else{
            TravelCheck(!history.Active.Any(),"unexpected activity");
            var accept=r.QuestAccept(Op(),id,p.Issuer);
            TravelCheck(accept.Accepted && accept.Entry?.Seq==1,"accept "+accept.Reason);
        }
        Reject(r,claim);
    }
    foreach(var group in p.Rows.Where(x=>x.Stage!=255).GroupBy(x=>x.Stage)){
        var points=group.ToList();
        int rank=(attempt-1)%6;
        for(int i=0;points.Count>0;i++){
            int j=rank%points.Count;rank/=points.Count;
            var x=points[j];points.RemoveAt(j);
            var e=Visit(x,i);
            int next=points.Count>0?group.Key:p.Rows.First(t=>t.Stage>group.Key).Stage;
            using(var r=TravelOpen()){
                var o=new Operation(e.Token,k.Owner,k.Actor);
                TravelCheck(!r.TravelContact(o,e,_=>throw new Exception()).Accepted,"off");
                Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
                Reject(r,e with {Before=i+1});Reject(r,e with {Slot=e.Slot-1});Reject(r,e with {Prior=true});
                Reject(r,e with {Confirmed=null});
                if(i>0 || group.Key>1)Reject(r,e with {Key=k with {Attempt=999}});
                if(x.Action==23){
                    TravelCheck(!r.TravelContact(o,e,_=>e,true,"party","真理已死").Accepted,"wrong channel");
                    TravelCheck(!r.TravelContact(o,e,_=>e,true,"say","真理已死 ").Accepted,"wrong words");
                    Reject(r,e with {Action=0});
                    Reject(r,e with {Marker=x.Marker==5864003?5917337:5864003});
                    Reject(r,e with {Level=x.Level==5863980?5917327:5863980});
                }
                if(id==67191){
                    Reject(r,e with {Area=x.Origin});
                    Reject(r,e with {Origin=x.Area});
                }
                if(x.Action==5){
                    Reject(r,e with {Action=0});
                    Reject(r,e with {Action=22});
                    Reject(r,e with {Slot=6});
                }
                if(x.Marker!=0){
                    Reject(r,e with {Marker=0});
                    Reject(r,e with {Origin=0});
                }
                if(x.Npc==5020000){
                    Reject(r,e with {Zero=id==67168?0:null});
                    Reject(r,e with {Zero=x.Stage});
                }else{
                    Reject(r,e with {Level=x.Marker});
                    TravelCheck(r.QuestTalk(Op(),id,x.Npc).Reason=="travel-proof-required","talk bypass");
                }
                var answer=Send(r,e);
                TravelCheck(answer.Accepted && answer.Entry?.Seq==next,"step "+e+" "+answer.Reason);
            }
            using(var r=TravelOpen()){
                TravelCheck(Send(r,e,true).Accepted,"retry");
                Reject(r,e);Reject(r,e with {Before=i+1});
                var saved=r.GetQuestSnapshot(Op());
                TravelCheck(saved.Active.Single().Quest==id && saved.Active.Single().Seq==next &&
                    saved.Completed.Order().SequenceEqual(completed.Order()),"saved stage");
                TravelCheck(r.GetInventorySnapshot(Op()).Gil==balance,"early payment");
            }
        }
    }
    using(var r=TravelOpen()){
        Reject(r,claim with {Scene=0});Reject(r,claim with {Choice=9});
        Reject(r,claim with {Key=k with {Attempt=999}});
        TravelCheck(r.QuestComplete(Op(),id,claim.Npc,pick).Reason=="travel-proof-required","completion bypass");
        TravelCheck(r.GetInventorySnapshot(Op()).Gil==balance,"early");
        var result=Send(r,claim);
        TravelCheck(result.Cleared && result.Reward?.Gil==p.Gil,"pay "+result.Reason);
    }
    using(var r=TravelOpen()){
        TravelCheck(Send(r,claim,true).Cleared,"payment retry");
        Reject(r,claim);
        var history=r.GetQuestSnapshot(Op());
        TravelCheck(!history.Active.Any() && history.Completed.Order().SequenceEqual(completed.Append(id).Order()),"saved history");
        TravelCheck(r.GetInventorySnapshot(Op()).Gil==balance+p.Gil,"gil");
    }
    if(pick>=0)VerifySettlement(open,before,p.Gil,choices,pick,p.Items[pick].Hq);
}
// RECORDS
record PatrolTravelItem(int Id,int Count,bool Hq);
record PatrolTravelPlan(int Id,int Issuer,int Gil,PatrolTravelItem[] Items,PatrolTravelPoint[] Rows);
record PatrolTravelPoint(int Stage,int Npc,int Level,int Area,int Slot,int Marker,int Origin,int Bit,int Action,int Scene);
