#if ARCADE_BRIDGE_CHECK
using System.Numerics;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;
using Reimagined.Server;

namespace Reimagined.OriginalFront;

public sealed partial class Bridge
{
    // No setter in the product. The original world must still pass its own entry checks.
    internal bool PracticeLocationFixture(int zone)
    {
        if (!a.SelfTest || a.Port != 0 || fields.Present(CharacterId) || InDuty || zone is not (144 or 388))
            throw new InvalidOperationException("Practice requires a synthetic town.");
        var served = territories.Map(zone) != null;
        if (served) EnterTerritory(zone);
        else
        {
            try
            {
                EnterTerritory(zone);
                throw new InvalidOperationException("Unregistered territory was entered.");
            }
            catch (ArgumentException e) when (e.Message == $"territory not served: {zone}") { }
            territory = zone;
        }
        ZoneChanged();
        return served;
    }

    // Simulate a discontinuous reposition with no intervening movement message.
    // Round handoff must not depend solely on receiving the client's pos event.
    internal void PracticeReposition(Vector3 feet)
    {
        if (!a.SelfTest || a.Port!=0 || territory!=144 || fields.Present(CharacterId))
            throw new InvalidOperationException("Unexpected practice fixture.");
        townFeet=feet;
    }

    internal string CheckedMaps()
    {
        var notes=new List<string>();
        foreach (var (zone,id) in new[] {(128,4103399),(130,4103339),(132,4103382),(144,5649379),(388,5448900),(144,5448873)})
        {
            if (!territories.Maps.TryGetValue(zone,out var map) || !map.Pops.TryGetValue(id,out var mark))
            {
                notes.Add($"missing map or pop {zone}/{id}");
                continue;
            }
            var foot=FieldTerritory.Stand(map.Collision,mark.Position);
            var exits=foot is {} f ? map.Exits.Where(e=>e.Contains(f+Vector3.UnitY*.9f)).Select(e=>e.InstanceId).ToArray() : [];
            notes.Add($"{zone}/{id} pop={mark.Position} feet={foot} exits={string.Join(',',exits)}");
        }
        return string.Join(" / ",notes);
    }
    internal int CheckedZone => territory;
    internal long CheckedGil => Career().Gil;
    internal Vector3 CheckedGround(Vector3 point)
    {
        var ground=FieldTerritory.Stand(territories.Maps[territory].Collision,point);
        return ground.HasValue && Vector3.DistanceSquared(point,ground.Value) <= 16f ? ground.Value
            : throw new InvalidDataException($"No interaction ground in {territory} near {point}");
    }
    internal bool CheckedLanding(long pop)
    {
        var map=territories.Maps[territory];
        // Independent, unrounded Level[type=40] positions from the local sheet.
        Vector3 expected=(territory,pop) switch
        {
            (128,4103399) => new(-12.69170f,91.49990f,-7.60297f),
            (132,4103382) => new(35.11320f,-19.00000f,104.57100f),
            _ => map.Pops[pop].Position
        };
        return Vector3.DistanceSquared(townFeet,expected)<=4f
            && !map.Exits.Any(e=>e.Contains(townFeet+Vector3.UnitY*.9f));
    }

    internal string PracticeCareerSnapshot() => JsonSerializer.Serialize(Career());
}

