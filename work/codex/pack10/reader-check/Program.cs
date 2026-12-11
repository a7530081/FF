using Reimagined.Server;
var table=MonsterSkillTable.Read(args[0]) ?? throw new Exception("not loaded");
var kits=table.AllKits().ToList();
if(table.MobCount!=311 || kits.Count==0) throw new Exception("bad coverage");
if(!kits.SelectMany(x=>x.Kit).Any(x=>x.ActionId==351)) throw new Exception("missing351");
Console.WriteLine(System.Text.Json.JsonSerializer.Serialize(new {mobs=table.MobCount,kits=kits.Count,attacks=kits.Sum(x=>x.Kit.Count),status="actual MonsterSkillTable.Read loaded"}));
