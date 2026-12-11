from ed import rep
rep('D:/Download/remake/src/Reimagined.OriginalFront/QuestHost.cs', "    public List<object> OnEnemyDefeated(int bnpcNameId, string killKey)", """    /// <summary>E19: the human performed an emote (client CT 500, MEASURED sender 0x18505e1) at a target. Quest steps that need an emote
    /// (QuestHost has none in data/original-client/quests/playable.json today: gap) would advance here; the last emote is kept so a step
    /// added later can read it. Returns a quest update or null.</summary>
    public (int Emote, string? Target)? LastEmote { get; private set; }
    public object? OnEmote(int emote, string? target)
    {
        LastEmote = (emote, target);
        return null;
    }

    public List<object> OnEnemyDefeated(int bnpcNameId, string killKey)""")
print('ok')
