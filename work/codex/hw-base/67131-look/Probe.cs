#nullable enable
using System.Text.Json;
using L=Reimagined.Runs.CloudLookout67131;
int checks=0,denied=0,accepted=0;
void Check(bool got,bool want){
    if(got!=want)throw new InvalidDataException($"67131 case {checks}");
    checks++; if(want)accepted++; else denied++;
}
L.Point[] points=[new(0,401,2005418,5857954,5936139),new(1,401,2005419,5857955,5936140)];
// Both directions are synthetic: no assertion that either order is native.
foreach(int stage in new[]{1,2})
foreach(int action in new[]{41,50}){
    var k=new L.Key("offline","10",5,67131,stage,$"op-{stage}-{action}");
    var p=points[stage-1];
    var e=new L.Receipt(k,p,action,19,true,true,true,true,true,false);
    var b=new L.Binding(k,p,action,"host-proof",true);
    var h=new L.Ledger(b,e,false);
    L.Ledger? Read(string owner,string actor)=>owner=="offline" && actor=="10"?h:null;
    Check(L.Accept(k,e,Read),false);
    Check(L.Accept(k,e,Read,true),true);
    Check(L.Accept(k,null,Read,true),false);
    Check(L.Accept(k,e,null,true),false);
    Check(L.Accept(k,e,(_,_)=>null,true),false);
    foreach(var bad in new[]{h with {Consumed=true},h with {Consumed=null},
        h with {Current=e with {Serial=18}},h with {Current=e with {Action=91-action}},
        h with {Current=e with {Route=k with {Attempt=4}}},h with {Bound=null!}})
        Check(L.Accept(k,e,(_,_)=>bad,true),false);
    foreach(var bad in new[]{b with {Route=k with {Stage=3-stage}},b with {Route=k with {Operation="old"}},
        b with {Target=points[2-stage]},b with {Action=91-action},b with {Verified=null},b with {Verified=false},
        b with {BindingId=""},b with {BindingId=k.Operation}})
        Check(L.Accept(k,e,(_,_)=>h with {Bound=bad},true),false);
    foreach(var bad in new[]{p with {Slot=1-p.Slot},p with {Area=455},p with {Base=points[2-stage].Base},
        p with {Level=p.TodoArea},p with {Level=points[2-stage].Level},p with {TodoArea=points[2-stage].TodoArea},
        p with {TodoArea=5905332},points[2-stage]})
        Check(L.Accept(k,e with {Target=bad},(_,_)=>new(b with {Target=bad},e with {Target=bad},false),true),false);
    foreach(var bad in new[]{k with {Quest=67130},k with {Stage=0},k with {Stage=3},k with {Attempt=0},
        k with {Operation=""},k with {Owner=""},k with {Actor=""}})
        Check(L.Accept(bad,e with {Route=bad},(_,_)=>new(b with {Route=bad},e with {Route=bad},false),true),false);
    foreach(var bad in new[]{e with {Serial=0},e with {Action=22},e with {Action=0},e with {Active=null},
        e with {Active=false},e with {Inside=null},e with {Inside=false},e with {InReach=false},e with {InReach=null},
        e with {Dispatched=false},e with {Dispatched=null},e with {Succeeded=false},e with {Succeeded=null},
        e with {Cancelled=true},e with {Cancelled=null},e with {Route=k with {Attempt=6}},e with {Route=k with {Actor="x"}}})
        Check(L.Accept(k,bad,(_,_)=>new(b with {Action=bad.Action},bad,false),true),false);
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,accepted}));
