namespace Reimagined.Runs;

/// <summary>Read-only projection of a host's complete ordered receipt log for one stage.
/// The host owns the proof of success. No packet acceptance, spawning or automatic advancement.</summary>
public static class StationObjectives
{
    public readonly record struct Stage(long Owner, long Attempt, int Quest, int Sequence, int Zone);
    public enum ActionKind { Search, CollectEgg, Defeat, Rescue, PlaceOre, Recover, EnterRange, ApplyLiquid, UseOnNpc, Talk, SceneFinished, EmoteInRange, EnterTerritory, Ignite, UseOnObject }
    // Instance is a placement id, not necessarily a Level row. Life is unique per confirmed defeat and ties its recovery to it.
    public readonly record struct Proof(Stage Context, int Ordinal, bool Confirmed, ActionKind Kind,
        int Slot, int Target, int Instance, int Name = 0, int Item = 0, long Life = 0);
    public readonly record struct Projection(bool Supported, bool ThresholdReached, int AL, int BH, int BL,
        int Seen, bool PlacedOre);

    // Trial only. A search and a defeat do not prove recovery. The host must separately
    // confirm one recovered item for that exact life. Sites can be interleaved.
    private static Projection Malachite(Stage stage, IReadOnlyList<Proof> log)
    {
        if (stage is not { Sequence: 1, Zone: 140 } || log.Count > 9) return default;
        ReadOnlySpan<int> objects = [2001368, 2001369, 2001735];
        ReadOnlySpan<int> placements = [3951891, 3951893, 4161181];
        ReadOnlySpan<int> enemies = [3952090, 3952281, 3952286];
        long[] deaths = new long[3];
        int searched = 0, recovered = 0;
        for (int i = 0; i < log.Count; i++)
        {
            var p = log[i];
            if (p.Context != stage || p.Ordinal != i + 1 || !p.Confirmed || p.Slot is < 0 or > 5)
                return default;
            int site = p.Slot / 2, flag = 1 << site;
            switch (p.Kind)
            {
                case ActionKind.Search when p.Slot % 2 == 0 && p.Target == objects[site] &&
                    p.Instance == placements[site] && p.Name == 0 && p.Item == 0 && p.Life == 0 &&
                    (searched & flag) == 0:
                    searched |= flag;
                    break;
                case ActionKind.Defeat when p.Slot % 2 == 1 && p.Target == 187 && p.Name == 901 &&
                    p.Instance == enemies[site] && p.Item == 0 && (searched & flag) != 0 &&
                    p.Life > 0 && deaths[site] == 0 && !deaths.Contains(p.Life):
                    deaths[site] = p.Life;
                    break;
                case ActionKind.Recover when p.Slot % 2 == 0 && p.Target == objects[site] &&
                    p.Instance == placements[site] && p.Name == 0 && p.Item == 2000369 &&
                    p.Life > 0 && p.Life == deaths[site] && (recovered & flag) == 0:
                    recovered |= flag;
                    break;
                default: return default;
            }
        }
        return new(true, recovered == 7, recovered & 1, (recovered >> 1) & 1, recovered >> 2, recovered, false);
    }

    // 66274: UI8AH counts five sites. The first two groups are inferred from proximity
    // and listener order. A search alone cannot finish either ambush in this trial.
    private static Projection ForestSurvey(Stage stage, IReadOnlyList<Proof> log)
    {
        if (stage is not {Sequence:1,Zone:153} || log.Count>8) return default;
        ReadOnlySpan<int> placements=[4278548,4278551,4278555];
        ReadOnlySpan<int> bases=[55,61,64];
        ReadOnlySpan<int> names=[57,58,61];
        int searches=0, deaths=0;
        var lives=new HashSet<long>();
        for(int i=0;i<log.Count;i++)
        {
            var p=log[i];
            int slot=p.Slot;
            if(p.Kind==ActionKind.Search)
            {
                if(slot is <0 or >4 || (searches & (1<<slot))!=0 ||
                    p!=new Proof(stage,i+1,true,ActionKind.Search,slot,2001949+slot,4268899+slot)) return default;
                searches|=1<<slot;
            }
            else
            {
                if(slot is <0 or >2 || (deaths & (1<<slot))!=0 || (searches & (slot==0?1:2))==0 ||
                    p.Life<=0 || !lives.Add(p.Life) ||
                    p!=new Proof(stage,i+1,true,ActionKind.Defeat,slot,bases[slot],placements[slot],names[slot],Life:p.Life))
                    return default;
                deaths|=1<<slot;
            }
        }
        int seen=(searches & 28) | (deaths & 1) | ((deaths & 6)==6?2:0);
        return new(true,seen==31,(seen>>2)&1,(seen>>3)&1,(seen>>4)&1,seen,false);
    }

