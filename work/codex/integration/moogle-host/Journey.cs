using System.Numerics;
using System.Reflection;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;

public static partial class MoogleProbe
{
    readonly record struct Site(string Op,int Npc,int Eobj,int Row,int Scene,Vector3 Point);
    static readonly Site[] Stops=[
        new("accept",1000692,0,1170796,0,new(-258.8083f,-5.7735f,-27.2374f)),
        new("talk",1008275,0,4491746,2,new(180.0334f,-2.2673f,-245.4838f)),
        new("range",0,0,4500856,3,new(-544.0504f,12.72082f,63.53429f)),
        new("talk",1008276,0,4491855,8,new(-542.9019f,11.4248f,62.269f)),
        new("interact",0,2003347,4550125,0,new(-318.6156f,12.2549f,-35.033f)),
        new("talk",1008277,0,4491865,20,new(-317.6576f,12.2303f,-37.3028f)),
        new("interact",0,2003046,4516242,25,new(-318.6237f,12.2529f,-35.05f)),
        new("duty-cleared",0,0,0,0,default)];
    static JsonObject Request(int seq,Action<JsonObject>? change=null)
    {
        long ctx=++next;
        var s=Stops[seq];
        var msg=new JsonObject {["type"]="quest-op",["ctx"]=ctx,["questId"]=Id,["op"]=s.Op,["seq"]=seq,
            ["npc"]=s.Npc,["eobj"]=s.Eobj,["instance"]=s.Row,["scene"]=s.Scene,["choice"]=-1,["result"]=1};
        if(seq==2){msg["listener"]=5000000;msg["levelRow"]=s.Row;}
        if(seq==7)msg["cfcId"]=66;
        change?.Invoke(msg);
        var answer=Act(msg).Single(x=>(string?)x["type"]=="quest-result" && (long?)x["ctx"]==ctx);
        Must((int?)answer["questId"]==Id && answer["reward"]==null && !Read().RewardedQuestIds.Contains(Id),
            $"incorrect response at {seq}");
        return answer;
    }
    static string Active()=>JsonSerializer.Serialize(Read().ClientQuests?.Active.GetValueOrDefault(Id));
    static void Rejected(int seq,string label,Action<JsonObject>? change=null,string? expected=null)
    {
        var before=Active();
        var result=Request(seq,change);
        var reason=(string?)result["reason"];
        Must((bool?)result["accepted"]==false && !string.IsNullOrEmpty(reason) &&
            (expected==null||reason==expected) && Active()==before,$"unexpected {label}: {reason}");
        Proof.Add(new{refused=label,seq,reason});
    }
    static void Advance(int seq)
    {
        Must(Step==(seq==0?-1:seq),"unexpected prior step "+seq);
        var result=Request(seq);
        Must((bool?)result["accepted"]==true && (int?)result["entry"]?["seq"]==seq+1 && Step==seq+1,
            $"step {seq}: {result["reason"]}");
        var s=Stops[seq];
        Record(new{seq,zone=Zone,s.Op,s.Row,s.Npc,s.Eobj,s.Scene,after=Step});
        Rejected(seq,"duplicate "+s.Op);
    }
    static void Journey(DutyHost duty)
    {
        Advance(0);
        Position(Stops[1].Point);
        Advance(1);
        Rejected(2,"wrong zone",expected:"invalid-moogle-site");
        // Test placement only up to the field start. The escort segment uses real movement ticks.
        var point=Stops[2].Point;
        var arrive=typeof(Bridge).GetMethod("ArriveTravel",BindingFlags.NonPublic|BindingFlags.Instance)!;
        Must((bool)arrive.Invoke(host,[152,(double)point.X,(double)point.Y,(double)point.Z,0d,"escort test positioning"])! &&
            Zone==152 && host.CharacterId==actor,"travel to 152");
        host.Drain();
        Act(new JsonObject{["type"]="ready"});
        Position(point);
        Rejected(2,"warning range",m=>{m["instance"]=4500863;m["levelRow"]=4500863;});
        Advance(2);
        Position(Stops[3].Point);
        Must(fields.MoogleEscortView(actor)==null,"pre-existing escort");
        Advance(3);
        var guard=fields.MoogleEscortView(actor)??throw new InvalidDataException("no field escort");
        Must(guard is {Quest:Id,Territory:152,Placement:4515258,BNpcNameId:2358,BNpcBaseId:2482,Health:>0}
             && !Get<bool>(receiver,"moogleAtTarget"),"wrong actor or pre-completed");
        Rejected(4,"claimed arrival",m=>m["arrived"]=true,"invalid-moogle-site");
        Rejected(4,"distant handoff",expected:"invalid-moogle-site");
        Walk(guard.Id);
        Rejected(4,"wrong object",m=>m["eobj"]=2003057,"invalid-moogle-site");
        Rejected(4,"coincident layout",m=>m["instance"]=4517325,"invalid-moogle-site");
        Rejected(4,"client supplied guard",m=>m["actor"]=guard.Id,"invalid-moogle-site");
        Advance(4);
        Must(fields.MoogleEscortView(actor)==null && !fields.MoogleEscortStatus(actor,guard.Id).Alive,
            "escort still registered after contact");
        for(int i=0;i<30 && despawns==0;i++){host.Tick();Drain();}
        Record(new{spawns,moves,despawns,sameActor=shown==guard.Id});
        Must(shown==guard.Id && spawns==1 && moves>0 && despawns==1,"escort projection lifecycle");
        // The two following targets must both be reachable from the arrival point, without warping.
        Advance(5);
        Rejected(6,"nearby unrelated map object",m=>{m["eobj"]=2003057;m["instance"]=4517325;},"invalid-moogle-site");
        Advance(6);
        Must(duty.Catalog.Duties.TryGetValue(66,out var definition) && !duty.CanEnterField(definition) &&
            !duty.Unlocked().Contains(66) && !duty.Cleared.Contains(66),"66 must be known, unserved and locked");
        var step=Active();
        long ctx=++next;
        var answer=Act(new JsonObject{["type"]="duty-op",["ctx"]=ctx,["op"]="register",["cfc"]=66})
            .Single(x=>(string?)x["type"]=="duty-result" && (long?)x["ctx"]==ctx);
        var reason=(string?)answer["reason"];
        Record(new{registration=66,reason,seq=Step});
        Must((bool?)answer["accepted"]==false && reason==DutyHost.FieldRefusal
            && (string?)answer["action"]=="none" && step==Active() && duty.Active==null && !duty.Cleared.Contains(66),"invalid registration stop: "+reason);
        Rejected(7,"unearned duty clear",expected:"moogle-duty-unavailable");
        Rejected(7,"premature report",m=>m["op"]="complete","moogle-duty-unavailable");
        var state=Act(new JsonObject{["type"]="quest-sync"}).Last(x=>(string?)x["type"]=="quest-state");
        Must((int?)state["active"]!.AsArray().Single(x=>(int?)x?["quest"]==Id)!["seq"]==7,"sync differs from stop");
    }
}
