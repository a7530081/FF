"""Replay source checks and claim boundaries entirely in an isolated temporary directory."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

HERE = Path(__file__).resolve().parent
SAUCER = HERE.parents[1]
sys.path.insert(0, str(SAUCER / "activities"))
from native import read

talk = read("GoldSaucerTalk", [17])
for row, phrase in {83:"小時", 100:"前期兌換獎勵", 104:"回收", 130:"特別附加", 131:"每週只能購買3次", 132:"發表後一周內", 133:"無法再次領取"}.items():
    assert phrase in talk[row][0]
addon = read("Addon", [0])
assert "無法購買或兌獎仙人仙彩" in addon[12514][0]
for rank in range(1, 6):
    assert f"{rank}等獎" == addon[9279 + 2 * rank][0]

def rejects(call):
    try:
        call()
    except ValueError:
        return
    raise AssertionError("expected refusal")

with TemporaryDirectory(dir=HERE) as tmp:
    for patch in (SAUCER / "rules.patch", HERE.parent / "cards-tickets.patch", HERE / "counter.patch"):
        subprocess.run(["git", "apply", "--no-index", str(patch)], cwd=tmp, check=True,
                       env=os.environ | {"GIT_CEILING_DIRECTORIES": str(HERE)})
    sys.path.insert(0, tmp)
    from weekly_counter import Draw, WeeklyCounter, TicketBook, WEEK_SECONDS
    draw = Draw(17, 2000000, "0012", (5, 15, 30, 60, 120), (1, 2, 3, 4, 5), 3600, 123)
    cases = []
    for matches, number in enumerate(("9999", "9992", "9912", "9012", "0012")):
        for age in (0, 3599, 3600, WEEK_SECONDS-1):
            book = TicketBook(enabled=True, balance=20)
            key = book.buy("jumbo", 17, 1, 3, number)
            counter = WeeklyCounter(book)
            claim = lambda age, visit=False: counter.claim(key, draw, draw.published + age, visiting_dc=visit)
            rejects(lambda: claim(age))
            counter.enabled = True
            rejects(lambda: claim(-1))
            rejects(lambda: claim(age, True))
            rejects(lambda: counter.claim(("jumbo", 16, 1), draw, draw.published, visiting_dc=False))
            assert book.balance == 17 and not counter.receipts and not book.redeemed
            receipt = claim(age)
            expected = draw.prizes[matches] + (draw.early_bonus[matches] if age < 3600 else 0)
            assert receipt == (5-matches, expected, 123 if matches == 4 else None)
            rejects(lambda: claim(age))
            assert book.balance == 17 + expected and counter.receipts[key] == receipt
            cases.append(dict(matches=matches, age=age, rank=receipt[0]))
    book = TicketBook(enabled=True, balance=20)
    key = book.buy("jumbo", 17, 1, 3, "0012")
    counter = WeeklyCounter(book, enabled=True)
    for age in (WEEK_SECONDS, WEEK_SECONDS + 1, 0):
        rejects(lambda: counter.claim(key, draw, draw.published + age, visiting_dc=False))
    assert key in counter.expired and not counter.receipts and book.balance == 17
    book = TicketBook(enabled=True, balance=20)
    counter = WeeklyCounter(book, enabled=True)
    buy = lambda serial: counter.buy(17, serial, 3, "0012", sales_open=True, visiting_dc=False)
    rejects(lambda: counter.buy(17, 0, 3, "0012", sales_open=True, visiting_dc=True))
    rejects(lambda: counter.buy(17, 0, 3, "0012", sales_open=False, visiting_dc=False))
    def race(action, count):
        gate = Barrier(count)
        def attempt(i):
            gate.wait()
            try:
                action(i)
            except ValueError:
                return False
            return True
        with ThreadPoolExecutor(max_workers=count) as pool:
            return sum(pool.map(attempt, range(count)))
    assert race(buy, 6) == 3 and book.balance == 11
    key = next(iter(book.tickets))
    assert race(lambda i: counter.claim(key, draw, draw.published, visiting_dc=False), 6) == 1
    assert book.balance == 136 and len(counter.receipts) == 1 and book.redeemed == {key}
    print(json.dumps(dict(claims=len(cases), closedAfterExpiry=True, ranks=sorted({c["rank"] for c in cases}))))
