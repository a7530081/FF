using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;
using Reimagined.Server;

internal sealed partial class PurchaseCheck
{
    // Parse the launcher's actual resolved profile. Do not supplement it with
    // convenience options, trial grants or an observation-only duty catalog.
    static Dictionary<string,string> LoadProfile(string output)
    {
        var file=Path.Combine(output,"thunder-profile.log");
        var options=JsonSerializer.Deserialize<Dictionary<string,string>>(File.ReadAllText(file))!;
        var expected=new Dictionary<string,string>
        {
            ["OF_QUEST_TRIAL"]="69421",["OF_QUEST_LOCK_INTERIM"]="0",["OF_QUEST_CUTSCENE_FLAGS"]="0",
            ["OF_QUEST_BATTLE"]="instance",["OF_DUTY_WIRE"]="spawnid,acs-late,finder,finder-929,finder-only-77"
        };
        foreach(var name in new[]{"DUTY","DUTY_COMBAT","DUTY_THUNDER_TRIAL","EXPANSION_TERRAIN",
            "QUEST_RANGE","QUEST_RANGE_FALLBACK","OPENING","SCENES_NEW","QUEST_INTRO","QUEST_SCENE_FLAGS",
            "QUEST_VARS","QUEST_ALLOW_HANDOVER","QB_PROMPT"})
            expected.Add("OF_"+name,"1");
        Need(expected.Count==options.Count && expected.All(x=>options.GetValueOrDefault(x.Key)==x.Value),
             "unexpected thunder-check settings");
        options.Add("OF_ARR_PROFILE","thunder-check");
        return options;
    }

    int TestGate(string job,string dir,int itemLevel)
    {
        Need(!Environment.GetEnvironmentVariables().Keys.OfType<string>().Any(k=>k.StartsWith("OF_")),
             job+" inherited client options");
        foreach (var (key,value) in profile) Environment.SetEnvironmentVariable(key,value);
        try { return EnterWithBridge(job,dir,itemLevel); }
        finally { foreach(var key in profile.Keys) Environment.SetEnvironmentVariable(key,null); }
    }

