internal sealed partial class FieldObjectives
{
    private void Command(string key,object payload)
    {
        Check(fields.Command(Career(),Op("field"),key,JsonSerializer.SerializeToElement(payload),tick,out _),
            "Field command not handled: "+key);
    }
    private FieldWorldView View()=>fields.View(Career(),tick)??throw new InvalidDataException("No field session");
    private void Visit(int territory,Vector3 point,bool combat)
    {
        Leave();
        var collision=fields.Territories[territory].Map.Collision;
        var home=FieldTerritory.Stand(collision,point,1.5f,6f)??throw new InvalidDataException("No floor "+point);
        var eye=Vector3.UnitY*PcbCombatGeometry.SightHeight;
        Vector3? arrival=null;
        foreach(var offset in new[]{Vector3.Zero,Vector3.UnitX,-Vector3.UnitX,Vector3.UnitZ,-Vector3.UnitZ})
        {
            if (combat && offset==Vector3.Zero) continue;
            var available=FieldTerritory.Stand(collision,home+offset*2,1.5f,3f);
            if(available is {} p && collision.Mover.CanStandAt(p) && (!combat ||
                collision.World.HasLineOfSight(p+eye,home+eye))) { arrival=p; break; }
        }
        if (arrival==null) throw new InvalidDataException("No standable arrival "+point);
        fields.EnterAt(Career(),territory,arrival.Value,0,++tick);
        zone=territory;
        Command("territory-ready",new{});
        host.RefreshSpawns();
        fields.Tick(++tick);
        fields.Tick(++tick);
        feet=fields.Inspect(Actor).Feet;
        Check(fields.Present(Actor) && Vector3.Distance(feet.Value,point)<=6 && View().TerritoryId==territory,
            $"Field arrival {feet} expected {point}");
        Check(fields.QuestSpawnIssues.Count==0,string.Join(" | ",fields.QuestSpawnIssues));
    }
    private Death[] Fight(string targetId)
    {
        var world=fields.WorldOf(Actor);
        int count=kills.Count;
        var monster=View().Monsters.Single(m=>m.Id==targetId);
        Check(monster.Health>0 && monster.Level==50,"No live level-50 target "+targetId);
        Command("territory-engage",new {targetId});
        for(int n=0;n<60*150 && count==kills.Count;n++)
        {
            fields.Tick(++tick);
            if(n%300==0) _=View();
        }
        Check(count<kills.Count,$"No defeat of {targetId} at {tick}, hp={View().Monsters.SingleOrDefault(m=>m.Id==targetId)?.Health}");
        Check(fields.TakeDefeats(Peer,world,tick).Length==0 &&
              fields.TakeDefeats(Actor,new CombatWorld(jobs),tick).Length==0 &&
              fields.TakeDefeats(Actor,world,tick-1).Length==0,"Wrong character, world or premature read took a defeat");
        // All positive field inputs are consumed here. No manufactured death or primitive kill event is accepted.
        var batch=fields.TakeDefeats(Actor,world,tick);
        Check(batch.Length==kills.Count-count && batch.Length>0 &&
            fields.TakeDefeats(Actor,world,tick).Length==0,"Unconfirmed, lost or replayed defeat batch");
        for(int i=0;i<batch.Length;i++)
        {
            var (actor,key,observed)=kills[count+i];
            var (kill,spawn)=batch[i];
            Check(actor==Actor && observed==kill && kill.Tick==tick && kill.TerritoryId==zone &&
                kill.MonsterId==spawn.Id && kill.BNpcNameId==spawn.BNpcNameId && kill.Level==spawn.Level &&
                key.EndsWith("-"+spawn.Id+"-"+kill.Generation,StringComparison.Ordinal),"Death and placement differ");
        }
        feet=fields.Inspect(Actor).Feet;
        return batch;
    }
    private void Ordinary(int name,string monsterId)
    {
        string before=Fingerprint();
        var changed=host.OnEnemyDefeated(name,"ordinary-"+(++serial),monsterId);
        Check(changed.Count==0 && Fingerprint()==before,"Name-only or direct kill changed quest");
    }
    private void DenyCredit(string why,Death death,QuestHost? target=null,string actor=Actor,int? duty=null)
    {
        var before=Fingerprint();
        var other=Fingerprint(Peer);
        var result=ExpansionFieldBridge.Credit(target??host,actor,death,duty);
        Check(result==null && Fingerprint()==before && Fingerprint(Peer)==other,"Unexpected field credit "+why);
        refusals++;
    }
    private void Credit(Death death)
    {
        var (kill,spawn)=death;
        if (Thorough)
        {
            Ordinary(kill.BNpcNameId,kill.MonsterId);
            DenyCredit("other character claim",death,peer,Peer);
            DenyCredit("host/character mismatch",death,peer,Actor);
            DenyCredit("duty",death,duty:4);
            DenyCredit("changed actor",death with {Kill=kill with {MonsterId=kill.MonsterId+".wrong"}});
            DenyCredit("changed generation",death with {Kill=kill with {Generation=kill.Generation+1}});
            DenyCredit("changed placement",death with {Spawn=spawn with {InstanceId=spawn.InstanceId+1}});
            DenyCredit("equal placement copy",death with {Spawn=spawn with {}});
            DenyCredit("wrong quest",death with {Spawn=spawn with {GroupId=id==Supply?"quest.67128":"quest.67121"}});
            int active=zone;
            zone=active==397?401:397;
            DenyCredit("wrong map",death);
            zone=active;
        }
        string other=Fingerprint(Peer);
        var response=ExpansionFieldBridge.Credit(host,Actor,death,null);
        Check(response!=null && Fingerprint(Peer)==other,"Confirmed death not credited or changed peer "+kill.MonsterId);
        CheckReply(JsonSerializer.SerializeToNode(response)!["entry"],"field defeat");
        credits++;
        events.Add(new { label, tick, level=kill.Level, zone, row=spawn.InstanceId, name=kill.BNpcNameId,
            basis=spawn.BNpcBaseId, generation=kill.Generation, seq=Current().Seq, vars=Current().Vars, mask=Current().PatrolMask });
        DenyCredit("same death twice",death);
        Ordinary(kill.BNpcNameId,kill.MonsterId);
        host.RefreshSpawns();
    }
    private void CheckReply(JsonNode? entry,string cause)
    {
        var actual=Current();
        Check(entry!=null && (int?)entry["quest"]==id && (int?)entry["seq"]==actual.Seq &&
            ((int?)entry["patrolMask"]??0)==actual.PatrolMask &&
            entry["vars"]!.AsArray().Select(v=>(int)v!).SequenceEqual(actual.Vars),
            $"Mismatched host snapshot after {cause}: {entry}");
    }
    private void Retreat(string monster)
    {
        int count=kills.Count;
        string before=JsonSerializer.Serialize(Current());
        fields.RetreatForCheck(Actor,monster,++tick);
        Check(fields.TakeDefeats(Actor,fields.WorldOf(Actor),tick).Length==0 &&
            kills.Count==count && JsonSerializer.Serialize(Current())==before,"Retreat credited");
        Leave();
    }
    private FieldSpawn SupplySite(int pos)
    {
        var sites=fields.Territories[397].Spawns.Where(s=>s.BNpcNameId==3471 && s.BNpcBaseId==4803)
            .OrderBy(s=>s.InstanceId).ToArray();
        Check(sites.Length==14 && sites[pos].InstanceId==2039700483L+pos,"Unexpected supply dataset");
        return sites[pos];
    }
    private Death SupplyFight(int pos)
    {
        var target=SupplySite(pos);
        Visit(397,target.Home,true);
        var death=Fight(target.Id).Single();
        Check(FieldWorlds.IsConfirmedSupplyDeath(death) && death.Spawn.InstanceId==target.InstanceId,
            "Unreviewed ambient kill");
        return death;
    }
    private StoryQuestSpawn[] Pending()=>runs.QuestFieldSpawns(Op("field-spawns")).Where(s=>s.QuestId==Patrol)
        .OrderBy(s=>s.LayoutInstanceId).ToArray();
    private string EventId(StoryQuestSpawn s)=>fields.QuestMonsters(Actor)
        .Single(m=>m.Id.StartsWith("q"+s.Key+".",StringComparison.Ordinal) && m.BNpcNameId==s.BNpcNameId).Id;
    private void VisitEvent(StoryQuestSpawn s)
    {
        Visit(401,new Vector3((float)s.X,(float)s.Y,(float)s.Z),true);
        Check(fields.QuestMonsters(Actor).Count==Pending().Length,"Unexpected active event monsters");
    }
}
