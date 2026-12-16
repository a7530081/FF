// Adapted from hw-base/67124-receipts/Probe.cs. The host start receipt must replace a plain acceptance.
void VerifyBattle(Func<R> open,int attempt)
{
    void RequireBattle(bool ok,string where)
    {
        if(!ok)throw new InvalidDataException($"67124 attempt {attempt} {where}");
    }
    var k=new R.RouteKey("offline","10",67124,attempt);
    var ev=new BattleTransition.Event(k,1,2005408,3,"DIRECTOR_RESULT_ID_QUEST_BATTLE_1",111,416,479,500,
        "confirm","victory",true,true,true,false,true,true,null,null);
    var a=new SnowfieldReturn.Visit(k,2,5020000,6,397,5856598,0,500,"victory","back",true,true,true,true,false);
    BattleTransition.Event? current=ev;
    SnowfieldReturn.Ledger? ledger=new(ev,a,false,true,true);
    R.Chain67124? chain=null;
    R.RouteLedger? route=null;
    R Open(){
        var r=open();
        r.AttachRouteLedger((o,c,q)=>route);r.Attach67124(x=>x==k?chain:null);
        r.AttachEvents67124(x=>current,x=>ledger);
        return r;
    }
    long balance;
    using(var r=Open()){
        balance=r.GetInventorySnapshot(Op()).Gil;
        RequireBattle(r.QuestAccept(Op(),67125,1012348).Reason=="prerequisite","early successor");
    }
    var start=new R.Trace67124(k,0,"accept",1012344,5856592,397,null,true,true,true,true,false,true,0,1,0,false,true,null,null,null,null,null);
    var fight=new R.Trace67124(k,1,"victory",2005408,5856593,397,1,true,true,true,true,false,true,3,3,0,false,true,null,null,null,ev,null);
    var back=new R.Trace67124(k,2,"back",5020000,5856598,397,6,true,true,true,true,false,true,8,9,null,null,null,792,null,null,null,a);
    var end=new R.Trace67124(k,255,"reward",1012348,5856624,397,7,true,true,true,true,false,true,10,10,null,null,true,null,true,true,null,null);
    foreach(var e in new[]{start,fight,back,end}){
        var s=e.Stage;
        R.Chain67124 Bind(R.Trace67124 x)=>new(s==0?x:start,s==1?x:s>1?fight:null,s==2?x:s>2?back:null,s==255?x:null);
        route=new(k,s,null,null,null);
        chain=Bind(e);
        var op=new Operation(e.Id,k.Owner,k.Actor);
        void Denied(QuestOutcome result){
            RequireBattle(!result.Accepted && !result.Cleared && result.Reward==null && result.Entry==null,"credited "+s);
        }
        using(var r=Open()){
            Denied(r.Visit67124(op,k,s));Denied(r.Visit67124(op,k with {Attempt=0},s,true));
            Denied(r.Visit67124(op,k with {Actor="11"},s,true));
            chain=null;Denied(r.Visit67124(op,k,s,true));
            void Reject(R.Trace67124 bad){chain=Bind(bad);Denied(r.Visit67124(op,k,s,true));chain=Bind(e);}
            foreach(var x in new[]{e with {Cancelled=true},e with {Key=k with {Attempt=attempt+1}},e with {Area=1},e with {Object=0},
                e with {Category142=null},e with {Active=null},e with {Arrived=false},e with {Success=null},e with {SceneConfirmed=false},
                e with {FirstScene=-1},e with {Level=0},e with {Slot=22},e with {LastScene=-1},e with {Flag=true}})Reject(x);
            if(s==0)Reject(e with {Confirmed=false});
            if(s==1){
                Reject(e with {Object=2005407,Level=5856594,Slot=2});
                current=ev with {Instance=501};Denied(r.Visit67124(op,k,s,true));current=ev;
            }
            if(s==2){
                Reject(e with {Film=791});
                ledger=new(ev,a,true,true,true);Denied(r.Visit67124(op,k,s,true));
                ledger=new(ev,a,false,true,true);
            }
            if(s==255){
                Reject(e with {Object=start.Object,Level=start.Level});
                Reject(e with {Completed=null});Reject(e with {Reward=false});
            }
            chain=Bind(e);

            if(s!=0){
                var alt=Op();
                var changed=e with {Id=alt.Id};
                if(s==1){current=ev with {Result=alt.Id};changed=changed with {Battle=current};}
                if(s==2){
                    changed=changed with {Return=a with {EventId=alt.Id}};
                    ledger=new(ev,changed.Return!,false,true,true);
                }
                chain=Bind(changed) with {Start=start with {Id="absent"}};
                Denied(r.Visit67124(alt,k,s,true));
                current=ev;ledger=new(ev,a,false,true,true);chain=Bind(e);
            }
            if(s==255){
                var alt=Op();
                chain=Bind(e with {Id=alt.Id}) with {Fight=fight with {Battle=ev with {Instance=999}}};
                Denied(r.Visit67124(alt,k,s,true));chain=Bind(e);
            }
            var ok=r.Visit67124(op,k,s,true);
            RequireBattle(ok.Accepted && (s==255?ok.Cleared && ok.Reward?.Gil==1399 && ok.Reward.Exp>0:
                ok.Entry?.Seq==(s==0?1:s==1?2:255)),$"failed {s} {ok.Reason}");
        }
        using(var r=Open()){
            RequireBattle(r.Visit67124(op,k,s,true).Accepted,"retry");
            Denied(r.Visit67124(Op(),k,s,true));
            if(s==255){
                var again=Op();chain=Bind(e with {Id=again.Id});Denied(r.Visit67124(again,k,s,true));
            }
            RequireBattle(r.GetInventorySnapshot(Op()).Gil==balance+(s==255?1399:0),"balance");
            if(s==255)RequireBattle(r.QuestAccept(Op(),67125,book.Find(67125)!.IssuerNpc).Accepted,"next");
        }
    }
}
