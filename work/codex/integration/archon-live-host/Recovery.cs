using System.Numerics;
using System.Reflection;
using Reimagined.Combat;
using Reimagined.OriginalFront;
using Reimagined.Runs;

public static partial class Archon
{
    sealed partial class Scenario
    {
        // Close the very same front-session path used on EOF, without creating a socket.
        Attempt Disconnect(Attempt current, string phase, int tick, int kills)
        {
            var close = typeof(Bridge).GetMethod("CloseFrontSession",BindingFlags.Instance|BindingFlags.NonPublic);
            Need(close?.Invoke(h,null) is true && h.FieldHeld && h.Drain().Count==0,
                "front disconnect did not stop this instance");
            Need(Stage()==3 && !Paid() && Ticket()==current.Ticket,"disconnect consumed the ticket");
            Milestones.Add(new { disconnect=phase, tick, kills, seq=Stage(), issuedReward=Paid() });
            SavePoint(phase,3);
            return current with { Disconnected=true };
        }

        void Resume(Attempt previous, (long Gil,long Exp,int Item) expected)
        {
            // A deliberately conflicting default zone tests the recorded launch point.
            Login(Launch);
            Send(new { type="command", name="auto off" });
            var current=runs.GetCharacter(Bridge.Owner,id);
            Need(previous.Disconnected && battle.Current==null && !fields.InQuestBattle(id) &&
                !h.InDuty && !h.FieldHeld && current.Run is { DungeonId:"field.140",LevelCap:0 } &&
                current.Run.Id!=previous.Run && h.StudyPlayerFeet() is {} feet &&
                Vector3.Distance(feet,new(-662.24f,62.347f,-805.476f))<.2f &&
                !h.StudySnapshot()!.Enemies.Any(e=>Enemies.Contains(e.Id)),
                "missing public-field recovery at the quest marker");
            for (int i=0; i<4*CombatWorld.TicksPerSecond; ++i)
            {
                h.Tick();
                if (Drain().Any(row=>Kind(row) is "quest-battle-state" or "quest-result" or "duty-result" or "zone"))
                    throw new InvalidDataException("a disconnected run later emitted a result");
            }
            var v=View();
            Report.WriteLine($"recovery stage={Stage()} paid={Paid()} funds={Funds(Current())}/{expected} HP={v.Self.Health} " +
                $"inCombat={v.InCombat} hostile={string.Join(',',v.Monsters.Where(m=>m.State=="engaged").Select(m=>m.Id))}");
            Need(Stage()==3 && !Paid() && Funds(Current())==expected,"stale win or reward after restart");
            if (v.InCombat) ClearAggro(v);
            Need(fields.CanInteract(id),"interaction still blocked after clearing the marker");
            Reject(Arrival, "arrival after a disconnected attempt");
            Milestones.Add(new { restarted=true, stage=Stage(), afterTicks=4*CombatWorld.TicksPerSecond,
                field=Zone, award=Paid(), newFieldRun=true });
        }

        void ClearAggro(Reimagined.Server.FieldWorldView field)
        {
            // The public approach is not a sanctuary. A real nearby spawn can engage
            // while waiting for the discarded instance's return delay to expire.
            var hostiles=field.Monsters.Where(m=>m.State=="engaged").Select(m=>m.Id).ToArray();
            Need(hostiles.Length>0 && hostiles.All(m=>m.StartsWith("m140.",StringComparison.Ordinal)),
                "unexpected opposition at the marker");
            Reject(()=>Prompt("battle-enter"),"entry during outdoor combat");
            var before=Funds(Current());
            int elapsed=0, nextAction=1;
            var spells=new List<int>();
            string? target=null;
            while (fields.InCombat(id) && ++elapsed<=90*CombatWorld.TicksPerSecond)
            {
                if (elapsed>=nextAction)
                {
                    var snap=h.StudySnapshot()!;
                    var me=snap.Actors.Single(a=>a.Id==id);
                    var enemy=snap.Enemies.FirstOrDefault(e=>e.Health>0 && hostiles.Contains(e.Id));
                    if (me.Cast==null && me.NextCastAt<=snap.Tick && enemy!=null)
                    {
                        if (target!=enemy.Id)
                        {
                            target=enemy.Id;
                            Send(new {type="player-target",target});
                        }
                        int actionId = me.Mana<1800 ? (me.UmbralIce>0 ? 142 : 154) : me.AstralFire>0 ? 141 : 152;
                        var reply=Send(new { type="request",seq=++serial,actionId,target })
                            .Single(m=>Kind(m)=="result");
                        if (Ok(reply)) spells.Add(actionId);
                        else if (elapsed<90) Console.WriteLine("field cast refused: " + reply["reason"]);
                    }
                    nextAction=elapsed+6;
                }
                h.Tick();
                if (Drain().Any(row=>Kind(row) is "quest-battle-state" or "quest-result" or "duty-result" or "zone"))
                    throw new InvalidDataException("old battle produced a late result during outdoor combat");
            }
            var after=Funds(Current());
            Report.WriteLine($"field action elapsed={elapsed} combat={fields.InCombat(id)} HP={View().Self.Health} " +
                $"after={after} before={before} kills={string.Join(',',fields.KillEvents.Select(k=>k.MonsterId))} " +
                $"recent={string.Join(',',View().RecentKills.Select(k=>k.MonsterId))} monsters={string.Join(',',View().Monsters.Where(m=>hostiles.Contains(m.Id)).Select(m=>m.State))}");
            Need(spells.Count>0 && fields.CanInteract(id) && hostiles.All(m=>fields.KillEvents.Any(k=>k.TerritoryId==Launch && k.MonsterId==m)) &&
                after.Item==before.Item && Stage()==3 && !Paid(),"outdoor combat not resolved cleanly");
            Milestones.Add(new { outdoorCombat=true, hostiles, spells, elapsed, gil=after.Gil-before.Gil,
                careerExp=after.Exp-before.Exp, seq=Stage(), preventedEntry=true });
            Report.WriteLine($"cleared {string.Join(',',hostiles)} in {elapsed} ticks; field EXP {after.Exp-before.Exp}");
        }

        public static void Restart(Reimagined.OriginalFront.Args config)
        {
            Attempt mid, delay;
            (long Gil,long Exp,int Item) expected;
            using (var initial=Open(config))
            {
                var test=new Scenario(initial,config.StateDir);
                test.Login(212);
                test.ToPrompt();
                expected=test.Funds(test.Current());
                mid=test.RunBattle(false,null,"mid-fight");
            }
            var resume=config with { Territory=212, TestCareerLevel=0 };
            using (var second=Open(resume))
            {
                var test=new Scenario(second,config.StateDir);
                test.Resume(mid,expected);
                expected=test.Funds(test.Current());
                delay=test.RunBattle(false,mid,"pending-return");
            }
            using (var third=Open(resume))
            {
                var test=new Scenario(third,config.StateDir);
                test.Resume(delay,expected);
                var final=test.RunBattle(false,delay);
                Need(final.Run!=mid.Run && final.Ticket!=mid.Ticket,"reused first run or ticket");
                test.ReportAfterWin(Field<QuestCatalog>(third,"quests").Find(Quest)!);
            }
        }
    }
}
