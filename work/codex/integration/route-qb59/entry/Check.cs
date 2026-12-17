using System.Text.Json;
using Reimagined.OriginalFront;
using Reimagined.Runs;

try
{
    int checks=0, serial=0;
    void Need(bool ok,string description)
    {
        if (!ok) throw new InvalidDataException(description);
        ++checks;
    }
    var root=Path.GetFullPath(args.Single());
    var output=new DirectoryInfo(Environment.CurrentDirectory);
    var bucket=output.Parent!;
    Need(bucket.Parent!.FullName==Path.Combine(root,"work","e27","suite","results") &&
        bucket.Name.StartsWith("qb59-entry-",StringComparison.Ordinal) &&
        Guid.TryParseExact(bucket.Name["qb59-entry-".Length..],"N",out _) &&
        Guid.TryParseExact(output.Name,"N",out _) &&
        !output.Attributes.HasFlag(FileAttributes.ReparsePoint) && !bucket.Attributes.HasFlag(FileAttributes.ReparsePoint),
        "Use the isolated entry/check.ps1 runner");
    var data=Path.Combine(root,"data","original-client");
    var dir=Path.Combine(data,"quest-battles");
    var index=Path.Combine(dir,"instance-bindings.json");
    var playable=Path.Combine(data,"quests","playable.json");
    var scratch=Directory.CreateDirectory(Path.Combine(output.FullName,Guid.NewGuid().ToString("N"))).FullName;
    const int quest=66347, npc=1006265, marker=4259892;
    static void Set(string key,string? value)=>Environment.SetEnvironmentVariable(key,value);
    foreach (var key in new[]{"OF_QB_PROMPT","OF_DUTY","OF_SCENES_NEW"}) Set(key,"1");
    Set("OF_QUEST_BATTLE","instance");
    var original=QuestBattleInstanceDef.Load(index);
    Need(!original.ContainsKey(quest) && !QuestCatalog.Load(playable).Battles.Served(quest),"default off");
    Set("OF_QB59_CONTEST","1");
    var catalog=QuestCatalog.Load(playable);
    var defs=QuestBattleInstanceDef.Load(index);
    Need(QuestContest.Ready(catalog) && defs.Count==original.Count+1 && original.Keys.All(defs.ContainsKey),"default table preserved");
    Need(defs[quest] is {QuestBattleId:59, HostTerritoryId:135, TerritoryTypeId:307,Cfc:354, LevelSync:34,
        TimeLimitMin:30,StartX:703.811,StartY:65.783,StartZ:-291.175,StartYaw:-1.9807,
        PromptSeq:1,BattleSeq:1,PromptScene:2,RequestKind:10,PromptActors:[("npc",npc)],AllBound:true},
        "same-stage placement and prompt");
    foreach (var (key,value) in new (string,string)[]{
        ("OF_QB59_CONTEST","0"),("OF_QB_PROMPT","0"),("OF_QUEST_BATTLE","aid-win"),("OF_DUTY","0"),
        ("OF_DUTY_COMBAT","0"),("OF_SCENES_NEW","0"),("OF_QB_BIND","Strict"),("OF_QB_WIRE","companions,noenemies"),
        ("OF_QB_WIRE","seq=early"),("OF_QB_WIRE","names=candidate"),("OF_QB_PROMPT_WIRE","check=none"),
        ("OF_QB_PROMPT_WIRE","yes=ct823")})
    {
        var old=Environment.GetEnvironmentVariable(key);
        Set(key,value);
        Need(!catalog.Battles.Served(quest) && !QuestBattleInstanceDef.Load(index).ContainsKey(quest),"fault: "+key+value);
        Set(key,old);
    }
    var localIndex=Path.Combine(scratch,"instance-bindings.json");
    var side=Path.Combine(scratch,"instance-qb59.json");
    File.Copy(index,localIndex);
    string source=File.ReadAllText(Path.Combine(dir,"instance-qb59.json")).Replace("\r\n","\n");
    void Closed(string reason)
    {
        var rows=QuestBattleInstanceDef.Load(localIndex);
        Need(!QuestBattlePrompt.BattleTable.Load(localIndex).Served(quest) && !rows.ContainsKey(quest) &&
            rows.Count==original.Count,"unsafe sidecar: "+reason);
    }
    Closed("absent");
    foreach (var bad in new[]{"", "{",new string('x',8193),source.Replace("4295468","4295504"),
        source.Replace("2074","2075"),source.Replace("4259892","4259893"),source.Replace("354","355")})
    {
        File.WriteAllText(side,bad);
        Closed("changed");
    }
    File.WriteAllText(side,source.Replace("\n","\r\n"));
    Need(QuestBattlePrompt.BattleTable.Load(localIndex).Served(quest),"line ending normalization");
    File.WriteAllText(localIndex,source);
    Need(!QuestBattlePrompt.BattleTable.Load(localIndex).Served(quest) &&
        !QuestBattleInstanceDef.Load(localIndex).ContainsKey(quest),"no override of a reserved identifier");
    var planned=QuestBattleInstanceHost.Story(defs[quest],"bound",[["wrong"]]);
    Need(planned is {QuestId:quest,QuestBattleId:59,TerritoryTypeId:307,Level:30,YesNoScene:2,
        Allies.Count:0,WinParams:["NO_ORDINARY_VICTORY"],Waves:[{Members.Count:3},{Trigger:"contest-bomb",Members.Count:1}]},
        "ordinary last-wave settlement disabled");
    Need(planned.Enemies.Select(e=>(e.LevelId,e.BNpcBaseId,e.BNpcNameId,e.Wave)).SequenceEqual(
        [(4295469L,1769,2073,1),(4295470L,1770,2074,1),(4295472L,1771,2075,1),(4295473L,1772,1385,2)]),
        "name rows, layouts and objective roles");
    using var battleData=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(dir,"59.json")));
    foreach(var e in planned.Enemies)
    {
        var point=battleData.RootElement.GetProperty("enemies").GetProperty("layout").EnumerateArray()
            .Single(r=>r.GetProperty("levelRow").GetInt64()==e.LevelId);
        Need(point.GetProperty("param").GetString()==e.Param && point.GetProperty("yaw").GetDouble()==e.Yaw &&
            point.GetProperty("position").EnumerateArray().Select(v=>v.GetDouble()).SequenceEqual([e.X,e.Y,e.Z]) &&
            point.GetProperty("nameCandidate").GetProperty("displayNameTC").GetString()==e.DisplayName,
            "source row "+e.LevelId);
    }
    using var runs=new RunService(JobData.LoadManifest(Path.Combine(root,"data","jobs")),
        Path.Combine(scratch,"synthetic.json"),saveMode:SaveMode.Deferred)
        { OriginalKitRuns=true, OriginalSoulCrystals=true, QuestLockInterim=false };
    runs.AttachItems(ItemCatalog.Load(Path.Combine(data,"items","items.json")),StarterData.Load(root));
    runs.AttachQuests(catalog);
    Operation Op(string name)=>new($"entry-{++serial}-{name}","local","synthetic");
    runs.CreateCharacter(Op("create"),"ACN");
    runs.GrantCareerExperience(Op("level"),"ACN",Enumerable.Range(1,29).Sum(RunService.CareerExperienceToNext));
    Need(!runs.QuestAccept(Op("early"),quest,1006264).Accepted,"real prerequisite still required");
    runs.QuestGrant(Op("synthetic-prior"),[66346]);
    Need(runs.QuestAccept(Op("accept"),quest,1006264).Accepted,"offer");
    int Stage()=>runs.GetQuestSnapshot(Op("read")).Active.Single(e=>e.Quest==quest).Seq;
    int territory=135, calls=0;
    bool busy=false, refused=false;
    QuestContest.Attempt? attempt=null;
    var pointOfReturn=new QuestBattleSpot(135,703.529,65.783,-288.749,0.1);
    Need(runs.SaveTownLocation("local","synthetic",new TownLocation(135,703.529,65.783,-288.749,0.1)),"saved launch");
    var host=new QuestBattleInstanceHost(defs,catalog,runs,Op,_=>{},QuestBattleInstanceHost.ParseTokens("companions"))
    {
        DutyOn=()=>true, SourceTerritory=()=>territory, Busy=()=>busy, ReadContestAttempt=()=>attempt,
        WavesOf=_=>throw new InvalidDataException("generic waves must not load"),
        EnterWorld=(def,story,companions)=>
        {
            ++calls;
            Need(!companions && story.WinParams.SequenceEqual(["NO_ORDINARY_VICTORY"]) &&
                story.Enemies.Count==4 && def.QuestId==quest,"solo entry");
            if (refused) return ("world-refused",pointOfReturn);
            attempt=runs.BeginQuestContest(Op("begin"),territory,npc,marker);
            Need(attempt is {Active:true},"contest admitted");
            return (null,pointOfReturn);
        }
    };
    var station=new StationTrial(StationTrial.FromEnvironment(),catalog,runs,Op,_=>{}) {Instance=host};
    QuestOutcome Check()=>station.BattleCheck(quest,59,npc,0,marker);
    QuestOutcome Enter()=>station.BattleEnter(quest,59,npc,0,marker);
    Need(Check().Accepted && Stage()==1 && calls==0 && host.Current==null,"prompt must have no side effects");
    foreach (var (qb,n,obj,inst) in new[]{ (58,npc,0,marker),(59,1006264,0,marker),(59,npc,2002284,marker),
        (59,npc,0,0),(59,npc,0,marker+1) })
        Need(!station.BattleCheck(quest,qb,n,obj,inst).Accepted && !station.BattleEnter(quest,qb,n,obj,inst).Accepted,
            "wrong battle or prompt site");
    Need(!station.BattleEnter(quest,59,npc,0,marker,1).Accepted,"no item action");
    var aid=new StationTrial(StationTrial.Parse(null,"aid-win"),catalog,runs,Op,_=>{});
    Need(!aid.BattleCheck(quest,59,npc,0,marker).Accepted && !aid.BattleEnter(quest,59,npc,0,marker).Accepted,
        "no artificial win");
    territory=137;
    Need(!Check().Accepted && !Enter().Accepted,"wrong territory");
    territory=135;
    busy=true;
    Need(!Check().Accepted && !Enter().Accepted && calls==0,"already busy");
    busy=false;
    refused=true;
    Need(!Enter().Accepted && calls==1 && host.Current==null && host.TakePendingEnter()==null && Stage()==1,
        "failed entry leaves a retry");
    refused=false;
    foreach(var reason in new[]{"lost","timeout","abandoned","stalemate","won"})
    {
        Need(Enter().Accepted && Stage()==1 && host.Current is {Phase:"running", Attempt:{Active:true}} &&
            ReferenceEquals(host.Current.Attempt,attempt),"unchanged until a proven return");
        Need(!Check().Accepted && !Enter().Accepted,"repeat entry");
        var enter=JsonSerializer.SerializeToElement(host.TakePendingEnter());
        Need(enter.GetProperty("territory").GetInt32()==307 && enter.GetProperty("cfc").GetInt32()==354 &&
            enter.GetProperty("x").GetDouble()==703.811 && enter.GetProperty("timeLimitS").GetInt32()==1800 &&
            enter.GetProperty("levelSync").GetInt32()==34 && host.TakePendingEnter()==null,"entry delivery once");
        var result=host.Result(reason);
        var expected=reason=="won"?"lost":reason;
        Need(result is {Quest.Count:0} && host.Current?.Phase==expected && Stage()==1 && attempt is {Active:false},
            "unproven outcome: "+reason);
        Need(host.Result("won")==null,"result at most once");
        var back=JsonSerializer.SerializeToElement(host.Return());
        Need(back.GetProperty("returnTerritory").GetInt32()==135 &&
            back.GetProperty("x").GetDouble()==pointOfReturn.X && back.GetProperty("y").GetDouble()==pointOfReturn.Y &&
            back.GetProperty("z").GetDouble()==pointOfReturn.Z && back.GetProperty("rot").GetDouble()==pointOfReturn.Rot &&
            back.GetProperty("outcome").GetString()==expected && host.Return()==null && Stage()==1 && Check().Accepted,
            "return to saved launch, not reporter");
    }
    Need(Enter().Accepted && host.Return()!=null && attempt is {Active:false} && Stage()==1,"interrupted return");
    Set("OF_QB59_CONTEST","0");
    Need(!Check().Accepted && !Enter().Accepted && Stage()==1,"disabled after attachment");
    Set("OF_QB59_CONTEST","1");
    Need(Check().Accepted,"gate restored after a fresh check");
    Need(!runs.QuestComplete(Op("report"),quest,1006266,-1).Accepted,"no completion without an actual race");
    Console.WriteLine($"PASS QB59 entry checks={checks} admissions={calls-1} rewards=0 client=false");
    return 0;
}
catch (Exception e)
{
    Console.Error.WriteLine(e);
    return 1;
}
