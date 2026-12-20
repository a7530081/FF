using System.Numerics;
using System.Reflection;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;

public static partial class DawnProbe
{
    readonly record struct Site(int Territory,int Npc,int Layout,int Scene);
    static void Position(Vector3 p)=>Act(new JsonObject {["type"]="pos",["x"]=(double)p.X,
        ["y"]=(double)p.Y,["z"]=(double)p.Z,["rot"]=0.0});
    static void Stand(Site site,float horizontalOffset=0)
    {
        using var table=JsonDocument.Parse(File.ReadAllBytes(Assets($"npcs/{site.Territory}.json")));
        var npc=table.RootElement.GetProperty("npcs").EnumerateArray().Single(p=>
            p.GetProperty("enpcBaseId").GetInt32()==site.Npc && p.GetProperty("instanceId").GetInt32()==site.Layout);
        var coords=npc.GetProperty("position");
        var point=new Vector3(coords[0].GetSingle(),coords[1].GetSingle(),coords[2].GetSingle());
        if (Zone!=site.Territory)
        {
            Must(!host.Auto && !host.InDuty && !fields.InQuestBattle(actor),"busy fixture");
            int from=Zone;
            var arrive=typeof(Bridge).GetMethod("ArriveTravel",BindingFlags.NonPublic|BindingFlags.Instance)!;
            Must((bool)arrive.Invoke(host,[site.Territory,(double)point.X,(double)point.Y,(double)point.Z,0d,"dawn test position"])! &&
                Zone==site.Territory && host.CharacterId==actor,$"test positioning {from} -> {site.Territory}");
            Drain(); Ready();
            Proof.Add(new {placementAssist=true,from,to=Zone});
        }
        Position(point+new Vector3(horizontalOffset,0,0));
    }
    static JsonObject Quest(string op,int q,int seq,Site site,int choice=-1,bool cancel=false,int item=2002997,int ret=1,
        Action<JsonObject>? mismatch=null)
    {
        long ctx=++index;
        var ask=new JsonObject {["type"]="quest-op",["ctx"]=ctx,["op"]=op,["questId"]=q,
            ["seq"]=seq,["npc"]=site.Npc,["scene"]=site.Scene,["instance"]=site.Layout,
            ["choice"]=choice,["cancelled"]=cancel,["result"]=ret};
        if (op=="range") ask["listener"]=5000000;
        if (op=="hand-over")
        {
            ask["eventItem"]=item;
            ask["items"]=new JsonArray(new JsonObject {["eventItemId"]=item,["count"]=1});
            ask["raw"]=new JsonArray(ret);
        }
        mismatch?.Invoke(ask);
        var answer=Act(ask).Single(x=>(long?)x["ctx"]==ctx && (string?)x["type"]=="quest-result");
        Console.WriteLine($"quest {Zone} {op} {q} {seq} {site.Npc} {site.Layout} {site.Scene} {Ok(answer)} {answer["reason"]}");
        Must((int?)answer["questId"]==q,"wrong response");
        if(Ok(answer)) Proof.Add(new {op,q,seq,site.Npc,site.Layout,site.Scene,zone=Zone,next=Step(q)});
        return answer;
    }
    static void Deny(string label,string op,int q,int seq,Site site,int choice=-1,bool cancel=false,int item=2002997,int ret=1,
        Action<JsonObject>? mismatch=null)
    {
        var before=Snapshot(Read());
        var receipt=Quest(op,q,seq,site,choice,cancel,item,ret,mismatch);
        Must(!Ok(receipt) && receipt["reward"]==null && Snapshot(Read())==before,"unexpected change or acceptance "+label);
        if(mismatch!=null) Must((string?)receipt["reason"]=="invalid-dawn-site","wrong source reason "+label);
        Proof.Add(new {rejected=label,q,seq,reason=(string?)receipt["reason"],sourceCheck=mismatch!=null});
    }
    static JsonObject StepAt(string op,int q,int seq,Site site,int next)
    {
        Must(Step(q)==(seq==0?-1:seq),"start step "+q);
        if(strict && Zone!=site.Territory) Deny("wrong zone "+q,op,q,seq,site);
        if(strict && op=="accept")
        {
            Stand(site,7);
            Deny("distant actor "+q,op,q,seq,site);
        }
        Stand(site);
        if(strict || q==69410)
        {
            Deny("wrong layout "+q,op,q,seq,site with {Layout=site.Layout+1});
            Deny("wrong scene "+q,op,q,seq,site with {Scene=site.Scene+90});
            Deny("cancel "+q,op,q,seq,site,cancel:true);
        }
        var response=Quest(op,q,seq,site);
        Must(Ok(response) && Step(q)==next && (int?)response["entry"]?["seq"]==next,
            $"{q} {seq} {op} Failed {response["reason"]} got {Step(q)} expected {next}");
        Deny("duplicate "+op+" "+q,op,q,seq,site);
        return response;
    }
    static void Chase()
    {
        const int q=69410;
        StepAt("accept",q,0,new(212,1006693,4497337,0),1);
        StepAt("talk",q,1,new(212,1007722,4497327,2),2);
        StepAt("talk",q,2,new(137,1006273,4258385,3),3);
        Site a=new(137,1006309,4258213,5), b=new(137,1006306,4258196,6);
        var first=StepAt("talk",q,3,reverse?b:a,3);
        Must((int?)first["entry"]?["counters"]?["chaseMask"]==(reverse?2:1),"interview mask");
        Checkpoint("first-interview",q,3);
        StepAt("talk",q,3,reverse?a:b,4);
        StepAt("talk",q,4,new(137,1006305,4258062,7),5);
        Site trigger=new(137,0,8308399,8), rescue=new(137,1007738,4500963,13);
        Deny("out of range","range",q,5,trigger);
        Vector3 center=new(26.9982f,54.1066f,486.1799f);
        Position(center+new Vector3(5.5f,0,5.5f));
        Deny("outside cylinder","range",q,5,trigger);
        Position(center);
        Deny("marker is not range","range",q,5,trigger with {Layout=4500972});
        if(strict)
        {
            Deny("range from other zone","range",q,5,trigger,mismatch:m=>m["territory"]=212);
            Deny("range from duty","range",q,5,trigger,mismatch:m=>m["cfcId"]=15);
            Deny("range with battle result","range",q,5,trigger,mismatch:m=>m["won"]=true);
        }
        Must(fields.QuestMonsters(actor).Count==0,"spawn before range");
        Must(Ok(Quest("range",q,5,trigger)) && Step(q)==5,"range offer");
        Deny("repeat trigger","range",q,5,trigger);
        Deny("without battlefield defeat","talk",q,6,rescue);
        Checkpoint("before-defeat",q,5);
        Reboot("before-defeat",q,5);
        Fight();
        Checkpoint("after-defeat",q,6);
        StepAt("talk",q,6,rescue,255);
        Report(q,new(137,1007752,4497680,14));
    }
    static void Fight()
    {
        var enemy=fields.QuestMonsters(actor).Single();
        Must(QuestHost.TryEventIdentity(enemy.Id,out var q,out var seq,out var row) &&
            (q,seq,row,enemy.BNpcNameId)==(69410,5,4500980,687),"bad chase actor");
        Position(new(24.234f,53.235f,487.526f));
        var before=fields.KillEvents.Count;
        Drive(true);
        int updates=0,ticks=0;
        while (ticks<10800 && updates==0)
        {
            host.Tick();
            ticks++;
            updates+=Drain().Count(x=>(string?)x["type"]=="quest-update" &&
                (int?)x["entry"]?["quest"]==69410 && (int?)x["entry"]?["seq"]==6);
        }
        Drive(false);
        var confirmed=fields.KillEvents.Skip(before).Where(k=>k.MonsterId==enemy.Id).ToArray();
        Must(updates==1 && Step(69410)==6 && confirmed is [{TerritoryId:137,BNpcNameId:687}] &&
            fields.QuestMonsters(actor).Count==0,$"kill evidence: {updates} updates, {confirmed.Length} credited, stage {Step(69410)} at {ticks}");
        Must(long.TryParse(enemy.Id[(enemy.Id.LastIndexOf('.')+1)..],out var life) && life>0,"missing actor life");
        Proof.Add(new {battle=69410,enemy.Id,row,enemy.BNpcNameId,life,confirmed[0].Generation,ticks,updates});
        Status.WriteLine($"PASS 69410 actual host kill {enemy.Id} after {ticks} ticks");
    }
    static void Later(Func<Bridge,Bridge>? reconnect)
    {
        Site sands=new(212,1006693,4497337,4), desk=new(156,1006530,4264514,4), house=new(132,1000168,1141151,6);
        StepAt("accept",69411,0,new(137,1007739,4497684,0),255);
        if(strict) Deny("cross-zone report","complete",69411,255,sands,0);
        Report(69411,sands);
        StepAt("accept",69412,0,sands with {Scene=0},1);
        StepAt("talk",69412,1,sands with {Scene=3},255);
        if(strict)
        {
            Stand(desk,7);
            Deny("distant trade","hand-over",69412,255,desk);
        }
        Stand(desk);
        Deny("unconfirmed handover","complete",69412,255,desk with {Scene=5},0);
        Deny("wrong handover recipient","hand-over",69412,255,sands);
        if(strict)
        {
            Deny("cancelled trade","hand-over",69412,255,desk,ret:0);
            Deny("wrong event item","hand-over",69412,255,desk,item:2002998);
            Deny("reward is not a handover","hand-over",69412,255,desk with {Scene=5});
            // Keep a valid scene, location and result. Vary one source at a time.
            void WrongTrade(string label,Action<JsonObject> change)=>
                Deny(label,"hand-over",69412,255,desk,mismatch:change);
            WrongTrade("other placement",m=>m["instance"]=4264515);
            WrongTrade("other territory",m=>m["territory"]=212);
            WrongTrade("different receipt item",m=>m["items"]![0]!["eventItemId"]=2002998);
            WrongTrade("double receipt",m=>m["items"]![0]!["count"]=2);
            WrongTrade("cancelled receipt",m=>m["raw"]![0]=0);
            WrongTrade("non-event inventory slot",m=>m["slot"]=0);
            WrongTrade("non-event inventory container",m=>m["container"]=0);
            WrongTrade("extra item source",m=>m["items"]!.AsArray().Add(new JsonObject {["eventItemId"]=2002997,["count"]=1}));
        }
        var trade=Quest("hand-over",69412,255,desk);
        Must(Ok(trade) && Step(69412)==255,"handover failed");
        bool visible=(int?)trade["entry"]?["reportTradeConfirmed"]==desk.Npc;
        Must(Read().ClientQuests!.Active[69412].ReportTradeConfirmed==desk.Npc,"missing handover marker");
        Checkpoint("trade-confirmed",69412,255);
        Reboot("trade-confirmed",69412,255);
        if(reconnect!=null) ReconnectTrade(reconnect);
        Proof.Add(new {handover=69412,delivered=2002997,acknowledged=visible});
        if(strict)
        {
            Must(visible && runs.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==69412).ReportTradeConfirmed==desk.Npc,
                "handover missing from quest response or state");
            Deny("duplicate handover","hand-over",69412,255,desk);
            Deny("handover is not a reward","complete",69412,255,desk,0);
            Stand(desk);
            Deny("report from other territory","complete",69412,255,desk with {Scene=5},0,mismatch:m=>m["territory"]=212);
            Deny("report with event item","complete",69412,255,desk with {Scene=5},0,mismatch:m=>m["eventItem"]=2002997);
            Deny("report from duty","complete",69412,255,desk with {Scene=5},0,mismatch:m=>m["cfcId"]=15);
        }
        Report(69412,desk with {Scene=5});
        StepAt("accept",69413,0,desk with {Scene=0},1);
        StepAt("talk",69413,1,new(140,1003785,3985698,2),2);
        StepAt("talk",69413,2,sands,255);
        Report(69413,house);
        StepAt("accept",66725,0,house with {Scene=0},1);
        StepAt("talk",66725,1,new(205,1003027,3877984,2),255);
        Report(66725,new(133,1000692,1170796,8));
    }
}
