// Synthetic host receipts adapted from hw-base/branch-contacts/Probe.cs.
void VerifyBranch55(Func<R> open,int id,int attempt,int permutation,int pick)
{
    void BranchCheck(bool ok,string why)
    {
        if(!ok)throw new InvalidDataException($"branch {id} attempt {attempt} order {permutation} choice {pick}: {why}");
    }
    BranchCheck(id is 67155 or 67157 or 67158 && permutation is >=0 and <6 && pick is >=0 and <5,"inputs");
    string order=new[]{"012","021","102","120","201","210"}[permutation];
    var p=JsonSerializer.Deserialize<Branch55Plan[]>(File.ReadAllBytes("branch.json"))!.Single(x=>x.Id==id);
    BranchCheck(p.Items.Length==5 && p.Items.All(x=>x.Count==1) &&
        p.Items.Select(x=>x.Hq).SequenceEqual(new[]{true,true,true,true,false}),"options");
    var k=new R.RouteKey("offline","10",id,attempt);
    R Open()
    {
        var svc=open();
        svc.AttachBranchContacts(true);
        return svc;
    }
    InventorySnapshot before;
    int[] completed;
    using(var r=Open())
    {
        before=r.GetInventorySnapshot(Op());
        var history=r.GetQuestSnapshot(Op());
        completed=history.Completed.ToArray();
        BranchCheck(completed.Contains(id==67155?67154:67155) && !completed.Contains(id) &&
            !history.Active.Any(x=>x.Quest==id),"prerequisite");
    }
    R.BranchVisit V(int s,int a,int l,int slot,int count=0,bool? prior=null)=>new(k,Op().Id,s,
        id==67155 && s<=3?133:400,a,l,slot,count,prior,true,false);
    var claim=V(255,p.Npc,p.Level,p.Slot) with {Scene=p.Scene,Choice=pick};
    void Reject(R r,R.BranchVisit e,bool stale=false){
        var o=Op();
        var v=e with {Event=o.Id};
        BranchCheck(!r.VisitBranch(o,v,_=>stale?e:v,true).Accepted,"denial "+v);
    }
    void Credit(R r,R.BranchVisit e,int next){
        var o=new Operation(e.Event,k.Owner,k.Actor);
        Reject(r,e with {Area=398});Reject(r,e with {Cancelled=true});Reject(r,e,true);
        Reject(r,e with {Level=0});Reject(r,e with {Key=k with {Actor="11"}});
        BranchCheck(!r.VisitBranch(o,e,_=>throw new Exception()).Accepted,"off");
        var got=r.VisitBranch(o,e,_=>e,true);
        BranchCheck(got.Entry?.Seq==next,"credit "+e);
        BranchCheck(r.VisitBranch(o,e,_=>throw new Exception(),true).Accepted,"retry");
        Reject(r,e);
    }
    using(var r=Open()){
        var accepted=r.QuestAccept(Op(),id,p.Issuer);
        BranchCheck(accepted.Accepted && accepted.Entry?.Seq==1,"accept "+accepted.Reason);
        Reject(r,claim);
        if(id==67155){
            var talk=V(1,1012846,5858242,0,0,false);
            BranchCheck(!r.QuestTalk(Op(),id,talk.Actor).Accepted,"talk bypass");
            r.AttachBranchContacts();
            Reject(r,talk);
            r.AttachBranchContacts(true);
            Credit(r,talk,2);
            var prompt=V(2,1000460,3854439,2,0,false) with {Scene=4,Yes=true};
            var movie=V(2,1000460,3854439,2,0,false) with {Scene=5,Movie=821};
            Reject(r,movie);Reject(r,prompt with {Yes=false});Reject(r,prompt with {Level=5908664});
            Credit(r,prompt,2);
        }else if(id==67157){
            var start=V(1,5000000,5864420,0,0,false);
            Reject(r,V(1,4483,5864425,1));Reject(r,start with {Prior=true});
            Credit(r,start,1);
            BranchCheck(!r.QuestEventEnemyKill(Op(),id,5864425,0).Accepted,"event bypass");
        }
    }
    if(id==67155){
        using var r=Open();
        var movie=V(2,1000460,3854439,2,0,false) with {Scene=5,Movie=821};
        Reject(r,movie with {Movie=822});Reject(r,movie with {Key=k with {Attempt=999}});
        Credit(r,movie,3);
        Credit(r,V(3,1012846,5858242,5,0,false),4);
        Credit(r,V(4,1012667,5858228,8,0,false),255);
    }else{
        (int,int)[] points=id==67157?[(4483,5864425),(4483,5864426),(5053,5937954)]:
            [(1015174,5939787),(1012079,5814709),(1012081,5814711)];
        for(int i=0;i<3;i++){
            using var r=Open();
            int j=order[i]-'0';
            var t=V(1,points[j].Item1,points[j].Item2,j+1,i,id==67158 && j==0?false:null);
            Reject(r,t with {Level=points[(j+1)%3].Item2});Reject(r,t with {Before=i+1});
            Credit(r,t,i<2?1:id==67157?255:2);
            Reject(r,t with {Before=i+1});
        }
        if(id==67158){
            using var r=Open();
            Credit(r,V(2,1012083,5814718,5,0,false),3);
            var search=V(3,2005456,5858373,8,0,false) with {Item=2001583,After=1,Action=1};
            BranchCheck(!r.QuestInteract(Op(),id,2005456,5858373,1).Accepted,"search bypass");
            Reject(r,search with {Action=0});Reject(r,search with {After=0});Reject(r,search with {Item=2001579});
            Credit(r,search,255);Reject(r,claim);
        }
    }
    using(var r=Open()){
        if(id==67158){
            var trade=V(255,1012083,5814718,12,1) with {Scene=17,Item=2001583,After=0};
            Reject(r,trade with {Before=0});Reject(r,trade with {After=1});
            Credit(r,trade,255);
        }
        Reject(r,claim with {Choice=5});Reject(r,claim with {Scene=0});
        BranchCheck(!r.QuestComplete(Op(),id,p.Npc,pick).Accepted,"claim bypass");
        BranchCheck(r.GetInventorySnapshot(Op()).Gil==before.Gil,"early");
        var o=new Operation(claim.Event,k.Owner,k.Actor);
        var done=r.VisitBranch(o,claim,_=>claim,true);
        BranchCheck(done.Cleared && done.Reward?.Gil==p.Gil,"pay "+id);
        BranchCheck(r.VisitBranch(o,claim,_=>throw new Exception(),true).Cleared,"retry");
    }
    using(var r=Open())
    {
        Reject(r,claim);
        var history=r.GetQuestSnapshot(Op());
        BranchCheck(!history.Active.Any(x=>x.Quest==id) &&
            history.Completed.Order().SequenceEqual(completed.Append(id).Order()),"completion history");
    }
    VerifySettlement(open,before,p.Gil,p.Items.Select(x=>x.Id).ToArray(),pick,p.Items[pick].Hq);
}
// RECORDS
record Branch55Plan(int Id,int Issuer,int Npc,int Level,int Slot,int Scene,int Gil,Branch55Item[] Items);
record Branch55Item(int Id,int Count,bool Hq);
