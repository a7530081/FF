import sys; sys.path.insert(0, 'D:/Download/remake/work/e19/edits')
from ed import rep
TF = 'D:/Download/remake/work/original-client-run/travel_flow.py'
rep(TF, """    refused = result is not None and not result.get('accepted')
    mode = 2 if refused and result.get('code') == 2 else 0""", """    refused = result is not None and not result.get('accepted')
    # E19 (owner session play-1796683808 F:31945/34820): after a rules-side force dismount the client was still mounted and every CT 101
    # came back 'not-mounted' with 915 only, so it never got off. 'not-mounted' = already dismounted in the rules: send the full sequence.
    if refused and result.get('reason') == 'not-mounted':
        refused = False
    mode = 2 if refused and result.get('code') == 2 else 0""")
BF = 'D:/Download/remake/work/original-client-run/bridge_front.py'
rep(BF, """            elif cid in self.actors:
                steps += tfl.alight_steps(self.actors[cid]['id'])
        if steps:
            self._tsteps(steps, 'update %s' % m.get('reason'))""", """            elif cid in self.actors:
                steps += tfl.alight_steps(self.actors[cid]['id'])
        if m.get('mounted') == 0:
            # E19 (owner session F:30770): the rules dismounted on combat but the rider got nothing and stayed mounted: AC 930 from the player
            steps.append(tfl.Step('ActorControl', tpk.S_ACTOR_CONTROL, tpk.ac_dismount_anim(), self.player))
        if steps:
            self._tsteps(steps, 'update %s' % m.get('reason'))""")
P = 'D:/Download/remake/src/Reimagined.OriginalFront/Program.cs'
rep(P, """        if (a.AutoEngage && Auto && clientReady && present && tick >= nextEngageTick && (!inCombat || NoLivingTarget()))""",
"""        // E19 (owner session: auto-engage pulled a monster under the flying player and the rules force-dismounted it): no auto pull while mounted
        var mountedNow = Career().ClientTravel is { Mounted: > 0 };
        if (a.AutoEngage && Auto && clientReady && present && !mountedNow && tick >= nextEngageTick && (!inCombat || NoLivingTarget()))""")
# Tab target
rep(P, """    private void PlayerTarget(string? target)
    {
        if (!fields.Present(CharacterId)) return;
        var r = fields.WorldOf(CharacterId).SetTarget(CharacterId, target);
        Console.WriteLine($"TIMELINE player-target {target ?? "none"} accepted={r.Accepted} reason={r.Reason} hostT={Now():F3}");
    }""", """    /// <summary>E19 (owner session play-1796683808: all 10 Tab choices refused invalid-living-target, the monster was still idle):
    /// the client's hard target (CT 3) goes through the field 'territory-target' command (engages an idle monster, then SetTarget) and
    /// is kept as the player's choice: auto-engage picks it first while it lives (player-choice-target-v1, implementation_choice).</summary>
    private string? playerChoice;
    private void PlayerTarget(string? target)
    {
        playerChoice = target;
        if (!fields.Present(CharacterId) || target is null) return;
        string why;
        try
        {
            var ok = fields.Command(Career(), Op("target"), "territory-target", JsonSerializer.SerializeToElement(new { targetId = target }), tick, out var r);
            why = $"command ok={ok} {JsonSerializer.Serialize(r, json)}";
        }
        catch (RuleException e) { why = "refused " + e.Code; }
        var w = fields.WorldOf(CharacterId);
        if (w.TargetOf(CharacterId) != target && w.Snapshot().Enemies.Any(e => e.Id == target && e.Health > 0)) w.SetTarget(CharacterId, target);
        Console.WriteLine($"TIMELINE player-target {target} now={w.TargetOf(CharacterId)} {why} hostT={Now():F3}");
    }""")
rep(P, """        if (fields.View(Career(), tick) is not { } v) return new { };
        var c = Career(); var lv = c.Progress.TryGetValue(c.SelectedJobId, out var jp) ? jp.Level : 1;""", """        if (fields.View(Career(), tick) is not { } v) return new { };
        if (playerChoice is not null)
        {
            if (v.Monsters.FirstOrDefault(m => m.Id == playerChoice && m.Health > 0 && m.State != "dead") is { } chosen &&
                Math.Sqrt((chosen.X - v.Self.X) * (chosen.X - v.Self.X) + (chosen.Z - v.Self.Z) * (chosen.Z - v.Self.Z)) <= EngagePickRadius)
                return new { targetId = chosen.Id };
            playerChoice = null;       // dead, gone or out of range: back to the automatic choice
        }
        var c = Career(); var lv = c.Progress.TryGetValue(c.SelectedJobId, out var jp) ? jp.Level : 1;""")
print('ok')
