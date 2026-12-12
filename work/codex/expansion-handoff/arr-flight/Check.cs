using System.Text.Json;
using Reimagined.Runs;

Directory.SetCurrentDirectory(args.Single());
var plain=TravelCatalog.Load("data/original-client/travel");
var legacy=plain.WithFlight(FlightData.Load("data/original-client/travel/flight-e17.json"));
var native=legacy.WithArrCurrent(true);
var fields=JsonSerializer.Deserialize<int[]>(File.ReadAllBytes("areas.json"))!;
void Check(bool ok,string reason){if(!ok)throw new Exception(reason);}
Check(ReferenceEquals(legacy,legacy.WithArrCurrent()) && legacy.Flight!.Milestones[19]==66060 && native.Flight!.Milestones[19]==70058,"default unchanged");
int seed=0;
Operation Op()=>new("op-"+ ++seed,"owner","pilot");
var skills=JobData.LoadManifest("data/jobs");
var cat=ItemCatalog.Load("data/original-client/items/items.json");
var starters=StarterData.Load(Environment.CurrentDirectory);
RunService Fresh(string id,TravelCatalog c)
{
    var d=Directory.CreateDirectory("fixtures/"+id);
    var svc=new RunService(skills,Path.Combine(d.FullName,"synthetic.json"));
    svc.AttachItems(cat,starters);
    svc.AttachTravel(c);
    svc.CreateCharacter(Op(),"THM");
    return svc;
}
var cases=new List<object>();
foreach(bool opt in new[]{false,true})
{
    var travel=opt?native:legacy;
    foreach(int[] done in new[]{Array.Empty<int>(),new[]{70058},new[]{66060},new[]{70058,66060}})
    {
        var svc=Fresh((opt?"native":"legacy")+"-"+string.Join("-",done),travel);
        if(done.Length>0)svc.QuestGrant(Op(),done);
        bool expectArea=done.Contains(opt?70058:66060);
        bool expectMountQuest=done.Contains(66060);
        var first=svc.FlightSync(Op(),156,false);
        Check(first.Open==expectArea && first.Added.Order().SequenceEqual(expectArea?fields:Array.Empty<int>()),"first grant");
        foreach(var z in fields)
        {
            var normal=svc.FlightSync(Op(),z,false);
            var duty=svc.FlightSync(Op(),z,true);
            Check(normal.Open==expectArea && normal.Zones.Order().SequenceEqual(expectArea?fields:Array.Empty<int>()),"field group");
            Check(!duty.Open && normal.Added.Count==0 && normal.Sets.Contains(19)==expectArea,"duty or duplicate");
            Check(normal.FlyQuests.Contains(66060)==(expectArea && expectMountQuest),"false mount quest report");
        }
        foreach(int other in new[]{128,130,397,1052})Check(!svc.FlightSync(Op(),other,false).Open,"foreign zone");
        var state=new ClientTravelState{Mounted=1};
        if(expectArea)state.FlightZones.UnionWith(fields);
        var log=new ClientQuestLog();log.Completed.UnionWith(done);
        var reason=TravelRules.FlightBlock(travel,state,log,new TravelCtx(156,false));
        Check(reason==(expectArea ? (expectMountQuest?null:"flight-quest-missing") : "flight-locked"),"mount versus area");
        Check(svc.GetQuestSnapshot(Op()).Completed.Order().SequenceEqual(done.Order()),"manufactured quest completion");
        cases.Add(new{optIn=opt,done,open=first.Open,count=first.Added.Count,flyQuests=first.FlyQuests,mount1=reason??"allowed"});
    }
}
var old=Fresh("previous-explicit",native);
old.UnlockFlight(Op(),140);
var persisted=old.FlightSync(Op(),140,false);
Check(persisted.Open && persisted.Zones.SequenceEqual([140]) && persisted.Sets.Count==0 && !persisted.FlyQuests.Contains(66060),"historical explicit zone");
Check(!old.FlightSync(Op(),156,false).Open && old.GetQuestSnapshot(Op()).Completed.Count==0,"explicit zone leaked");
var activeOnly=new ClientQuestLog();activeOnly.Active.Add(70058,new QuestProgress{Seq=255});
Check(!FlightUnlock.MilestoneZones(native,activeOnly).Any(),"active last sequence is not completed");
var broken=legacy.WithFlight(new FlightData{Mounts=legacy.Flight!.Mounts,Milestones=legacy.Flight.Milestones,
    Sets=legacy.Flight.Sets.ToDictionary(k=>k.Key,v=>v.Key==19?v.Value with{Territories=[156]}:v.Value)});
bool refused=false;
try{_=broken.WithArrCurrent(true);}catch(InvalidDataException){refused=true;}
Check(refused,"single-row extrapolation");
File.WriteAllText("result.json",JsonSerializer.Serialize(new{cases,areaCount=fields.Length,singleOwnerOnlyRefused=refused,explicitExistingZonePreserved=true}));
