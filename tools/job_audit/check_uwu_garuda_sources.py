"""Read the local TC duty, territory, action and status rows for the UWU Garuda study."""
import json
from pathlib import Path

from build_job_trials import PROJECT, TABLES, fields, save
from local_excel import read_sheet


def main():
    duty = read_sheet(TABLES, "ContentFinderCondition", row_ids={539})
    duty_row = fields(duty, 539)
    zone = read_sheet(TABLES, "TerritoryType", row_ids={duty_row[1]})
    zone_row = fields(zone, duty_row[1])
    assert duty_row[43] == "絕 究極武器破壞作戰" and duty_row[1] == 777 and zone_row[10] == 539
    actions = read_sheet(TABLES, "Action", Path(__file__).parent / "schemas",
                         row_ids={11077,11078,11079,11080,11081,11085,11086,11087,11091,11093})
    statuses = read_sheet(TABLES, "Status", row_ids={1525,1526,1528,1529,1530})
    campaign = json.loads((PROJECT / "config/story/campaign.json").read_text("utf-8"))
    keys = ("Name","Cast100ms","CastType","EffectRange")
    rows = {i:{k:r[k] for k in keys} for i,r in actions.rows.items()}
    assert rows[11091]["Cast100ms"] == 25 and rows[11080]["Cast100ms"] == 20
    status_rows = {}
    for i in statuses.rows:
        row = fields(statuses,i)
        status_rows[i] = {"name":row[0],"description":row[1],"iconId":row[2]}
    result = {"installedBuild":campaign["installedBuild"],"contentFinderCondition":539,"name":duty_row[43],
              "territoryId":duty_row[1],"territoryBg":zone_row[1],"actions":rows,"statuses":status_rows,
              "sheets":{s.name:s.sources for s in (duty,zone,actions,statuses)}}
    save(PROJECT / "evidence/encounters/uwu-garuda-tc.json",result)
    print("TC duty 539, territory 777, 10 action rows, 5 status rows")


if __name__ == "__main__":
    main()
