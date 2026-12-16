// Two synthetic lookout events, then battle and return receipts on the same character.
void VerifyWatch(Func<R> open,int attempt)
{
    void WatchCheck(bool ok,string why){
        if(!ok)throw new InvalidDataException($"67180 attempt {attempt}: {why}");
    }
    WatchCheck(attempt is >=1 and <=30,"attempt");
    var k=new R.RouteKey("offline","10",67180,attempt);
    var first=new BattleTransition.Look(5010000,2,401,5859631,22,true,true,0,false);
    var second=first with {Slot=7,Range=5859634};
    var ev=new BattleTransition.Event(k,2,0,10,"DIRECTOR_RESULT_ID_QUEST_BATTLE_1",107,401,461,500,
        "watch80-confirm","watch80-victory",true,true,true,false,true,true,null,second);
    var back=new R.Return67180(k,500,"watch80-victory","watch80-home",401,true,true,false);
    BattleTransition.Event? current=ev;
    R.Return67180? arrival=back;
    R.Chain67180? chain=null;
    R.RouteLedger? route=null;
    R WatchOpen(){
        var r=open();
        r.AttachRouteLedger((o,c,q)=>route);r.Attach67180(x=>x==k?chain:null,x=>current,x=>arrival);
        return r;
    }
    int[] prior;
    long balance;
    using(var r=WatchOpen()){
        var history=r.GetQuestSnapshot(Op());
        prior=history.Completed.ToArray();
        WatchCheck(!history.Active.Any() && prior.Contains(67179) && !prior.Contains(67180),"prior");
        balance=r.GetInventorySnapshot(Op()).Gil;
    }
    var start=new R.Trace67180(k,0,"watch80-accept",1013085,5858428,401,null,true,true,true,true,false,true,
        0,1,0,false,true,null,null,null,null,null,null);
    var search=new R.Trace67180(k,1,"watch80-first",5010000,5859631,401,2,true,true,true,true,false,true,
        4,4,0,false,null,null,null,first,"watch80-look-one",null,null);
    var fight=new R.Trace67180(k,2,"watch80-victory",5010000,5859634,401,7,true,true,true,true,false,true,
        10,10,0,false,true,null,null,second,"watch80-look-two",ev,null);
    var end=new R.Trace67180(k,255,"watch80-reward",1013089,5858838,401,12,true,true,true,true,false,true,
        17,17,null,null,true,true,true,null,null,null,back);
    foreach(var e in new[]{start,search,fight,end}){
        var s=e.Stage;
        R.Chain67180 Bind(R.Trace67180 x)=>new(s==0?x:start,s==1?x:s>1?search:null,s==2?x:s>2?fight:null,s==255?x:null);
        route=new(k,s,null,null,null);
        chain=Bind(e);
        var op=new Operation(e.Id,k.Owner,k.Actor);
        void WatchNo(QuestOutcome result){
            WatchCheck(!result.Accepted && !result.Cleared && result.Reward==null && result.Entry==null,"credited "+s);
        }
        using(var r=WatchOpen()){
            WatchNo(r.Visit67180(op,k,s));WatchNo(r.Visit67180(op,k with {Attempt=0},s,true));
            WatchNo(r.Visit67180(op,k with {Actor="11"},s,true));
            chain=null;WatchNo(r.Visit67180(op,k,s,true));
            void Reject(R.Trace67180 bad){chain=Bind(bad);WatchNo(r.Visit67180(op,k,s,true));chain=Bind(e);}
            foreach(var x in new[]{e with {Cancelled=true},e with {Key=k with {Attempt=99}},e with {Area=1},e with {Object=0},
                e with {Category142=null},e with {Active=null},e with {Arrived=false},e with {Success=null},e with {SceneConfirmed=false},
                e with {FirstScene=-1},e with {Level=0},e with {Slot=22},e with {LastScene=-1},e with {Flag=true}})Reject(x);
            if(s==0)Reject(e with {Confirmed=false});
            if(s is 1 or 2){
                var look=e.Look!;
                Reject(e with {Look=null});Reject(e with {ActionId=""});Reject(e with {ActionId=start.Id});
                int generic=s==1?1:6,marker=s==1?5859635:5859638;
                Reject(e with {Slot=generic,Look=look with {Slot=generic}});
                Reject(e with {Level=marker,Look=look with {Range=marker}});
                foreach(var bad in new[]{look with {Listener=5020000},look with {Slot=0},look with {Area=461},
                    look with {Range=marker},look with {Emote=1},look with {Active=null},look with {Inside=false},
                    look with {AL=null},look with {AL=1},look with {Flag=true}})Reject(e with {Look=bad});
            }
            if(s==2){
                Reject(e with {Confirmed=false});Reject(e with {ActionId="watch80-look-one"});
                Reject(e with {Battle=ev with {Trigger=first}});
                current=ev with {Instance=501};WatchNo(r.Visit67180(op,k,s,true));current=ev;
            }
            if(s==255){
                Reject(e with {Completed=null});Reject(e with {Reward=false});Reject(e with {Return=null});
                foreach(var bad in new[]{back with {Consumed=true},back with {Arrived=false},back with {AfterVictory=null},
                    back with {Instance=501},back with {WinId="old"},back with {ArrivalId="watch80-look-one"},
                    back with {Area=461},back with {Key=k with {Attempt=99}}}){
                    arrival=bad;Reject(e with {Return=bad});
                }
                arrival=null;WatchNo(r.Visit67180(op,k,s,true));arrival=back;
                current=null;WatchNo(r.Visit67180(op,k,s,true));current=ev;
            }
            chain=Bind(e);
            if(s!=0){
                var alt=Op();var changed=e with {Id=alt.Id};
                if(s==2){current=ev with {Result=alt.Id};changed=changed with {Battle=current};}
                chain=Bind(changed) with {Start=start with {Id="absent"}};
                WatchNo(r.Visit67180(alt,k,s,true));current=ev;chain=Bind(e);
            }
            if(s==2){
                foreach(var invalid in new[]{ev with {Cancelled=true},ev with {Won=false},ev with {Completed=null},
                    ev with {Content=106},ev with {Instance=0},ev with {Area=401},ev with {Cfc=400},
                    ev with {Confirmed=null},ev with {Scene=4}}){
                    var alt=Op();current=invalid with {Result=alt.Id};
                    chain=Bind(e with {Id=alt.Id,Battle=current});WatchNo(r.Visit67180(alt,k,s,true));
                }
                current=ev;chain=Bind(e);
            }
            if(s==255){
                var alt=Op();current=ev with {Instance=999};arrival=back with {Instance=999};
                chain=Bind(e with {Id=alt.Id,Return=arrival}) with {Fight=fight with {Battle=current}};
                WatchNo(r.Visit67180(alt,k,s,true));current=ev;arrival=back;chain=Bind(e);
            }
            var ok=r.Visit67180(op,k,s,true);
            WatchCheck(ok.Accepted && (s==255?ok.Cleared && ok.Reward?.Gil==595 && ok.Reward.Exp>0:
                ok.Entry?.Seq==(s==0?1:s==1?2:255)),$"failed {s} {ok.Reason}");
        }
        using(var r=WatchOpen()){
            WatchCheck(r.Visit67180(op,k,s,true).Accepted,"retry");
            WatchNo(r.Visit67180(Op(),k,s,true));
            if(s==255){
                var again=Op();chain=Bind(e with {Id=again.Id});WatchNo(r.Visit67180(again,k,s,true));
            }
            WatchCheck(r.GetInventorySnapshot(Op()).Gil==balance+(s==255?595:0),"balance");
            var saved=r.GetQuestSnapshot(Op());
            WatchCheck(saved.Completed.Order().SequenceEqual((s==255?prior.Append(67180):prior).Order()),"history");
            WatchCheck(s==255?!saved.Active.Any():saved.Active.Single().Quest==67180 &&
                saved.Active.Single().Seq==(s==0?1:s==1?2:255),"saved sequence");
        }
    }
}