    int EnterWithBridge(string job,string dir,int itemLevel)
    {
        var ids=QuestTrial.FromEnvironment();
        Need(ids is [69421],job+" quest enrollment");
        using var bridge=new Bridge(new Args(root,dir,0,152,false,0,false,"Gear Test",false)
            {ExplicitTerritory=true}) {QuestTrialIds=ids};
        bridge.Load();
        bridge.Drain();
        JsonObject Ask(string request,string response,JsonObject? body=null)
        {
            long ctx=++serial;
            body??=new();
            body["type"]=request;
            body["ctx"]=ctx;
            bridge.Handle(body);
            var rows=bridge.Drain().Select(line=>JsonNode.Parse(line)!.AsObject()).ToArray();
            var row=rows.SingleOrDefault(m=>(string?)m["type"]==response && (m["ctx"]==null || (long?)m["ctx"]==ctx));
            if (row==null) throw new InvalidDataException($"{job} missing {response} for {request} {body["op"]}");
            if (request is "quest-op" or "duty-op" or "inv-op") Record("trial",body,row);
            return row;
        }
        void Ready()
        {
            bridge.Handle(new JsonObject{["type"]="ready"});
            bridge.Drain();
        }
        Vector3 Ground(Vector3 point)
        {
            var collision=maps.FieldMaps[152].Collision;
            var floor=FieldTerritory.Stand(collision,point) ?? throw new InvalidDataException(job+" missing 152 ground");
            Need(FieldTerritory.Stand(collision,floor) is {} same && Vector3.Distance(floor,same)<.05f,
                 job+" stable 152 ground");
            return floor;
        }
        void Place(Vector3 destination)
        {
            // Position fixture only. Quest-site and distance validation are
            // performed by the live handlers, including remote denials.
            var foot=Ground(destination);
            bridge.StudyPlaceRulesPlayer(foot);
            Need(bridge.StudyPlayerFeet() is {} p && Vector3.Distance(p,foot)<.05f,job+" approach "+foot);
        }
        JsonObject Quest(string op,int seq,int scene,int npc,int placement) => Ask("quest-op","quest-result",
            new(){["op"]=op,["questId"]=69421,["seq"]=seq,["scene"]=scene,["npc"]=npc,["instance"]=placement,
                ["choice"]=-1,["territory"]=152,["result"]=1,["levelRow"]=op=="range"?8361398:0});
        JsonObject Duty(string action) => Ask("duty-op","duty-result",new(){["op"]=action,["cfc"]=77,
            ["territory"]=374,["instanceContentRow"]=20022});
        bool Available() => Duty("list")["unlocked"]!.AsArray().Any(r=>(int?)r!["cfc"]==77);
        void Accept(JsonObject reply) => Need((bool?)reply["accepted"]==true,
            job+" "+reply["type"]+" "+reply["op"]+" refused: "+reply["reason"]);
        void Reject(JsonObject reply,string? reason=null) => Need((bool?)reply["accepted"]==false &&
            (reason==null || (string?)reply["reason"]==reason),job+" expected "+reason+" refusal, got "+reply["reason"]);
        var identity=Ask("hello","entered");
        Need(bridge.CharacterId==Actor && (int?)identity["territory"]==152 &&
            (string?)identity["jobId"]==job && (int?)identity["level"]==51,job+" at 152");
        Ready();
        var full=Ask("inv-sync","inv");
        Need((int?)full["itemLevel"]==itemLevel,job+" entry loadout");
        Need(!Available(),job+" gated before quest");
        Reject(Duty("register"),"duty-locked");
        Place(new(22.887f,-3.774f,211.170f));
        Accept(Quest("accept",0,1,1009097,4841613));
        Reject(Quest("talk",1,2,1009098,4867981));
        Place(new(262.721f,-8.996f,-77.906f));
        Accept(Quest("talk",1,2,1009098,4867981));
        Place(new(193.598f,-22.343f,-399.890f));
        Accept(Quest("talk",2,4,1033555,8361396));
        Place(new(106.883f,-27.519f,-366.368f));
        Accept(Quest("talk",3,6,1009119,4841604));
        Reject(Quest("range",4,12,0,8361398));
        Reject(Duty("register"),"duty-locked");
        // 8361398 is an elevated trigger volume. Return to the same valid floor,
        // not its airborne centre. Both axes must still satisfy the quest region.
        var center=new Vector3(197.8656f,-27.6116f,-221.8607f);
        var launch=Ground(center);
        Need(Math.Pow(launch.X-center.X,2)+Math.Pow(launch.Z-center.Z,2)<=169 &&
             Math.Abs(launch.Y-center.Y)<=4,job+" ground inside trigger: "+launch);
        Place(launch);
        Accept(Quest("range",4,12,0,8361398));
        Need(Available(),job+" CFC 77 appeared after approach");
        if (itemLevel==1)
        {
            Reject(Duty("register"),"item-level");
            Reject(Duty("commence"),"not-registered");
            Need(!bridge.InDuty && !bridge.InDutyWorld,job+" no low-level entry");
            return 1;
        }

        var registration=Duty("register");
        Accept(registration);
        Need((string?)registration["state"]=="registered" && (int?)registration["cfc"]==77 &&
             (int?)registration["territory"]==374 && (int?)registration["instance"]>0,job+" queued for 77");
        // Recheck equipment after registration: taking off one quest accessory
        // must prevent departure, without silently throwing away the queue.
        const int equipped=InvContainers.Equipped;
        var slots=full["slots"]!.AsArray().OfType<JsonObject>().Where(x=>(int)x["qty"]!>0).ToArray();
        var ear=(int)slots.Single(x=>(int)x["c"]! == equipped && (int)x["s"]! == 8)["item"]!;
        var free=Enumerable.Range(0,InvContainers.BagSize).First(n=>!slots.Any(x=>(int)x["c"]! == 0 && (int)x["s"]! == n));
        void Move(int sc,int ss,int dc,int ds) => Accept(Ask("inv-op","inv-result",new()
        {
            ["op"]="move",["srcC"]=sc,["srcS"]=ss,["srcItem"]=ear,["srcQ"]=1,
            ["dstC"]=dc,["dstS"]=ds,["dstItem"]=0
        }));
        Move(equipped,8,0,free);
        var dropped=(int)Ask("inv-sync","inv")["itemLevel"]!;
        Need(dropped<65,job+" below i65");
        var refused=Duty("commence");
        Reject(refused,"item-level");
        Need((string?)refused["state"]=="registered" && (int?)refused["instance"]==(int?)registration["instance"],
             job+" retained original queue after removing accessory");
        Need(!bridge.InDuty && !bridge.InDutyWorld,job+" premature departure");
        Move(0,free,equipped,8);
        var restored=Ask("inv-sync","inv");
        Need((int?)restored["itemLevel"]==itemLevel && (long?)restored["gil"]==(long?)full["gil"],job+" restored");
        var entry=Duty("commence");
        Accept(entry);
        Ready();
        Need((string?)entry["state"]=="entered" && (int?)entry["territory"]==374 && (int?)entry["cfc"]==77 &&
             (int?)entry["instance"]==(int?)registration["instance"],job+" entered registered 374 instance");
        var party=entry["party"]!.AsArray();
        Need(party.Count==8 && party.Count(p=>(bool)p!["player"]!)==1 &&
            party.Select(p=>(int)p!["slot"]!).Distinct().Count()==8 &&
            party.Count(p=>(string?)p!["role"]=="tank")==2 && party.Count(p=>(string?)p!["role"]=="healer")==2 &&
            party.Count(p=>(string?)p!["role"]=="damage")==4 &&
            party.Single(p=>(bool)p!["player"]!)!["jobId"]!.GetValue<string>()==job &&
            bridge.DutyWorldSummary() is {InWorld:true,Members:8,Living:1} && !bridge.PartyDown,
            job+" active eight-member field");
        var leave=Duty("abandon");
        Accept(leave);
        Ready();
        var sent=new Vector3((float)leave["x"]!,(float)leave["y"]!,(float)leave["z"]!);
        var landed=bridge.StudyPlayerFeet();
        Need(!bridge.InDuty && !bridge.InDutyWorld && (int?)leave["returnTerritory"]==152 &&
            Vector3.Distance(sent,launch)<.05f && landed is {} feet && Vector3.Distance(feet,launch)<.05f,
            $"{job} leave expected {launch} sent {sent} arrived {landed}");
        Console.WriteLine($"GROUND {job} 152 marker 8361398 at {launch} returned {landed}");
        Reject(Duty("commence"),"not-registered");
        return dropped;
    }
}