    // Trial interpretation: the range starts the encounter and the supply list needs its own receipt.
    private static Projection SupplyList(Stage stage, IReadOnlyList<Proof> log)
    {
        if (stage is not {Sequence:3,Zone:152} || log.Count>6 ||
            log[0]!=new Proof(stage,1,true,ActionKind.EnterRange,0,0,4289786)) return default;
        ReadOnlySpan<int> placements=[4278151,4278153,4278162,4278167];
        int seen=0;
        var lives=new HashSet<long>();
        for(int i=1;i<log.Count && i<=4;i++)
        {
            var p=log[i];
            int slot=p.Slot;
            if(slot is <0 or >3 || p.Life<=0 || !lives.Add(p.Life) || (seen & (1<<slot))!=0 ||
                p!=new Proof(stage,i+1,true,ActionKind.Defeat,slot,1895+slot,placements[slot],58+slot,Life:p.Life))
                return default;
            seen|=1<<slot;
        }
        if(log.Count==6 && log[5]!=new Proof(stage,6,true,ActionKind.Recover,0,2001918,4268643,Item:2000578))
            return default;
        return new(true,log.Count==6,0,0,0,seen,false);
    }

    // Confirm the item use, one defeat and a recovery from that same life.
    private static Projection EncounterDrop(Stage stage, IReadOnlyList<Proof> log)
    {
        if (log.Count>3) return default;
        (Proof Start, int Base, int Placement, int Name, int Item) route;
        switch (stage)
        {
            case {Quest:66246,Sequence:2,Zone:152}:
                route=(new(stage,1,true,ActionKind.ApplyLiquid,0,2001902,4268415,Item:2000571),33,4277224,33,2000831);
                break;
            case {Quest:66292,Sequence:1,Zone:145}:
                route=(new(stage,1,true,ActionKind.Ignite,0,2001965,4269998,Item:2000604),363,4279981,1997,2000935);
                break;
            default: return default;
        }
        if(log[0]!=route.Start) return default;
        if(log.Count>=2 && (log[1].Life<=0 || log[1]!=new Proof(stage,2,true,ActionKind.Defeat,1,
            route.Base,route.Placement,route.Name,Life:log[1].Life))) return default;
        if(log.Count==3 && log[2]!=(log[1] with {Ordinal=3,Kind=ActionKind.Recover,Item=route.Item})) return default;
        return new(true,log.Count==3,0,0,log.Count==3?1:0,(1<<log.Count)-1,false);
    }

    // 66318: three interviews and two distinct recovered items, in any order.
    private static Projection WilredEvidence(Stage stage, IReadOnlyList<Proof> log)
    {
        if(stage is not {Sequence:1,Zone:146} || log.Count>5) return default;
        ReadOnlySpan<int> targets=[1006225,1007616,1007617,2001980,2001981];
        ReadOnlySpan<int> sites=[4253205,4322405,4322409,4272326,4272327];
        ReadOnlySpan<int> items=[0,0,0,2000974,2000973];
        int mask=0;
        for(int i=0;i<log.Count;i++)
        {
            var p=log[i];
            int k=p.Slot;
            if(k is <0 or >4 || (mask & (1<<k))!=0 ||
                p!=new Proof(stage,i+1,true,k<3?ActionKind.Talk:ActionKind.Recover,k,targets[k],sites[k],Item:items[k]))
                return default;
            mask|=1<<k;
        }
        return new(true,mask==31,mask&1,(mask>>1)&1,(mask>>2)&1,mask,false);
    }