internal sealed partial class SaucerArcadePracticeActivity
{
    private static void CheckBridge(string project, string output, Station[] cases, Action<bool,string> check, bool terrainMode)
    {
        foreach (var name in Environment.GetEnvironmentVariables().Keys.Cast<string>()
            .Where(k => k.StartsWith("OF_",StringComparison.OrdinalIgnoreCase)).ToArray())
            Environment.SetEnvironmentVariable(name,null);
        if (terrainMode)
        {
            Environment.SetEnvironmentVariable(LocalServiceProfile.Selector,"systems");
            check(LocalServiceProfile.Apply(),"systems profile accepted");
            check(!SaucerFlightRoutes.Enabled,"profile alone does not opt into desk travel");
        }
        Environment.SetEnvironmentVariable("OF_QUEST_LOCK_INTERIM","0");
        Environment.SetEnvironmentVariable("OF_SAUCER","1");
        Environment.SetEnvironmentVariable("OF_SAUCER_GAMES","1");
        Environment.SetEnvironmentVariable("OF_SERVICE_INDEX","1");
        const string actor="arcade-synthetic", route="saucer-practice-op", table="saucer-games-op";
        const int tableId=7742737;
        var seat = new Vector3(54.2457f,21.3473f,80.3082f); // SaucerGamesActivityChecks' verified placement.
        long ctx=(1L<<53)+8;
        var served = new Dictionary<int,bool>();

        Bridge Boot(string name, bool enabled, bool rewarded)
        {
            Environment.SetEnvironmentVariable(Switch,enabled ? "1" : null);
            if (terrainMode && enabled)
                foreach (var flag in new[]{"OF_EXPANSION_TERRAIN","OF_SAUCER_TRAVEL","OF_CITY_FLIGHT","OF_CITY_FLIGHT_CONFIRM"})
                    Environment.SetEnvironmentVariable(flag,"1");
            var state=Path.Combine(output,name);
            if (Path.Exists(state)) throw new InvalidDataException("Fresh fixture required.");
            Directory.CreateDirectory(state);
            var careers=new Dictionary<string,object> { [actor] = new
            {
                ownerId=Bridge.Owner, characterId=actor, selectedJobId="THM",
                progress=new { THM=new JobProgress { Level=24 } }, unlockedJobs=new[] {"THM"}, gil=300,
                clientQuests=new { completed=new[] { 65970,68737 } },
                rewardedQuestIds=rewarded ? new[] { 65970,68737 } : new[] { 68737 },
                clientSaucer=new { balance=51, revision=7 }
            } };
            var payload=JsonSerializer.Serialize(new { schemaVersion=1,careers });
            var sha256=Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(payload)));
            using (var stream=new FileStream(Path.Combine(state,"careers.json"),FileMode.CreateNew,FileAccess.Write,FileShare.None))
                JsonSerializer.Serialize(stream,new { version=1,payload,sha256 });
            var bridge=new Bridge(new Args(project,state,0,130,false,0,true,"Practice",false,
                ClientTimed:false,NativeMove:false));
            try
            {
                bridge.Load();
                if (terrainMode && enabled)
                {
                    string? desk = bridge.Log.LastOrDefault(x=>x.StartsWith("SAUCER travel "));
                    if (desk?.Contains("ready") != true)
                        throw new InvalidDataException((desk ?? "missing startup diagnostics") + ": " + bridge.CheckedMaps());
                }
                check(bridge.CharacterId==actor,"selected the test-only actor");
                Send(bridge,new{type="hello"});
                var index=Call(bridge,"status",type:"service-index")["attached"]!["activities"]!.AsArray()
                    .Select(n=>n!.GetValue<string>()).ToArray();
                check(index.Contains(table) && index.Contains(route)==enabled,"route and independent table registration");
                return bridge;
            }
            catch { bridge.Dispose(); throw; }
        }
        static JsonObject[] Send(Bridge bridge, object message)
        {
            bridge.Handle(JsonNode.Parse(JsonSerializer.Serialize(message))!.AsObject());
            return bridge.Drain().Select(s=>JsonNode.Parse(s)!.AsObject()).ToArray();
        }
        JsonObject Call(Bridge host,string op,string? ticket=null,int? tier=null,string type=route,JsonObject? fields=null)
        {
            var m=fields??new();
            m["op"]=op;
            m["ctx"]=++ctx;
            m["type"]=type;
            if (ticket!=null) m["ticket"]=ticket;
            if (tier!=null) m["difficulty"]=tier;
            var answers=Send(host,m).Where(r=>(long?)r["ctx"]==ctx).ToArray();
            check(answers.Length==1,"router emits a single correlated answer");
            var response=answers.Single();
            if (type==route)
                check((string?)response["type"]=="saucer-practice-result" &&
                      !response.Any(p=>p.Key is "balance" or "cost" or "ticket" or "payout" or "actor" or "wallet"),
                      "practice answer, no payment or identity");
            return response;
        }
        void Refuse(JsonObject reply,string why) =>
            check((bool?)reply["accepted"]==false && (string?)reply["reason"]==why,
                "expected "+why+" got "+(string?)reply["reason"]);
        JsonObject Data(JsonObject reply) =>
            (bool?)reply["accepted"]==true && reply["data"] is JsonObject view
                ? view : throw new InvalidDataException("Unexpected "+(string?)reply["reason"]);
        string Ticket(JsonObject reply)=>Data(reply)["ticket"]!.GetValue<string>();
        string Start(Bridge b,Station place)
        {
            var status=Call(b,"status");
            check((bool?)status["practice"]==true && (int?)Data(status)["placement"]==place.Placement,
                "correct machine and placement");
            var offer=Ticket(status);
            var round=Ticket(Call(b,"start",offer,place.Challenge?1:null));
            check(offer!=round,"start rotates the ticket");
            return round;
        }
        void Zone(Bridge b,int zone)
        {
            var actual=b.PracticeLocationFixture(zone);
            if (terrainMode) check(actual,"requires mapped territory");
            if (served.TryGetValue(zone,out var seen)) check(actual==seen,"consistent maps");
            served[zone]=actual;
            b.Drain();
        }
        static void Position(Bridge b,Vector3 p) =>
            Send(b,new {type="pos",x=(double)p.X,y=(double)p.Y,z=(double)p.Z,rot=0d});
        var main=cases.First(x=>x.Machine==Centre);
        using (var off=Boot("off",false,true))
        {
            Refuse(Call(off,"status"),"saucer-practice-disabled");
            var unknown=Call(off,"untrusted");
            check((string?)unknown["op"]=="","disabled handler does not echo unknown operations");
        }
        using (var locked=Boot("locked",true,false))
        {
            if (terrainMode)
            {
                Send(locked,new{type="ready"});
                Position(locked,locked.CheckedGround(new(-23.5906f,83.2f,-2.2745f)));
                var answer=Send(locked,new {type="city-flight",ctx=++ctx,row=131180,instance=4077455,commit=true});
                Refuse(answer.Single(x=>(string?)x["type"]=="travel-result"),"saucer-locked");
                check(locked.CheckedZone==130 && locked.CheckedGil==300,"blocked entry for unpaid quest");
            }
            Zone(locked,144);
            Send(locked,new{type="ready"});
            Position(locked,main.Point);
            Refuse(Call(locked,"status"),"saucer-locked");
        }
        using var host=Boot("enabled",true,true);
        Send(host,new{type="ready"});
        Refuse(Call(host,"status"),"wrong-location");
        if (terrainMode)
        {
            var manifest = JsonNode.Parse(File.ReadAllText(Path.Combine(project,"work/codex/integration/gold-activity/routes.json")))!;
            var desks = manifest["routes"]!.AsArray().ToDictionary(d=>(int)d!["row"]!,d=>d!.AsObject());
            long gil=300;
            void Approach(int id, Bridge b)
            {
                var d=desks[id];
                check((int)d["territory"]! == b.CheckedZone,"desk in current territory");
                var f=d["position"]!.AsArray().Select(j=>j!.GetValue<float>()).ToArray();
                Position(b,b.CheckedGround(new(f[0],f[1],f[2])));
            }
            JsonObject Ride(int id,bool commit=true,string? reject=null,int? site=null,Bridge? passenger=null)
            {
                var b=passenger??host;
                var d=desks[id];
                int origin=b.CheckedZone;
                var result=Send(b,new {type="city-flight",ctx=++ctx,row=id,instance=site??(int)d["instance"]!,commit});
                var reply=result.Single(x=>(string?)x["type"]=="travel-result" && (long?)x["ctx"]==ctx);
                var zones=result.Count(x=>(string?)x["type"]=="zone");
                var paid=result.Count(x=>(string?)x["type"]=="inv-loot" && (string?)x["source"]=="gil");
                if (reject!=null)
                {
                    Refuse(reply,reject);
                    check(zones==0 && paid==0 && b.CheckedZone==origin && b.CheckedGil==gil,"rejected without changes");
                    return reply;
                }
                int fee=(int)d["fee"]!;
                check((bool?)reply["accepted"]==true && (int?)reply["fee"]==fee,
                    $"desk {id} fee {fee}: " + ((string?)reply["reason"]??"unexpected price"));
                if (commit) gil-=fee;
                check((string?)reply["op"]==(commit?"city-flight":"city-fare") && (long?)reply["gil"]==gil && b.CheckedGil==gil
                     && paid==(commit && fee>0 ? 1:0),"exactly one charge and wallet notification for paid moves");
                check(zones==(commit ? 1:0) && b.CheckedZone==(commit?(int)d["dest"]!:origin),"move only once on purchase");
                if (commit)
                {
                    check((int?)reply["territory"]==b.CheckedZone && b.CheckedLanding((long)d["pop"]!),"safe arrival on expected pop");
                    Send(b,new{type="ready"});
                }
                return reply;
            }
            const int fromTown=131180;
            var travelData=Path.Combine(project,"data/original-client/travel");
            var dry=TravelCatalog.Load(travelData);
            // A refused last return must not publish any earlier row or duplicate a city flight.
            int approved=0;
            try
            {
                dry.AttachSaucerDesks(travelData, (zone,id,point,angle) =>
                {
                    if (zone==132) throw new InvalidDataException("test return unavailable");
                    approved++;
                    return (point ?? [0,0,0],angle);
                });
                throw new InvalidDataException("partial route published");
            }
            catch (InvalidDataException e) when (e.Message=="test return unavailable") { }
            check(approved==7,"rejection follows seven checked rows");
            int retried=0;
            dry.AttachSaucerDesks(travelData,(zone,id,point,angle)=>{retried++;return (point ?? [0,0,0],angle);});
            check(retried==8,"all-or-nothing publication");
            check(host.Log.Any(l=>l.Contains("SAUCER travel ready")),"active routes");
            foreach (var opt in new[]{"OF_SAUCER","OF_SAUCER_TRAVEL","OF_EXPANSION_TERRAIN","OF_CITY_FLIGHT","OF_TRAVEL","OF_NO_TRAVEL","OF_EVENTS"})
            {
                string? before=Environment.GetEnvironmentVariable(opt);
                try
                {
                    Environment.SetEnvironmentVariable(opt,opt=="OF_NO_TRAVEL"?"1":"0");
                    check(!SaucerFlightRoutes.Enabled,"travel requires "+opt);
                }
                finally { Environment.SetEnvironmentVariable(opt,before); }
            }
            check(host.CheckedZone==130,"starts in Ul'dah");
            Approach(fromTown,host);
            Ride(fromTown,reject:"wrong-desk",site:1);
            Ride(131179,reject:"wrong-desk");
            Ride(fromTown,false);
            Environment.SetEnvironmentVariable("OF_CITY_FLIGHT_CONFIRM",null);
            try
            {
                var probe=Send(host,new {type="city-flight",ctx=++ctx,row=fromTown,instance=4077455,commit=true});
                check(probe.Any(x=>(string?)x["op"]=="city-fare" && (bool?)x["accepted"]==true)
                      && host.CheckedZone==130 && host.CheckedGil==gil,"default confirmation disabled");
            }
            finally { Environment.SetEnvironmentVariable("OF_CITY_FLIGHT_CONFIRM","1"); }
            Ride(fromTown);
            var counters=SaucerCounters.Load(project,_=>{})??throw new InvalidDataException("counter manifest missing");
            foreach (var desk in new[] { counters.Exchange,counters.Lottery })
            {
                var ground=host.CheckedGround(desk);
                Position(host,ground);
                var counterRevision=host.IntegrationRevision;
                var wallet=Call(host,"mgp-sync",type:"saucer-op");
                check((bool?)wallet["accepted"]==true && (bool?)wallet["persisted"]==false && (bool?)wallet["unlocked"]==true
                    && (int?)wallet["item"]==29 && (int?)wallet["balance"]==51 && (long?)wallet["gil"]==gil &&
                    (long?)wallet["revision"]==7 && counterRevision==host.IntegrationRevision,"counter sync only");
            }
            Ride(fromTown,reject:"wrong-desk");
            Ride(131177,reject:"out-of-range");
            foreach (int id in new[]{131177,131178,131182,131179,131184,131181})
            {
                Approach(id,host);
                Ride(id,false);
                Ride(id);
                if (host.CheckedZone is 144 or 388)
                {
                    var station=cases.First(c=>c.Zone==host.CheckedZone);
                    Position(host,host.CheckedGround(station.Point));
                    string active=Start(host,station);
                    check((string?)Data(Call(host,"leave",active))["phase"]=="left","practice via desk");
                }
            }
            check(gil==60,"two paid flights");
            Approach(131182,host);
            Ride(131182,reject:"not-enough-gil");
            Ride(131183);
            check(host.CheckedZone==130 && host.CheckedGil==60,"free exit after insufficient funds");
            Console.WriteLine("8/8 routes over real town maps, 2 paid, 6 free, returned to origin");
        }
        var original=host.PracticeCareerSnapshot();
        var revision=host.IntegrationRevision;
        foreach (var group in cases.GroupBy(c=>c.Zone))
        {
            Zone(host,group.Key);
            Refuse(Call(host,"status"),"saucer-busy");
            Send(host,new{type="ready"});
            foreach (var place in group)
            {
                Position(host,terrainMode ? host.CheckedGround(place.Point) : place.Point);
                var round=Start(host,place);
                Refuse(Call(host,"hit",round,fields:new JsonObject {["score"]=50}),"bad-message");
                Refuse(Call(host,"claim",round),"bad-message");
                check((string?)Data(Call(host,"leave",round))["phase"]=="left","leave through host");
                Refuse(Call(host,"hit",round),"stale-ticket");
            }
        }
        Zone(host,144);
        Send(host,new{type="ready"});
        Position(host,main.Point);
        var t=Start(host,main);
        Position(host,main.Point+4.1f*Vector3.UnitY);
        Position(host,main.Point);
        Refuse(Call(host,"hit",t),"stale-ticket");
        t=Start(host,main);
        Zone(host,144);
        Send(host,new{type="ready"});
        Position(host,main.Point);
        Refuse(Call(host,"hit",t),"stale-ticket");
        foreach (var type in new[]{"event-abort","hello","bye","select"})
        {
            t=Start(host,main);
            Send(host,new{type});
            Send(host,new{type="ready"});
            Refuse(Call(host,"hit",t),"stale-ticket");
        }
        Position(host,seat);
        var seated=Ticket(Call(host,"table.prepare",type:table,fields:new JsonObject {["placement"]=tableId}));
        Position(host,main.Point);
        t=Start(host,main);
        Position(host,seat);
        Refuse(Call(host,"table.start",seated,type:table),"stale-ticket");
        Position(host,main.Point);
        Refuse(Call(host,"hit",t),"stale-ticket");
        // Suppress movement messages to verify the router itself arbitrates turns.
        host.PracticeReposition(seat);
        seated=Ticket(Call(host,"table.prepare",type:table,fields:new JsonObject {["placement"]=tableId}));
        host.PracticeReposition(main.Point);
        var arcadeOffer=Ticket(Call(host,"status"));
        host.PracticeReposition(seat);
        Refuse(Call(host,"table.start",new string('0',32),type:table),"stale-ticket");
        check(Ticket(Call(host,"table.start",seated,type:table))!=seated,"arcade offer cannot evict the table");
        host.PracticeReposition(main.Point);
        t=Ticket(Call(host,"start",arcadeOffer));
        host.PracticeReposition(seat);
        check(Data(Call(host,"status",type:table))["practice"]==null,"arcade start clears table practice");
        seated=Ticket(Call(host,"table.prepare",type:table,fields:new JsonObject {["placement"]=tableId}));
        host.PracticeReposition(main.Point);
        Refuse(Call(host,"hit",t),"stale-ticket");
        host.PracticeReposition(seat);
        check((bool?)Call(host,"table.leave",seated,type:table)["accepted"]==true,"table leave after handoff");
        Position(host,main.Point);
        // Only the real, monotonic clock can end a production strike. Deterministic
        // score boundaries are covered by the independent fake-clock scenarios.
        var liveTicket=Start(host,main);
        Thread.Sleep(210);
        var ending=Data(Call(host,"hit",liveTicket));
        check((string?)ending["phase"]=="ended" && (int?)ending["attempts"]==1,"host strike ended");
        Refuse(Call(host,"hit",liveTicket),"stale-ticket");
        check(host.IntegrationRevision==revision && host.PracticeCareerSnapshot()==original,
            "host practice did not change career, currency or revision");
        Console.WriteLine("host verified activity operations; maps served "+JsonSerializer.Serialize(served));
    }
}
#endif
