using Reimagined.Combat;
using Reimagined.Runs;
using System.Text.Json;
var cat=JobData.LoadManifest(Path.Combine(args[0],"data/jobs"));int checks=0;
void Check(bool ok,string why){if(!ok)throw new Exception(why);checks++;}
RunState Kit(string job,int level,bool original=true){var run=new RunState{Id="offline-"+job,CharacterId="offline",JobId=job,BuildId=cat.Builds.First(b=>b.JobIds.Contains(job)).Id,PermanentLevelAtEntry=level,OriginalKit=original,AbilityQuestsAtEntry=cat.Abilities.Select(a=>a.RequiredQuestId).Where(q=>q>0).ToHashSet()};foreach(var a in cat.Abilities.Where(a=>a.JobIds.Contains(job)&&a.MinPermanentLevel<=level))run.Abilities[a.Id]=1;return run;}
CombatWorld World(RunState run){var w=new CombatWorld(cat,new EncounterDefinition("offline","offline",[new EnemyDefinition("dummy","offline",new CombatPoint(0,8),10000000,true,30,Attacks:[])]));w.AddActor("p",run,new CombatPoint(0,0));w.SetAutoCast("p",false);return w;}
var run=Kit("THM",10);run.Abilities.Clear();run.Abilities["thm.fire"]=1;run.Abilities["thm.quick_incantation"]=1;var w=World(run);Check(w.RequestAbility("p","thm.fire","dummy").Accepted,"fire refused");Check(w.Snapshot().Actors.Single().Cast!.CompletesAt-w.Tick==120,"original kit 0.85 still active");
foreach(var (job,level,maximum) in new[]{("ARC",50,2),("BRD",50,2),("BRD",84,3)}){var a=World(Kit(job,level)).Snapshot().Actors.Single();Check(a.ArrowCharges?.Maximum==maximum,$"arrow {job} {level}");}
var mf=cat.Ability("blm.manafont").Gameplay;Check(mf.GetProperty("cooldownSeconds").GetInt32()==100,"manafont base");Check(mf.GetProperty("cooldownByPermanentLevel").GetProperty("30").GetInt32()==120&&mf.GetProperty("cooldownByPermanentLevel").GetProperty("84").GetInt32()==100,"manafont level trait");
var ice=Kit("THM",10);ice.Abilities.Clear();foreach(var id in new[]{"thm.blizzard","thm.fire","thm.umbral_aspects"})if(cat.Abilities.Any(a=>a.Id==id))ice.Abilities[id]=1;foreach(var a in cat.Abilities.Where(a=>a.Category==AbilityCategory.Innate&&a.JobIds.Contains("THM")&&a.MinPermanentLevel<=10))ice.Abilities[a.Id]=1;
w=World(ice);Check(w.RequestAbility("p","thm.blizzard","dummy").Accepted,"blizzard refused");w.Advance(151);Check(w.Snapshot().Actors.Single().UmbralIce>0,"no UI");Check(w.RequestAbility("p","thm.fire","dummy").Accepted,"fire in ice refused");w.Advance(121);var elem=w.Snapshot().Actors.Single();Check(elem.UmbralIce==0&&elem.AstralFire==0,"fire must only clear ice");
var whm=Kit("WHM",60);whm.Abilities["cnj.stone"]=1;w=World(whm);Check(w.Snapshot().Actors.Single().Resources!["lily"].GenerationElapsedMs==0,"initial lily timer");w.SetTarget("p","dummy");Check(w.RequestAbility("p","cnj.stone","dummy").Accepted,"WHM stone refused");w.Advance(420);var lily=w.Snapshot().Actors.Single().Resources!["lily"];Check(lily.GenerationActive&&lily.GenerationElapsedMs>0&&lily.GenerationElapsedMs<20000,"lily progress missing");
var songClock=new BardSongSnapshot("brd.test",0,2700,null);long combatTick=900,hostTick=90000;
Check(songClock.RemainingMilliseconds(combatTick)==30000,"song must use combat epoch, not host epoch");
Check(songClock.RemainingMilliseconds(hostTick)==0,"test clocks must expose wrong-clock failure");
Check(songClock.RemainingMilliseconds(0)==45000&&songClock.RemainingMilliseconds(2800)==0,"song timer clamp");
Console.WriteLine(JsonSerializer.Serialize(new{status="PASS",checks,scope="public CombatWorld and catalog, no state/listeners/game"}));