    public static Projection Project(Stage stage, IReadOnlyList<Proof>? log, bool enabled = false)
    {
        if (!enabled || stage.Owner <= 0 || stage.Attempt <= 0 || log is null || log.Count < 1)
            return default;
        // Trial only. The host confirms the whole scene after returning from Toto-Rak or Haukke Manor.
        if (stage.Quest is 66050 or 66337)
        {
            bool manor=stage.Quest==66337;
            if (stage.Sequence!=3 || stage.Zone!=(manor?148:153) || log.Count!=1 ||
                log[0]!=new Proof(stage,1,true,ActionKind.SceneFinished,4,5020000,manor?1040:1039)) return default;
            return new(true,true,0,0,0,1,false);
        }
        // A past range entry is insufficient: the host confirms the emote inside that range.
        if (stage.Quest == 66280)
        {
            if (stage is not {Sequence:1,Zone:152} || log.Count!=1 ||
                log[0]!=new Proof(stage,1,true,ActionKind.EmoteInRange,22,5010000,4323294)) return default;
            return new(true,true,1,0,0,1,false);
        }
        if (stage.Quest == 66282)
        {
            if (stage is not {Sequence:2,Zone:212} || log.Count>2 ||
                log[0]!=new Proof(stage,1,true,ActionKind.EnterTerritory,0,5020000,212) ||
                (log.Count==2 && log[1]!=new Proof(stage,2,true,ActionKind.SceneFinished,3,5020000,96))) return default;
            return new(true,log.Count==2,0,0,0,1,false);
        }
        if (stage.Quest==69410)
        {
            if (stage is not {Sequence:5,Zone:137} || log.Count>2 ||
                log[0]!=new Proof(stage,1,true,ActionKind.EnterRange,0,5000000,8308399)) return default;
            if (log.Count==2 && (log[1].Life<=0 ||
                log[1]!=new Proof(stage,2,true,ActionKind.Defeat,1,320,4500980,687,Life:log[1].Life))) return default;
            return new(true,log.Count==2,0,0,0,1,false);
        }
        if (stage.Quest is 69398 or 66311)
        {
            bool rescue=stage.Quest==66311;
            if (stage.Zone!=153 || stage.Sequence!=(rescue?3:2) || log.Count>2 ||
                log[0]!=new Proof(stage,1,true,ActionKind.Talk,0,rescue?1006679:1006201,rescue?4255747:4250811))
                return default;
            if (log.Count==2 && (log[1].Life<=0 ||
                log[1]!=new Proof(stage,2,true,ActionKind.Defeat,1,rescue?1909:62,rescue?4278416:4293402,
                    rescue?2001:59,Life:log[1].Life))) return default;
            return new(true,log.Count==2,0,0,0,1,false);
        }
        if (stage.Quest == 66314)
        {
            if (stage is not {Sequence:1,Zone:146} || log.Count>3 ||
                log[0]!=new Proof(stage,1,true,ActionKind.Talk,0,1006228,4253223)) return default;
            int attackers=0;
            for(int i=1;i<log.Count;i++)
            {
                var p=log[i];
                if(p.Slot is not (1 or 2) || p.Life<=0 || (i==2 && p.Life==log[1].Life) ||
                    (attackers & p.Slot)!=0 || p!=new Proof(stage,i+1,true,ActionKind.Defeat,p.Slot,
                        2256+p.Slot,p.Slot==1?4279871:4279874,1984,Life:p.Life)) return default;
                attackers|=p.Slot;
            }
            return new(true,attackers==3,0,0,0,attackers,false);
        }
        // Floating village trial. A confirmed use and a search are different events.
        if (stage.Quest is 66322 or 66323 or 66335)
        {
            if (stage is not {Sequence:1,Zone:154}) return default;
            if (stage.Quest==66323)
                return log.Count==1 && log[0]==new Proof(stage,1,true,ActionKind.UseOnObject,0,2001983,4273290,Item:2000616)
                    ? new(true,true,0,0,0,1,false) : default;
            bool corpse=stage.Quest==66335;
            int total=corpse?3:2;
            var start=corpse ? new Proof(stage,1,true,ActionKind.EnterRange,0,5000000,4299594)
                             : new Proof(stage,1,true,ActionKind.Search,0,2001982,4273283);
            if (log.Count>total || log[0]!=start) return default;
            if (log.Count>=2 && (log[1].Life<=0 || log[1]!=new Proof(stage,2,true,ActionKind.Defeat,1,
                corpse?182:1899,corpse?4299601:4285321,corpse?207:1985,Life:log[1].Life))) return default;
            // Inferred: require separate recovery at the object, not merely a kill or NPC talk.
            if (log.Count==3 && log[2]!=new Proof(stage,3,true,ActionKind.Recover,2,1007541,4300021,Item:2000861,Life:log[1].Life))
                return default;
            return new(true,log.Count==total,log.Count>=2?1:0,0,0,(1<<log.Count)-1,false);
        }
        if (stage.Quest == 66318) return WilredEvidence(stage,log);
        if (stage.Quest == 66274) return ForestSurvey(stage,log);
        if (stage.Quest == 69395)
        {
            if (stage is not {Sequence:1,Zone:153} || log.Count!=1 ||
                log[0]!=new Proof(stage,1,true,ActionKind.UseOnNpc,0,1002934,3767183,Item:2003006)) return default;
            return new(true,true,1,0,0,1,false);
        }
        if (stage.Quest == 66255) return SupplyList(stage,log);
        if (stage.Quest is 66246 or 66292) return EncounterDrop(stage,log);
        if (stage.Quest == 66039) return Malachite(stage, log);
        if (log.Count > 4)
            return default;
        int al = 0, bh = 0, bl = 0, seen = 0;
        bool placed = false;
        var lives = new HashSet<long>();
        for (int index = 0; index < log.Count; index++)
        {
            Proof p = log[index];
            if (p.Context != stage || p.Ordinal != index + 1 || !p.Confirmed)
                return default;
            if (p.Kind == ActionKind.Defeat ? p.Life <= 0 || !lives.Add(p.Life) : p.Life != 0)
                return default;
            int flag = 0;
            switch (stage.Quest, stage.Sequence, stage.Zone, p.Kind, p.Slot, p.Target, p.Instance, p.Name, p.Item)
            {
                // Ourcen trial: entering the trigger and two distinct deaths do not prove a rescue.
                case (66157, 2, 145, ActionKind.EnterRange, 0, 0, 4102016, 0, 0) when seen == 0: flag = 1; break;
                case (66157, 2, 145, ActionKind.Defeat, 1, 18, 4102012, 1218, 0) when (seen & 1) != 0: flag = 2; break;
                case (66157, 2, 145, ActionKind.Defeat, 2, 19, 4102013, 1219, 0) when (seen & 1) != 0: flag = 4; break;
                case (66157, 2, 145, ActionKind.Rescue, 3, 1003975, 4102002, 0, 0) when seen == 7: flag = 8; break;
                // 66154 trial counts confirmed recoveries only. The area marker is not a placement.
                case (66154, 1, 145, ActionKind.Recover, 0, 1003942, 3975199, 0, 2000399): bl++; flag = 1; break;
                case (66154, 1, 145, ActionKind.Recover, 1, 1003943, 3975200, 0, 2000399): al++; flag = 2; break;
                case (66154, 1, 145, ActionKind.Recover, 2, 1003944, 3975201, 0, 2000399): bh++; flag = 4; break;
                case (65711, 1, 148, ActionKind.Search, 0, 2000141, 2538891, 0, 0): al++; flag = 1; break;
                case (65711, 1, 148, ActionKind.Search, 1, 2000147, 2648853, 0, 0): bh++; flag = 2; break;
                case (65711, 1, 148, ActionKind.Search, 2, 2000148, 2648854, 0, 0): bh++; flag = 4; break;
                case (65711, 1, 148, ActionKind.Search, 3, 2000149, 2648855, 0, 0): bl++; flag = 8; break;
                case (69391, 1, 148, ActionKind.CollectEgg, 0, 2000010, 1450121, 0, 2003026):
                    al++; flag = 1; break;
                case (69391, 1, 148, ActionKind.Defeat, 1, 142, var point, 120, 0)
                    when point is 1133042 or 1133044 or 1133047 or 1133049 or 1133052 or 1133053 or 1133054 or 1133056 or 1133057 or 1133063 or 1133064 or 1133065 or 1133066 or 1411148 or 1411152 or 1411155 or 1411157 or 1411159 or 1411160:
                    if (++bh > 3) return default;
                    break;
                case (66002, 2, 134, ActionKind.Rescue, 3, 1002641, 3929261, 0, 0): al++; flag = 1; break;
                case (66002, 2, 134, ActionKind.Rescue, 4, 1002642, 3929262, 0, 0): al++; flag = 2; break;
                case (66002, 2, 134, ActionKind.Rescue, 5, 1002643, 3929263, 0, 0): al++; flag = 4; break;
                case (66002, 4, 134, ActionKind.Recover, 15, 2001279, 3929264, 0, 0): al++; flag = 1; break;
                case (65843, 1, 141, ActionKind.PlaceOre, 1, 2000268, 3505674, 0, 2000212):
                    placed = true; flag = 1; break;
                // Restrictive offline proposal. Never infer successful placement from a kill or vice versa.
                case (65843, 1, 141, ActionKind.Defeat, 2, 187, 3785130, 575, 0) when placed: al++; flag = 2; break;
                case (65843, 1, 141, ActionKind.Defeat, 3, 187, 3785131, 575, 0) when placed: al++; flag = 4; break;
                case (65843, 1, 141, ActionKind.Defeat, 4, 187, 3785134, 575, 0) when placed: al++; flag = 8; break;
                default: return default;
            }
            // Seen is internal deduplication, never a serialized quest bitfield.
            if ((seen & flag) != 0) return default;
            seen |= flag;
        }
        bool reached = (stage.Quest, stage.Sequence) switch
        {
            (66157, 2) => seen == 15,
            (66154, 1) => al == 1 && bh == 1 && bl == 1,
            (65711, 1) => al == 1 && bh == 2 && bl == 1,
            (69391, 1) => al == 1 && bh == 3,
            (66002, 2) => al == 3,
            (66002, 4) => al == 1,
            (65843, 1) => placed && al == 3,
            _ => false
        };
        return new(true, reached, al, bh, bl, seen, placed);
    }
}
