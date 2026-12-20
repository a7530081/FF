using System.Reflection;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Combat;
using Reimagined.OriginalFront;
using Reimagined.Runs;
using Reimagined.Server;

// No Program.Main, sockets, player state path, edits to save JSON, or faked balances.
if (args.Length!=4 || args[1] is not ("off" or "on" or "legacy-on" or "legacy-off") ||
    args[2] is not ("seed" or "resume" or "toggle" or "legacy" or "upgrade" or "reopen") ||
    args[3] is not ("on" or "off")) throw new ArgumentException("Run check.ps1");
var root=Path.GetFullPath(args[0]);
var home=new DirectoryInfo(Environment.CurrentDirectory);
const string prefix="duty-first-clear-";
if (home.Parent?.FullName!=Path.GetFullPath(Path.Combine(root,"work/e27/suite/results")) ||
    !home.Name.StartsWith(prefix,StringComparison.Ordinal) || !Guid.TryParseExact(home.Name[prefix.Length..],"N",out _) ||
    home.Attributes.HasFlag(FileAttributes.ReparsePoint)) throw new InvalidDataException("Private run directory required");
var lane=args[1]; var phase=args[2]; var store=args[3]=="on";
var state=Path.Combine(home.FullName,lane);
var file=Path.Combine(state,"careers.json");
var checkpoint=Path.Combine(home.FullName,lane+".json");
var seed=phase is "seed" or "legacy";
int checks=0, failed=0;
void Require(bool ok,string what)
{
    if (!ok) throw new InvalidDataException($"{lane}/{phase} fixture {what}");
    ++checks;
}
void Check(bool ok,string what)
{
    ++checks;
    if (!ok) { Console.WriteLine($"FAIL {lane}/{phase} {what}"); ++failed; }
}
Console.WriteLine($"DUTY_TEST lane={lane} phase={phase} pid={Environment.ProcessId} store={store}");
Environment.SetEnvironmentVariable("OF_STORE",store ? "1" : "0");
Environment.SetEnvironmentVariable("OF_STORE_CURRENCY",store ? "1" : "0");
const string a="clear-a", b="clear-b";
if (seed)
{
    Require(!Directory.Exists(state) && !File.Exists(checkpoint),"fresh");
    Directory.CreateDirectory(state);
    var skills=JobData.LoadManifest(Path.Combine(root,"data/jobs"));
    using var prep=new RunService(skills,file,CombatCapabilities.Supports,saveMode:SaveMode.Deferred) { OriginalKitRuns=true };
    foreach (var id in new[]{a,b})
    {
        Operation Op(string step)=>new($"prepare-{step}-{id}",Bridge.Owner,id);
        prep.CreateCharacter(Op("create"),"THM");
        prep.GrantCareerExperience(Op("level"),"THM",Enumerable.Range(1,39).Sum(RunService.CareerExperienceToNext));
    }
}
Require(File.Exists(file) && (File.GetAttributes(state)&FileAttributes.ReparsePoint)==0 &&
        (File.GetAttributes(file)&FileAttributes.ReparsePoint)==0,"synthetic file");
