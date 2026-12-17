"""Synthetic log mutations for the opt-in continuous balance checks."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "tools/suite"))
import check_duty_route as route
import run


def fixture():
    lines = ["WAVE-WALK nonce=synthetic inputs=12 relocated=0"]
    for i in reversed(range(12)):  # parallel workers may finish out of order
        label = run.route_label(i)
        job = label.split()[0]
        for zone, content, site, base, name, hp, required in route.DUTIES:
            actions = list(required)
            if zone == 1047:
                actions = [667, 667, 662, 660]
                if job == "ACN":
                    actions.insert(0, 659)
            for tick, action in enumerate(actions, 1):
                shape = route.SHAPES[action]
                blocks = 4 if action == 667 else 0
                lines.append(f"DUTY-CAST zone={zone} tick={tick} action={action} shape={shape} blocks={blocks} hit:test")
            ids = ",".join(map(str, dict.fromkeys(actions)))
            lines.append(f"DUTY-HP job={job} zone={zone} site={site} max={hp} remaining=0 ticks={100+i} wipes=0 "
                         f"player=120 holds=0 dodgeTicks=1 downs=0 raises=0 casts={len(actions)} actions={ids}")
            lines.append(f"IC{content} isolated party defeat {site}/{base}/{name} tick={106+i}")
        lines.append(f"PASS route-complete {label}")
    return "\n".join(lines)


class DutyRouteTests(unittest.TestCase):
    def test_summary(self):
        text = fixture().replace("downs=0 raises=0", "downs=2 raises=2", 1)
        result = route.battles(text)
        self.assertEqual((result["battles"], result["wave_walks"]), (84, 1))
        by_job = {(d["zone"], d["job"]): d for d in result["per_job"]}
        self.assertEqual(len(by_job), 14)
        self.assertEqual(by_job[1045, "ACN"], dict(zone=1045, job="ACN", fights=6, min_ticks=106,
                         max_ticks=111, downs=2, raises=2, fights_downed=1, downed_fight_pct=16.67))
        self.assertEqual(by_job[1045, "MRD"]["downs"], 0)

    def test_requires_consistent_results(self):
        text = fixture()
        for old, new in (
                ("relocated=0", "relocated=1"),
                ("relocated=0", "relocated=0 relocated=3"),
                ("max=47300", "max=2010"),
                ("remaining=0", "remaining=-1"),
                ("wipes=0", "wipes=1"),
                ("ticks=111", "ticks=0"),
                ("site=4126276", "site=4126277"),
                ("job=ACN", "job=MRD"),
                ("IC56 isolated", "IC1 isolated"),
                ("4126276/207/1185", "4126276/207/1186"),
                ("DUTY-CAST zone=1042", "DUTY-BEGIN zone=1042"),
                ("actions=1022,1023,1025,1026", "actions=1022,1025,1026"),
                ("blocks=4", "blocks=0"),
                ("action=1026 shape=line", "action=1026 shape=cone"),
                ("PASS route-complete ACN mga", "")):
            with self.subTest(old=old, new=new), self.assertRaises(ValueError):
                self.assertIn(old, text)
                route.battles(text.replace(old, new, 1))

    def test_single_shelter_cannot_replace_two_resolutions(self):
        text = fixture().replace("DUTY-CAST zone=1047 tick=2 action=667", "DUTY-BEGIN zone=1047 tick=2 action=667", 1)
        with self.assertRaisesRegex(ValueError, "shelter"):
            route.battles(text)

    def test_extra_or_trailing_records(self):
        text = fixture()
        first = text.splitlines()[1]
        for changed in (text + "\n" + first, text.replace(first, first + "\n" + first, 1)):
            with self.assertRaises(ValueError):
                route.battles(changed)


if __name__ == "__main__":
    unittest.main()
