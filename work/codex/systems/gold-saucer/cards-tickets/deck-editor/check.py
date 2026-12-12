"""Check TC native rows and replay the player deck editor against the ordinary game."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SAUCER = HERE.parents[1]
sys.path.insert(0, str(SAUCER / "activities"))
from native import Exh, read

ui = read("Addon", [0])
assert all(token in ui[9444][0] for token in ("★5幻卡：僅可編入1張", "★4幻卡：最多編入2張", "編入★5幻卡時僅可編入1張", "★3及以下幻卡：無限制"))
assert all(token in ui[row][0] for row, token in ((9437,"保存"),(9438,"數量不足"),(9439,"稀有"),(9440,"未收錄"),(9441,"重複")))
assert Exh("TripleTriadCardResident").cols[5] == (3,22)
names = read("TripleTriadCard", [0])
rarity = read("TripleTriadCardRarity", [0])
cards = {i: row for i,row in read("TripleTriadCardResident", [1,2,3,4,5]).items()
         if names.get(i, [""])[0] and all(1 <= n <= 10 for n in row[:4])}
ranks = {i: rarity[row[4]][0] for i,row in cards.items()}
sides = {i: tuple(row[:4]) for i,row in cards.items()}
by_rank = {rank: [i for i,r in ranks.items() if r == rank] for rank in range(1,6)}
assert len(cards) == 449
owned = set(cards)
def reject(call):
    try:
        call()
    except ValueError:
        return
    raise AssertionError("expected refusal")

with TemporaryDirectory(dir=HERE) as tmp:
    for patch in (SAUCER/"rules.patch", HERE.parent/"cards-tickets.patch", HERE/"editor.patch"):
        subprocess.run(["git","apply","--no-index",str(patch)], cwd=tmp, check=True,
                       env=os.environ | {"GIT_CEILING_DIRECTORIES": str(HERE)})
    sys.path.insert(0,tmp)
    from player_deck import PlayerDeck
    low = by_rank[3][:5]
    strong = by_rank[5][:2]
    medium = by_rank[4][:3]
    editor = PlayerDeck()
    reject(lambda: editor.save(low, owned, ranks))
    editor.enabled = True
    games = 0
    for deck in (low, low[:3]+medium[:2], low[:3]+medium[:1]+strong[:1]):
        assert editor.save(deck, owned, ranks) == ()
        for starter in (0,1):
            match = editor.start(owned,ranks,sides,low,starter)
            while match.turn is not None:
                match.solo_move(match.turn)
            assert sum(match.result()[0]) == 10
            games += 1
    legal = editor.slots
    for deck, inventory, error in ((low[:4],owned,"count"), (low[:4]+low[:1],owned,"duplicate"),
                                   (low,owned-{low[0]},"uncollected"), (low[:2]+medium,owned,"rarity"),
                                   (low[:3]+strong,owned,"rarity"), (low[:2]+medium[:2]+strong[:1],owned,"rarity")):
        reject(lambda: editor.save(deck, inventory, ranks))
        assert editor.slots == legal
        assert error in editor.save(deck, inventory, ranks, confirm_invalid=True)
        reject(lambda: editor.start(inventory, ranks, sides, low, 0))
        editor.save(legal, owned, ranks)
    reject(lambda: editor.start(owned-{legal[0]}, ranks, sides, low, 0))
    print(json.dumps(dict(games=games, invalidDecks=6, cardsByStars={k:len(v) for k,v in by_rank.items()})))
