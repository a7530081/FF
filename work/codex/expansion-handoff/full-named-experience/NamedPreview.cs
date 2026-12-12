using Reimagined.Runs;

namespace FullNamedExperience;

public sealed record NativeQuest(int Id,int Version,int Level,int Offset,int Factor,int Type,int Maximum,int Tribe,int Reputation,int Repeat,int RepeatFlag);
public sealed record TribeRow(int Id,bool Fixed,int Cap,int Bonus);
public sealed record BonusRow(int Id,int[] Percent);
public sealed record NativeData(NativeQuest[] Quests,TribeRow[] Tribes,BonusRow[] Bonuses,int[] Next,int[] Scaled,int[] Mod,int[] Special);
public sealed record Preview(int Experience,int EffectiveLevel,string[] Branches);

public sealed class NamedPreview
{
    private readonly QuestExpTable levels;
    private readonly Dictionary<int,NativeQuest> quests;
    private readonly Dictionary<int,TribeRow> tribes;
    private readonly Dictionary<int,int[]> bonuses;
    private readonly int[] special;
    public NamedPreview(NativeData data)
    {
        levels=new QuestExpTable(data.Next,data.Scaled,data.Mod);
        quests=data.Quests.ToDictionary(q=>q.Id);
        tribes=data.Tribes.ToDictionary(t=>t.Id);
        bonuses=data.Bonuses.ToDictionary(b=>b.Id,b=>b.Percent);
        special=data.Special;
    }

    // Character level and tribe rank must be authoritative for the same character.
    // This is an unmodified numeric preview, independent of quest admission and payout.
    public Preview? Quote(int id,int playerLevel,int tribe,int rank,bool inDuty,bool extraModifiers,bool enabled=false)
    {
        if (!enabled || inDuty || extraModifiers || playerLevel is <1 or >100 || !quests.TryGetValue(id,out var q) || q.Factor==0)
            return null;
        int effective=q.Level+q.Offset;
        var path=new List<string>();
        bool dynamic=false;
        if (q.Tribe!=0)
        {
            if (tribe!=q.Tribe || (playerLevel,rank) is not ((15,1) or (60,4) or (100,8))) return null;
            var t=tribes[q.Tribe];
            if (!t.Fixed)
            {
                path.Add("BeastTribe current job level");
                if (t.Cap>0 && playerLevel>=t.Cap)
                    return new(1000,playerLevel,[..path,"BeastTribe cap returns literal1000"]);
                dynamic=true;
            }
        }
        else if (tribe!=0 || rank!=0) return null;
        else if ((q.Type&8)!=0)
        {
            if (playerLevel is not (15 or 60 or 100)) return null;
            dynamic=true;
            path.Add("Quest.Type bit3 current job level");
        }
        if (dynamic)
        {
            effective=playerLevel;
            if (q.Maximum>0 && effective>=q.Maximum)
            {
                effective=q.Maximum;
                path.Add("Quest LevelMax clamp");
            }
        }
        if (effective is <1 or >100) return null;
        long xp=levels.Original(q.Factor,effective);
        if (id==67105)
        {
            xp=(uint)(xp*special[Math.Min(rank,6)-1])/100;
            path.Add("Quest67105 rank5 special multiplier");
        }
        if (q.Tribe!=0 && q.Reputation==0 && q.Repeat==1 && q.RepeatFlag==0 && tribes[q.Tribe].Bonus is int b && b!=0)
        {
            var percent=bonuses[b][rank-1];
            if (percent>100)
            {
                xp=(uint)(xp*percent)/100;
                path.Add("daily BeastRankBonus percent");
            }
        }
        if (path.Count==0) path.Add("Quest level plus offset");
        return new(checked((int)xp),effective,path.ToArray());
    }
}