using var bridge=new Bridge(new Reimagined.OriginalFront.Args(root,state,0,130,false,0,false,"First Clear",false,NativeMove:false){ExplicitTerritory=true});
bridge.Load();
bridge.Drain().ToArray();
const BindingFlags flags=BindingFlags.Instance | BindingFlags.NonPublic;
T Field<T>(string field)=>(T)(typeof(Bridge).GetField(field,flags)?.GetValue(bridge) ?? throw new MissingFieldException(field));
var service=Field<RunService>("runs");
var duty=Field<DutyHost>("dutyHost");
var xp=Field<QuestCatalog>("quests").QuestExp!.ExpToNext;
Require((duty.StoreClear!=null)==store && !Bridge.DutyCombat && duty.FieldAvailable==null,"mode");
Require(service.ListCharacters(Bridge.Owner).Select(x=>x.CharacterId).Order().SequenceEqual(new[]{a,b}),"roster");
Require(duty.Catalog.Duties[4].ClearGil==400 && duty.ClearExp[4]==23500,"known sheet");
JsonObject[] Send(JsonObject message)
{
    bridge.Handle(message);
    return bridge.Drain().Select(x=>JsonNode.Parse(x)!.AsObject()).ToArray();
}
JsonObject[] Command(string cmd)=>Send(new(){["type"]="command",["name"]="duty "+cmd});
bool Accepted(JsonObject row)=>(string?)row["type"]=="duty-result" && (bool?)row["accepted"]==true;
Career Current(string actor)=>service.GetCharacter(Bridge.Owner,actor).Career;
Balance Read(string actor)
{
    var c=Current(actor);
    var p=c.Progress[service.Catalog.ProgressionTrack(c.SelectedJobId)];
    var s=c.ClientStore;
    return new(c.Gil,p.Experience+Enumerable.Range(1,p.Level-1).Sum(RunService.CareerExperienceToNext),
        p.Level,s?.DutyClears??0,s?.CrystalsEarned??0,string.Join(",",s?.ClearedDuties??[]));
}
Dictionary<string,Balance> Balances()=>new(){[a]=Read(a),[b]=Read(b)};
if (!seed)
{
    var saved=JsonSerializer.Deserialize<Dictionary<string,Balance>>(File.ReadAllText(checkpoint))!;
    foreach(var actor in new[]{a,b}) Check(saved[actor]==Read(actor),$"reloaded balance {actor}");
}
void Select(string who)
{
    var reply=Send(new(){["type"]="select",["careerId"]=who});
    Require(bridge.CharacterId==who && reply.All(x=>(string?)x["type"]!="select-failed"),"selection "+who);
    Send(new(){["type"]="hello"});
}
void Display(params int[] expected)
{
    var stateRow=Send(new(){["type"]="duty-sync"}).Single(x=>(string?)x["type"]=="duty-state");
    var present=stateRow["cleared"]!.AsArray().Select(x=>(int)x!).ToArray();
    string tag=$"actor={bridge.CharacterId} cleared=[{string.Join(",",present)}] expected=[{string.Join(",",expected)}]";
    Console.WriteLine("DUTY_TEST "+tag);
    Check(stateRow["active"]==null && present.SequenceEqual(expected),tag);
}
void Enter(int cfc)
{
    // The built-in start command skips the unlock quest only. All receipts use the real host.
    var enter=Command($"start {cfc}");
    Require(enter.Any(x=>Accepted(x) && (string?)x["action"]=="enter") &&
        duty.Active?.Duty.Cfc==cfc && bridge.InDuty && !bridge.InDutyWorld,"start "+cfc);
}
void Leave()
{
    Require(Command("leave").Any(x=>Accepted(x) && (string?)x["action"]=="return") && !bridge.InDuty,"return");
}
void Abort()
{
    var before=Read(bridge.CharacterId);
    Enter(4);
    var d=duty.Active!.Duty;
    var boss=d.Bosses.Single(x=>x.Role=="final").BNpcNameId;
    Require(duty.OnInstanceDefeat(d.Territory+1,boss,false,1)==null &&
        duty.OnInstanceDefeat(d.Territory,boss,true,2)==null && duty.Active.Phase==DutyPhase.Entered,"invalid field event");
    Require(Command("wipe").Any(x=>Accepted(x) && (int?)x["wipes"]==1),"wipe");
    Leave();
    Check(before==Read(bridge.CharacterId),"failed run changed balances");
}
void Clear(int cfc,bool first)
{
    var id=bridge.CharacterId; var other=id==a ? b : a;
    var before=Read(id); var unaffected=Read(other);
    var row=duty.Catalog.Duties[cfc];
    var raw=duty.ClearExp[cfc];
    var expectedXp=(long)Math.Round(raw*(double)RunService.CareerExperienceToNext(before.Level)/xp[before.Level-1]);
    Require(raw>0 && expectedXp>0 && row.ClearGil>0,"nonzero rewards");
    Enter(cfc);
    var boss=row.Bosses.Single(x=>x.Role=="final");
    var target=boss.RequiredSpawn.GetValueOrDefault();
    object? Event()=>duty.OnInstanceDefeat(row.Territory,boss.BNpcNameId,false,10,target.Instance,target.Base);
    var result=Event() as JsonObject;
    Require(result!=null && Accepted(result) && (string?)result["action"]=="award","field receipt "+cfc);
    // Use the existing Bridge consumer for a server-originated event. No client boss-down injection.
    typeof(Bridge).GetMethod("DutyAnswer",flags)!.Invoke(bridge,[result]);
    var award=bridge.Drain().Select(x=>JsonNode.Parse(x)!.AsObject()).Single(x=>Accepted(x) && (string?)x["action"]=="award");
    var after=Read(id);
    var gil=first && before.Gil+row.ClearGil<=InvContainers.MaxGil ? row.ClearGil : 0;
    var firstStore=!before.StoreRows.Split(',').Contains(cfc.ToString());
    int crystals=store ? StoreCurrency.DutyClear("dungeon",row.LevelSync,firstStore) : 0;
    Console.WriteLine($"DUTY_TEST actor={id} cfc={cfc} first={award["firstClear"]} gil={before.Gil}->{after.Gil} delta={after.Gil-before.Gil} expected={gil} rawExp={award["exp"]} careerExp={after.Xp-before.Xp}/{expectedXp} crystals={after.Crystals-before.Crystals}/{crystals}");
    Check((bool?)award["firstClear"]==first && (long?)award["gil"]==gil && after.Gil-before.Gil==gil,$"Gil or firstClear {id} {cfc}");
    Check((long?)award["exp"]==raw && after.Xp-before.Xp==expectedXp,$"XP {id} {cfc}");
    Check(after.Clears==before.Clears+(store?1:0) && after.Crystals==before.Crystals+crystals &&
        (store ? after.StoreRows.Split(',').Contains(cfc.ToString()) : after.StoreRows==before.StoreRows),$"Store {id} {cfc}");
    Check(Event()==null && after==Read(id),"duplicate event");
    Leave();
    Check(after==Read(id) && unaffected==Read(other),"return or cross-character balance");
}
void Boundary()
{
    var current=bridge.CharacterId;
    void Adjust(long amount,string label)
    {
        var response=service.ChangeGil(new Operation("precap-"+label,Bridge.Owner,current),amount);
        Require(response.Result.Accepted,"boundary preparation "+label);
    }
    // Leave one gil too little for the first payment. No partial grant, no catch-up on repeat.
    var full=duty.Catalog.Duties[2].ClearGil;
    var starting=Read(current).Gil;
    Adjust(InvContainers.MaxGil-full+1-starting,"over");
    Clear(2,true); Display(2,4);
    Adjust(-1,"exact");
    Clear(2,false);
    Require(duty.Catalog.Duties[3].ClearGil==full,"exact boundary sheet");
    Clear(3,true); Display(2,3,4);
    Check(Read(current).Gil==InvContainers.MaxGil,"exact boundary");
}
void MidDutySelection()
{
    // The host refuses switching while a duty owns this session.
    Enter(4);
    var former=duty.Active!;
    var before=Balances();
    var selection=Send(new(){["type"]="select",["careerId"]=b});
    var denied=selection.Any(x=>(string?)x["type"]=="select-failed" && (string?)x["careerId"]==b && (string?)x["reason"]=="instance-active");
    Console.WriteLine($"DUTY_TEST mid-select actor={bridge.CharacterId} instance-active={denied}");
    Check(denied && bridge.CharacterId==a && ReferenceEquals(former,duty.Active) && before[a]==Read(a) && before[b]==Read(b),
        "mid-session character isolation");
    if (duty.Active!=null) Leave();
}
Select(a);
switch (phase)
{
    case "seed":
        Display(); Abort(); Display();
        Clear(4,true); Display(4); Clear(4,false);
        Select(b); Display(); Abort(); Display(); Clear(4,true); Display(4);
        Select(a); Display(4); Clear(2,true); Display(2,4);
        break;
    case "resume":
    case "toggle":
        Display(2,4); Clear(4,false); Display(2,4); Clear(2,false);
        Select(b); Display(4); Clear(4,false); Display(4);
        if (phase=="toggle") Boundary();
        Select(a); Display(2,4);
        if (phase=="toggle") MidDutySelection();
        break;
    case "legacy":
        Display(); Clear(4,true); Display(4);
        break;
    case "upgrade":
        // A pre-ledger character without a Store claim has no payment proof.
        if (lane=="legacy-on") Display(4); else Display();
        Clear(4,lane=="legacy-off"); Display(4); Select(b); Display();
        break;
    case "reopen":
        Display(4); Clear(4,false); Select(b); Display(); Clear(4,true); Display(4);
        break;
}
File.WriteAllText(checkpoint,JsonSerializer.Serialize(Balances()));
Console.WriteLine($"DUTY_TEST {lane}/{phase} checks={checks} mismatches={failed}");

record Balance(long Gil,long Xp,int Level,long Clears,long Crystals,string StoreRows);
