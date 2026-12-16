// Same synthetic character after 67531. Layer activation, scene dispatch and fade are supplied observations.
void VerifyInquiry32(Func<R> open,int attempt)
{
    void InquiryCheck(bool ok,string why)
    {
        if(!ok)throw new InvalidDataException($"67532 attempt {attempt}: {why}");
    }
    void InquiryNo(QuestOutcome r)=>InquiryCheck(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");
    var path=JsonSerializer.Deserialize<R.Inquiry67532Route>(File.ReadAllText("inquiry32.json"))!;
    InquiryCheck(attempt is >=1 and <=30 && path.Id==67532 && path.Steps.Select(s=>s.Stage).SequenceEqual([0,1,255]),"plan");
    var mistakes=new int[][]{[],[2],[3],[2,3]}[(attempt-1)%4];
    int cancelled=0;
    var k=new R.RouteKey("offline","10",67532,attempt);
    R.RouteLedger? host=null;
    R.Inquiry67532Observation? trace=null;
    R.Inquiry67532Session? current=null;
    R OpenInquiry(){
        var svc=open();
        svc.AttachRouteLedger((o,c,q)=>o==k.Owner && c==k.Actor && q==k.Quest?host:null);
        svc.AttachInquiry67532((x,s)=>x==k && s==host?.Stage?trace:null,x=>x==k?current:null);
        return svc;
    }
    long balance;
    int[] history;
    using(var svc=OpenInquiry()){
        var log=svc.GetQuestSnapshot(Op());
        history=log.Completed.ToArray();
        InquiryCheck(!log.Active.Any() && history.Contains(67531) && !history.Contains(67532),"prior");
        balance=svc.GetInventorySnapshot(Op()).Gil;
    }
    for(int i=0;i<path.Steps.Length;i++){
        var s=path.Steps[i];
        int stage=s.Stage;
        bool talk=stage==1,end=stage==255;
        host=new(k,stage,null,null,null);
        var op=Op();
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),[],[],[]),null,true,true,true,false);
        int? answer=talk?1:null;
        current=talk?new(k,s.Actor,attempt,op.Id,"QST_HeaVna402",true):null;
        var good=new R.Inquiry67532Observation(k,stage,s.Actor,true,true,false,s.Scenes,answer,talk?0:null,talk?1:null,
            talk?true:null,talk?true:null,current,end?true:null,end?true:null);
        using(var svc=OpenInquiry()){
            void Reject(R.Inquiry67532Observation bad){
                trace=bad;InquiryNo(svc.Inquiry67532Visit(op,k,stage,v,bad.Answer,true));
            }
            trace=good;InquiryNo(svc.Inquiry67532Visit(op,k,stage,v,answer));
            foreach(var wrong in new[]{good with {Key=k with {Attempt=99}},good with {Stage=99},
                good with {Actor=s.Actor with {Slot=99}},good with {Active=null},good with {Success=false},
                good with {Cancelled=true},good with {Answer=0},good with {Answer=4},good with {BeforeAL=1},
                good with {AfterAL=0},good with {Reward=false},good with {Completed=false},good with {Scenes=[99]}})
                Reject(wrong);
            if(talk){
                var live=current!;
                foreach(int wrong in mistakes){
                    var fail=Op();
                    current=live with {Event=fail.Id};
                    trace=good with {Session=current,Answer=wrong,Cancelled=true,Success=false,AfterAL=0,WalkOut=false,FadeOut=false};
                    var result=svc.Inquiry67532Visit(fail,k,stage,v,wrong,true);
                    InquiryNo(result);InquiryCheck(result.Reason=="cancelled-answer","wrong cancellation");cancelled++;
                }
                InquiryCheck(svc.GetQuestSnapshot(Op()).Active.Single() is {Quest:67532,Seq:1},"wrong answer advanced");
                current=live;
                Reject(good with {Session=null});Reject(good with {Answer=null});
                Reject(good with {Answer=2});Reject(good with {Answer=3});
                Reject(good with {WalkOut=false});Reject(good with {FadeOut=null});
                Reject(good with {Session=live with {Instance=attempt+1}});
                current=null;Reject(good);
                foreach(var bad in new[]{live with {Layer="QST_HeaVna409"},live with {Active=null},
                    live with {Instance=0},live with {Actor=s.Actor with {Level=5935449}},
                    live with {Key=k with {Attempt=99}},live with {Event="stale"}}){
                    current=bad;Reject(good with {Session=bad});
                }
                current=live;
            }
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Level=5935449}},
                v with {Target=s.Actor with {Area=419}},v with {Cast=v.Cast with {Created=[1]}}})
                InquiryNo(svc.Inquiry67532Visit(op,k,stage,bad,answer,true));
            InquiryCheck(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var ok=svc.Inquiry67532Visit(op,k,stage,v,answer,true);
            InquiryCheck(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==496:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {attempt}/{stage} {ok.Reason} next {ok.Entry?.Seq}");
        }
        using(var svc=OpenInquiry()){
            InquiryCheck(svc.Inquiry67532Visit(op,k,stage,v,answer,true).Accepted,"retry");
            if(talk){
                current=current! with {Instance=attempt+1};
                InquiryNo(svc.Inquiry67532Visit(op,k,stage,v,answer,true));
                var again=Op();
                current=current with {Event=again.Id};trace=good with {Session=current};
                InquiryNo(svc.Inquiry67532Visit(again,k,stage,v,answer,true));
            }else InquiryNo(svc.Inquiry67532Visit(Op(),k,stage,v,answer,true));
            InquiryCheck(svc.GetInventorySnapshot(Op()).Gil==balance+(end?496:0),"gil");
            var log=svc.GetQuestSnapshot(Op());
            InquiryCheck(log.Completed.Order().SequenceEqual((end?history.Append(67532):history).Order()),"saved history");
            InquiryCheck(end?!log.Active.Any():log.Active.Single().Quest==67532 &&
                log.Active.Single().Seq==path.Steps[i+1].Stage,"saved stage");
        }
    }
    InquiryCheck(cancelled==mistakes.Length,"cancelled answers");
}
