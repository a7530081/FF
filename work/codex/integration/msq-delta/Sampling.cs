internal static partial class Probe
{
    // Reduce only broad action matches. A data or map change, or a requested ID,
    // is never sampled away. A previously paid quest is a candidate, not evidence.
    static Selection[] SampleActions(Selection[] matches,Row[] catalog,Dictionary<int,SceneStatus> before)
    {
        var byId=catalog.ToDictionary(q=>q.Id);
        var required=matches.Where(s=>s.Reasons.Any(v=>!v.StartsWith("action-",StringComparison.Ordinal)))
            .Select(s=>s.Id).ToHashSet();
        var pending=matches.SelectMany(s=>s.Reasons).Where(v=>v.StartsWith("action-",StringComparison.Ordinal))
            .ToHashSet();
        var candidates=matches.Where(s=>before.GetValueOrDefault(s.Id)?.Paid==true &&
            !s.Reasons.Contains("row-changed")).ToArray();
        foreach(var match in candidates.Where(s=>required.Contains(s.Id))) pending.ExceptWith(match.Reasons);
        // Prefer one short route that exercises several operations to repeating
        // the same acceptance, movement, timed events or battle on many roles.
        var cost=candidates.ToDictionary(s=>s.Id,s=>byId[s.Id].Steps.Sum(step=>
            1 + step.Sites.Length + (step.Departure==null ? 0 : 1) +
            (step.Op is "kill" or "wild" ? 8 : 0) + 4*Contacts(step).Count(t=>t.EventAction>0)));
        while(pending.Count!=0)
        {
            var next=candidates.Where(s=>s.Reasons.Any(pending.Contains))
                .OrderByDescending(s=>s.Reasons.Count(pending.Contains)).ThenBy(s=>cost[s.Id])
                .ThenBy(s=>s.Id).FirstOrDefault();
            if(next==null) break;
            required.Add(next.Id);
            pending.ExceptWith(next.Reasons);
        }
        return matches.Where(s=>required.Contains(s.Id)).ToArray();
    }

    static string[] MissingActions(string[] actions,Selection[] selected,Dictionary<int,Evidence>? fresh=null)
    {
        var satisfied=selected.Where(s=>fresh==null ||
                fresh[s.Id] is {Paid:true,ClaimReplayRejected:true,Fault:null})
            .SelectMany(s=>s.Reasons).ToHashSet();
        return actions.Where(a=>!satisfied.Contains("action-"+a)).ToArray();
    }
}
