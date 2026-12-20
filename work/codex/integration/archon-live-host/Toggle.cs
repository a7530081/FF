using Reimagined.Combat;

public static partial class Archon
{
    sealed partial class Scenario
    {
        // Fresh visitor to the same approach as the recovered 70057 character.
        // Observe only normal aggro. Never start or stop combat by a test command.
        public void VerifySoloToggle()
        {
            const string actor="m140.4308071";
            Equip();
            Place(Launch,-662.24,62.347,-805.476);
            Send(new {type="command",name="auto off"});
            for (int i=0; i<4*CombatWorld.TicksPerSecond; ++i) { h.Tick(); Drain(); }
            var field=View();
            var enemy=field.Monsters.Single(m=>m.Id==actor);
            Need(!h.Auto && field is { InCombat:true,Companions.Count:0 } && enemy.State=="engaged" &&
                field.Self.Health<field.Self.MaxHealth && !fields.CanInteract(id),
                "expected the nearby public-field enemy to attack an ungrouped player");
            Send(new {type="player-target",target=actor});
            var previous=fields.KillEvents.Count;
            foreach (var enabled in new[]{true,false,false})
            {
                var cmd=enabled ? "auto on" : "auto off";
                var current=View();
                Send(new {type="command",name=cmd});
                string? immediate=View().Monsters.SingleOrDefault(m=>m.Id==actor)?.State;
                h.Tick();
                Drain();
                var after=View();
                var still=after.Monsters.SingleOrDefault(m=>m.Id==actor);
                var detail=$"{cmd}, solo. {actor}: before={current.Monsters.SingleOrDefault(m=>m.Id==actor)?.State}, " +
                    $"immediate={immediate}, one tick={still?.State}, inCombat={after.InCombat}, " +
                    $"HP={after.Self.Health}/{after.Self.MaxHealth}, kill delta={fields.KillEvents.Count-previous}";
                Console.WriteLine(detail);
                Report.WriteLine(detail);
                Need(h.Auto==enabled && after is { InCombat:true,Companions.Count:0 } && !fields.CanInteract(id) &&
                    immediate=="engaged" && still is { State:"engaged",Health:>0 } && still.Generation==enemy.Generation &&
                    fields.KillEvents.Count==previous && h.StudySnapshot()!.Enemies.Any(e=>e.Id==actor && e.Health>0),
                    "toggle dropped aggro without a companion change");
                Milestones.Add(new { cmd, actor, immediate, nextTick=still!.State, after.InCombat, still.Generation,
                    companions=after.Companions.Count, killDelta=fields.KillEvents.Count-previous });
            }
        }
    }
}
