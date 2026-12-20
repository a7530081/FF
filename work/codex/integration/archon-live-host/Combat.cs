using System.Reflection;
using System.Text.Json.Nodes;
using Reimagined.Combat;
using Reimagined.OriginalFront;
using Reimagined.Runs;
using Reimagined.Server;

public static partial class Archon
{
    sealed partial class Scenario
    {
        static readonly string[] Enemies = ["qb5060.opening","qb5060.a","qb5060.b","qb5060.c","qb5060.d","qb5060.return"];
        sealed record Attempt(string Nonce, string Run, Guid Ticket, bool Disconnected=false);
        Guid Ticket()
        {
            var p = Current().ClientQuests?.Active.GetValueOrDefault(Quest);
            var ticket = typeof(QuestProgress).GetProperty("Trial5060Attempt",BindingFlags.NonPublic|BindingFlags.Instance);
            return p==null ? Guid.Empty : (Guid)(ticket?.GetValue(p) ?? throw new InvalidOperationException("attempt missing"));
        }
        FieldWorldView View() => fields.View(Current(),Field<long>(h,"tick")) ?? throw new InvalidDataException("missing field");
        SlotChange[] Slots() => runs.GetInventorySnapshot(Op("durability")).Slots
            .OrderBy(x=>x.Container).ThenBy(x=>x.Slot).ToArray();
        void CheckKnockoutWear(SlotChange[] before)
        {
            var expected = before.Select(s => s.Container==InvContainers.Equipped && s.Quantity>0
                ? s with { Condition=Math.Max(0,s.Condition-RunService.DurabilityPerKo) } : s).ToArray();
            int worn = expected.Zip(before).Count(pair=>pair.First.Condition<pair.Second.Condition);
            Need(worn==Gear.Length && expected.SequenceEqual(Slots()),"incorrect KO wear or unintended inventory change");
            Milestones.Add(new { naturalKnockout=true, worn, conditionLost=RunService.DurabilityPerKo });
        }
        Attempt RunBattle(bool interrupt,Attempt? priorNonce,string? disconnect=null,bool knockout=false)
        {
            var expected = interrupt ? "abandoned" : knockout ? "lost" : "won";
            var preflight=Ledger(!knockout);
            var equipment=knockout ? Slots() : null;
            var kills = fields.KillEvents.ToArray();
            Advance(Prompt(),3);
            Need(battle.Current==null && !fields.InQuestBattle(id) && Ledger(!knockout)==preflight,
                "check changed battle or rewards");
            Advance(Prompt("battle-enter"),3);
            var active = battle.Current ?? throw new InvalidOperationException("battle did not open");
            var run = runs.GetCharacter(Bridge.Owner,id).Run?.Id ?? throw new InvalidDataException("no active run");
            var attempt = new Attempt(active.Nonce,run,Ticket());
            Need(active.Def.QuestId==Quest && active.Def.QuestBattleId==Battle && active.Phase=="running" &&
                fields.InQuestBattle(id) && Zone==Arena && attempt.Ticket!=Guid.Empty &&
                (priorNonce==null || ((priorNonce.Disconnected || attempt.Nonce!=priorNonce.Nonce) && attempt.Run!=priorNonce.Run && attempt.Ticket!=priorNonce.Ticket)),
                "stale or missing run identity");
            var paths = fields.WaitQuestBattleRoutes(id,TimeSpan.FromSeconds(20));
            Need(paths.Missing.Count==0,"grounded enemy paths missing");
            var initial = View();
            Need(initial is {TerritoryId:Arena,QuestBattle:{QuestId:Quest,QuestBattleId:Battle},Companions.Count:0} &&
                initial.QuestBattle.Enemies.Select(e=>e.MonsterId).ToHashSet().SetEquals(Enemies),
                "wrong encounter or credited companions");
            var spawns = new Dictionary<string,int>();
            var deaths = new Dictionary<string,int>();
            var damages = new Dictionary<string,int>();
            var actions = new SortedSet<int>();
            var incoming = new List<(int Wave,int Tick,int Damage,int Health,int Max)>();
            int priorWave=0, maxHp=initial.Self.MaxHealth;
            var waves = new HashSet<int>();
            var results = new List<JsonObject>();
            var states = new List<JsonObject>();
            var returns = new List<JsonObject>();
            var zones = new List<JsonObject>();
            var order = new List<string>();
            int tick=0, fieldEnded=-1, ended=-1, finalHpFloor=-1, recovery=-1, hpAtWin=-1, hpLast=initial.Self.Health;
            string? target=null;
            string? endReason=null;
            int restoredHp=-1;
            bool bound=false;
            void Observe(IEnumerable<JsonObject> rows)
            {
                foreach (var row in rows)
                {
                    switch (Kind(row))
                    {
                        case "spawn" when (string?)row["id"] is string actor && Enemies.Contains(actor):
                            spawns.TryAdd(actor,(int)row["hpMax"]!);
                            break;
                        case "effect" when (string?)row["source"]==id && (string?)row["target"] is string enemy &&
                            Enemies.Contains(enemy) && (bool?)row["heal"]==false && (int?)row["amount"] is >0 and var dealt:
                            damages[enemy]=damages.GetValueOrDefault(enemy)+dealt;
                            actions.Add((int)row["actionId"]!);
                            break;
                        case "quest-battle-state" when (string?)row["phase"] is "abandoned" or "won" or "lost":
                            order.Add($"state-{tick}");
                            states.Add(row);
                            ended=tick;
                            break;
                        case "quest-result":
                            order.Add($"advance-{tick}");
                            Need(fieldEnded>=0 && states.Count==1 && (int?)row["questId"]==Quest,
                                "advance before confirmed victory");
                            results.Add(row);
                            break;
                        case "duty-result":
                            order.Add($"return-{tick}");
                            returns.Add(row);
                            break;
                        case "zone":
                            order.Add($"zone-{tick}");
                            zones.Add(row);
                            break;
                    }
                }
            }

            Observe(Send(new { type="sync" }));
            Observe(Send(new { type="ready" }));
            Observe(Send(new { type="command",name="auto on" }));
            var deadline=300*CombatWorld.TicksPerSecond;
            for (tick=1; tick<=deadline && zones.Count==0; ++tick)
            {
                h.Tick();
                Observe(Drain());
                if (zones.Count!=0) break;
                var frame = View();
                var fight = frame.QuestBattle ?? throw new InvalidDataException($"no battle at tick {tick}");
                if (frame.Self.Health<hpLast && frame.Self.MaxHealth==maxHp)
                    incoming.Add((priorWave,tick,hpLast-frame.Self.Health,frame.Self.Health,maxHp));
                hpLast=frame.Self.Health;
                maxHp=frame.Self.MaxHealth;
                priorWave=fight.Wave;
                if (waves.Add(fight.Wave)) Console.WriteLine($"battle wave {fight.Wave} at {tick}, HP {hpLast}");
                if (fight.Outcome!=null && fieldEnded<0)
                {
                    fieldEnded=tick;
                    order.Add($"world-{tick}");
                    hpAtWin=hpLast;
                    endReason=fight.OutcomeReason;
                    Observe(Send(new {type="command",name="auto off"}));
                    Need(Stage()==3 && !Paid(),"quest advanced before result delay");
                }
                foreach (var e in fight.Enemies.Where(e=>e.State=="dead"))
                    if (deaths.TryAdd(e.MonsterId,tick)) Console.WriteLine($"dead {e.MonsterId} at {tick}");
                var boss=frame.Monsters.FirstOrDefault(m=>m.Id=="qb5060.return");
                if (boss is { Health:1 } && finalHpFloor<0) finalHpFloor=tick;
                if (boss is { Health:>1 } && finalHpFloor>0 && recovery<0)
                {
                    recovery=tick;
                    restoredHp=boss.Health;
                    var snapshot=h.StudySnapshot()!;
                    var self=snapshot.Actors.Single(a=>a.Id==id);
                    bound=self.Statuses?.Any(s=>s.Id=="bind" && s.SourceId==boss.Id && s.ExpiresAt>snapshot.Tick)==true;
                    Need(bound && restoredHp==(boss.MaxHealth*55L+99)/100,"recovery or bind did not apply");
                }
                if (fields.KillEvents.Count!=kills.Length || !frame.RecentKills.All(k=>k.TerritoryId!=Arena))
                    throw new InvalidDataException("arena leaked outdoor kill credit");
                if ((disconnect=="mid-fight" && deaths.Count==1 && fight.Wave==2 && damages.Count>0) ||
                    (disconnect=="pending-return" && fieldEnded>0 && fight.Outcome=="won" && deaths.Count==6 &&
                     bound && tick==fieldEnded+CombatWorld.TicksPerSecond))
                {
                    Need(Stage()==3 && !Paid() && states.Count==0 && results.Count==0 && returns.Count==0 &&
                        Ledger(!knockout)==preflight && hpLast>0,"unexpected advance before disconnect");
                    return Disconnect(attempt,disconnect,tick,deaths.Count);
                }
                if (fieldEnded>=0) continue;
                if (knockout && fight.Wave>=2)
                {
                    // Stop casting and let the real reinforcement pack defeat the player.
                    // Do not issue a loss command or alter health, timing, aggro or the outcome.
                    if (h.Auto) Observe(Send(new { type="command", name="auto off" }));
                    continue;
                }
                if (interrupt && deaths.TryGetValue(Enemies[0],out var firstDeath) && tick>=firstDeath+12)
                {
                    // Interrupt a real fight after a kill, before the remaining enemies can die.
                    Observe(Send(new {type="command",name="auto off"}));
                    Observe(Send(new { type="quest-battle-op",op="leave",mode="abandon" }));
                    Need(fields.QuestBattleOutcome(id)=="abandoned" && Stage()==3 && !Paid(),
                        "normal leave request failed");
                    fieldEnded=tick;
                    order.Add($"world-{tick}");
                    continue;
                }
                var next=frame.Monsters.FirstOrDefault(m=>m.Health>0 && Enemies.Contains(m.Id));
                if (next!=null && next.Id!=target)
                {
                    target=next.Id;
                    Observe(Send(new {type="player-target",target}));
                }
            }
            var intake = incoming.GroupBy(x=>x.Wave).Select(g=>new {wave=g.Key, hits=g.Count(), total=g.Sum(x=>x.Damage),
                maxHp=g.Max(x=>x.Max), after=g.Last().Health, damage=g.Select(x=>x.Damage).ToArray() }).ToArray();
            Console.WriteLine("Health losses by wave " + System.Text.Json.JsonSerializer.Serialize(intake));
            var actual = states.FirstOrDefault();
            Report.WriteLine($"attempt {attempt.Nonce} expected={expected} got={actual?["outcome"]} reason={endReason}, " +
                $"spawned={spawns.Count} dead={deaths.Count} damage={damages.Values.Sum()} hp={hpLast}, " +
                $"ended={fieldEnded}/{ended} returned={tick} advances={results.Count} stage={Stage()}");
            Need(states.Count==1 && (string?)actual!["outcome"]==expected && (int?)actual["questBattleId"]==Battle &&
                (int?)actual["questId"]==Quest && fieldEnded>0 && (knockout ? ended>=fieldEnded : ended>fieldEnded) && ended<=tick && tick<=deadline,
                $"battle not resolved normally: {actual}, wave={string.Join(',',waves)}, actions={string.Join(',',actions)}");
            Need(returns.Count==1 && Ok(returns[0]) && (string?)returns[0]["kind"]=="quest-battle" &&
                (string?)returns[0]["outcome"]==expected && (int?)returns[0]["cfc"]==865 &&
                (int?)returns[0]["questBattleId"]==Battle && (int?)returns[0]["returnTerritory"]==Launch &&
                zones.Count==1 && (int?)zones[0]["territory"]==Launch && Zone==Launch && View().TerritoryId==Launch &&
                battle.Current==null && !fields.InQuestBattle(id) && !h.InDuty && !fields.LevelSync.ContainsKey(Arena),
                "battle did not return exactly once to zone 140");
            Need(fields.KillEvents.SequenceEqual(kills) && !Paid() && Ledger(!knockout)==preflight,
                "arena leaked outdoor rewards, quest payout or kill credit");
            Need(deaths.ContainsKey(Enemies[0]) && damages.GetValueOrDefault(Enemies[0])>0 &&
                spawns.GetValueOrDefault(Enemies[0])>0,"no observed first enemy defeat");
            if (knockout)
            {
                Need(hpAtWin==0 && waves.Contains(2) && intake.Sum(x=>x.total)>0 && deaths.Count==1 &&
                    Stage()==3 && results.Count==0 && View().Self.Health>0,"missing natural KO, recovery or retained stage");
                CheckKnockoutWear(equipment!);
            }
            else if (interrupt)
            {
                Need(Stage()==3 && results.Count==0 && deaths.Count<Enemies.Length,"abandonment changed stage");
            }
            else
            {
                Need(Stage()==4 && results.Count==1 && Ok(results[0]) && (long?)results[0]["ctx"]==0 &&
                    (int?)results[0]["entry"]?["seq"]==4,"missing or duplicate earned advance");
                Need(deaths.Keys.ToHashSet().SetEquals(Enemies) && spawns.Keys.ToHashSet().SetEquals(Enemies) &&
                    damages.Keys.ToHashSet().SetEquals(Enemies) && waves.Count>=3,
                    "must spawn, fight and defeat every actor");
                Need(Enemies[1..5].All(k=>deaths[k]>deaths[Enemies[0]] && deaths[k]<deaths[Enemies[5]]) &&
                    finalHpFloor>0 && recovery-finalHpFloor>=CombatWorld.TicksPerSecond/2 && deaths[Enemies[5]]>=recovery &&
                    fieldEnded-deaths[Enemies[5]]>=CombatWorld.TicksPerSecond && hpAtWin>0, "phase ordering, recovery or survival mismatch");
            }
            var landing=View().Self;
            Milestones.Add(new { battle=Battle, attempt.Nonce, uniqueRunAndTicket=priorNonce!=null, actual=expected,
                spawns, waves, damages, actions, intake, deaths, finalHpFloor, recovery, restoredHp, bound, fieldEnded, ended, endReason, hpAtWin, order,
                returned=tick, zone=Zone, landing=new { landing.X,landing.Y,landing.Z }, rewardsBeforeReport=false,
                outdoorKills=fields.KillEvents.Count-kills.Length, advances=results.Count, seq=Stage() });
            Ready();
            for (var i=0; i<CombatWorld.TicksPerSecond; i++) { h.Tick(); Observe(Drain()); }
            Need(!h.Auto && fields.CanInteract(id),"unexpected outdoor engagement after leaving");
            Need(returns.Count==1 && states.Count==1 && zones.Count==1 && results.Count==((interrupt || knockout) ? 0 : 1),
                "delayed duplicate event");
            return attempt;
        }
    }
}
