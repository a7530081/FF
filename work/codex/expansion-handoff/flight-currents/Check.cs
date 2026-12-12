using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

Directory.SetCurrentDirectory(args.Single());
const string config="config/travel/flight.json", seals="data/original-client/proposals/flight-currents/seals.json";
var travel=TravelCatalog.Load("data/original-client/travel");
var expanded=travel.WithNativeCurrentTerritories(seals,true);
if(!ReferenceEquals(travel,travel.WithNativeCurrentTerritories(seals)) || expanded.Territories.Count-travel.Territories.Count!=30)
    throw new InvalidDataException("production territory comparison");
var on=new CurrentFlight(config,seals,expanded,true);
var off=new CurrentFlight(config,seals,travel);
using var proof=JsonDocument.Parse(File.ReadAllBytes("native.json"));
var zones=proof.RootElement.GetProperty("zones").EnumerateArray().ToArray();
void Check(bool accepted,string key){if(!accepted)throw new InvalidDataException(key);}
Career Character()=>new(){CharacterId="synthetic",ClientQuests=new ClientQuestLog()};
int requiredTests=0,questChecks=0,groundChecks=0,areas=0;
foreach(var z in zones)
{
    int zone=z.GetProperty("zone").GetInt32();
    var all=z.GetProperty("currents").EnumerateArray().ToArray();
    var actor=Character();
    actor.ClientTravel=new ClientTravelState();
    actor.ClientTravel.FlightZones.Add(zone);
    Check(on.AreaAllowsFlight(actor,zone,false)==false,"a previous grant alone cannot open this opt-in gate");
    actor.ClientTravel.FlightZones.Clear();
    Check(off.Progress(actor,zone)==null && off.AreaAllowsFlight(actor,zone,false)==null && !off.GrantZone(actor,zone,false),"default off");
    Check(on.Progress(actor,zone)==new CurrentProgress(0,all.Length),"empty status");
    foreach(var row in all)
    {
        int q=row.GetProperty("quest").GetInt32(),id=row.GetProperty("current").GetInt32();
        if(q>0)
        {
            actor.ClientQuests!.Active[q]=new QuestProgress{Seq=255};
            actor.AttunedAetherCurrentIds.Add(id);
            Check(!on.Attune(actor,new("synthetic",zone,id,q,false,true)),"quest as object");
        }
    }
    Check(on.Progress(actor,zone)!.Attuned==0,"active or raw attuned quest id is not quest completion");
    foreach(var row in all)
    {
        int q=row.GetProperty("quest").GetInt32();
        if(q>0){actor.ClientQuests!.Active.Remove(q);actor.ClientQuests.Completed.Add(q);questChecks++;}
        else
        {
            int obj=row.GetProperty("eobj").GetInt32(),level=row.GetProperty("level").GetInt32();
            var real=new CurrentContact("synthetic",zone,obj,level,false,true);
            int before=actor.AttunedAetherCurrentIds.Count;
            foreach(var wrong in new[]{real with{Character="other"},real with{Territory=zones.First(a=>a.GetProperty("zone").GetInt32()!=zone).GetProperty("zone").GetInt32()},
                                      real with{EObj=obj+10000000},real with{Level=level+10000000},real with{InRange=false},real with{InDuty=true}})
                Check(!on.Attune(actor,wrong),"invalid object interaction");
            Check(!off.Attune(actor,real) && actor.AttunedAetherCurrentIds.Count==before,"disabled mutation");
            Check(on.Attune(actor,real) && !on.Attune(actor,real),"first/repeat same live interaction");
            groundChecks++;
        }
    }
    Check(on.AreaAllowsFlight(actor,zone,false)==true && on.AreaAllowsFlight(actor,zone,true)==false,"field only");
    Check(!on.GrantZone(actor,zone,true) && on.GrantZone(actor,zone,false) && !on.GrantZone(actor,zone,false),"grant once");
    foreach(var row in all)
    {
        int q=row.GetProperty("quest").GetInt32(),id=row.GetProperty("current").GetInt32();
        if(q>0)actor.ClientQuests!.Completed.Remove(q);else actor.AttunedAetherCurrentIds.Remove(id);
        Check(on.Progress(actor,zone)==new CurrentProgress(all.Length-1,all.Length) && on.AreaAllowsFlight(actor,zone,false)==false,"leave one absent");
        if(q>0)actor.ClientQuests!.Completed.Add(q);else actor.AttunedAetherCurrentIds.Add(id);
        requiredTests++;
    }
    int foreign=zones.First(a=>a.GetProperty("zone").GetInt32()!=zone).GetProperty("zone").GetInt32();
    Check(on.AreaAllowsFlight(actor,foreign,false)==false,"foreign unlock");
    areas++;
}
Check(on.AreaAllowsFlight(Character(),134,false)==null,"ARR shared set stays outside proposal");
Check(on.AreaAllowsFlight(Character(),999999,false)==null,"unknown zone");
var tamper=JsonNode.Parse(File.ReadAllBytes(config))!;
tamper["groups"]![0]!["currents"]!.AsArray().RemoveAt(0);
File.WriteAllText("tampered.json",tamper.ToJsonString());
bool rejected=false;
try { _=new CurrentFlight("tampered.json",seals,expanded,true); } catch(InvalidDataException) { rejected=true; }
Check(rejected,"removed requirement");
File.WriteAllText("result.json",JsonSerializer.Serialize(new{originalTerritories=travel.Territories.Count,extendedTerritories=expanded.Territories.Count,areas,requiredTests,questChecks,groundChecks,removedConditionRejected=rejected}));
