using Reimagined.Runs;
using System.Numerics;
namespace Reimagined.OriginalFront;

// Trusted in-process callbacks. No player request supplies range or victory evidence.
public sealed partial class Bridge
{
    private bool SoloContact(ChapterSoloFact fact)
    {
        if(territory!=fact.Territory || InDuty || deathReturning || qbInstance?.Current!=null ||
            fields.InQuestBattle(CharacterId) || fields.InCombat(CharacterId) || fields.InCombatNow(CharacterId))
            return false;
        if(fact.Quest==67180) return fact.Active && fact.Inside && fact.Emote==22;
        var feet=StudyPlayerFeet() ?? townFeet;
        if(RunService.PairedSolo(fact.Quest)?.Contact is {} point)
            return Vector3.DistanceSquared(feet,point)<=36;
        if(fact.Quest==69174) return Vector3.DistanceSquared(feet,new(-467.765f,417.229f,-648.829f))<=36;
        if(fact.Quest==67142) return Vector3.DistanceSquared(feet,new(617.503f,78.429f,217.308f))<=36;
        return fact.Quest==68085 && (fact.Sequence==1 &&
            Vector3.DistanceSquared(feet,new(-649.866f,50,-1.968f))<=36 ||
            fact.Sequence==2 && fact.Level==6872405);
    }

    public bool OnHuntReview(HuntObservation fact)
    {
        lock(gate)
        {
            if(territory!=fact.Zone || InDuty || deathReturning || qbInstance?.Current!=null ||
                fields.InQuestBattle(CharacterId)) return false;
            if(!fact.Dead && (RunService.HuntStart(fact.Quest,fact.Seq,fact.Site) is not {} start ||
                Vector3.DistanceSquared(StudyPlayerFeet() ?? townFeet,start.Point)>36)) return false;
            return runs.ReviewHunt(Op("chapter-hunt-review"),fact);
        }
    }

    public bool OnChapterDialogue(DialogueObservation fact)
    {
        lock(gate) return territory==fact.Zone && !InDuty && !deathReturning &&
            qbInstance?.Current==null && !fields.InQuestBattle(CharacterId) &&
            !fields.InCombat(CharacterId) && !fields.InCombatNow(CharacterId) &&
            RunService.ChapterContacts(fact.Quest,fact.Seq).SingleOrDefault(x=>
                x.Actor==fact.Actor && x.Site==fact.Site) is {} contact &&
            Vector3.DistanceSquared(StudyPlayerFeet() ?? townFeet,contact.Point)<=36 &&
            runs.ChapterDialogue(Op("chapter-dialogue"),fact);
    }

    public bool OnChapterTrade(ChapterTradeFact fact)
    {
        lock(gate) return territory==fact.Zone && !InDuty && !deathReturning &&
            qbInstance?.Current==null && !fields.InQuestBattle(CharacterId) &&
            !fields.InCombat(CharacterId) && !fields.InCombatNow(CharacterId) &&
            RunService.TradeLocation(fact.Quest,fact.Actor) is {} point &&
            Vector3.DistanceSquared(StudyPlayerFeet() ?? townFeet,point.Position)<=36 &&
            runs.ChapterTrade(Op("chapter-trade"),fact);
    }

    public bool OnChapterEscort(ChapterEscortFact fact)
    {
        lock(gate) return territory==fact.Territory && !InDuty && !deathReturning &&
            qbInstance?.Current==null && !fields.InQuestBattle(CharacterId) &&
            !fields.InCombat(CharacterId) && !fields.InCombatNow(CharacterId) &&
            runs.ChapterEscort(Op("chapter-escort"),fact);
    }

    public bool OnChapterLook(ChapterSoloFact fact)
    {
        lock(gate) return SoloContact(fact) && runs.ChapterLook(Op("chapter-look"),fact);
    }

    public ChapterSoloVisit? OnChapterPrompt(ChapterSoloFact fact,int instance)
    {
        lock(gate) return SoloContact(fact) ? runs.StartChapterSolo(Op("chapter-start"),fact,instance) : null;
    }

    public bool OnChapterDirector(ChapterSoloResult result)
    {
        lock(gate) return runs.EndChapterSolo(Op("chapter-result"),result);
    }

    public bool OnChapterReturn(ChapterSoloFact fact,ChapterSoloVisit attempt)
    {
        lock(gate) return SoloContact(fact) && runs.ReturnChapterSolo(Op("chapter-return"),fact,attempt);
    }
}
