"""Read TC EXD and emit only under this package's out/."""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "tools/store"))
from exdio import EXD, Exh, load_page, read_col


def rows(sheet, cols):
    header = Exh(sheet)
    for index, kind, offset in cols:
        if header.cols[index] != (kind, offset):
            raise ValueError(f"Changed layout: {sheet} column {index}")
    for start, _ in header.pages:
        _, _, _, records = load_page(sheet, start)
        for key, _, _, count, body in records:
            if count != 1 or header.variant != 1:
                raise ValueError(f"Unexpected row variant in {sheet}")
            yield key, [read_col(header, body, index) for index, _, _ in cols]


def export():
    catalog = {}
    for sheet, col in (("HousingFurniture", 7), ("HousingYardObject", 6)):
        catalog[sheet] = {key: value[0] for key, value in rows(sheet, [(col, 7, 8)]) if value[0]}
    wanted = {item for group in catalog.values() for item in group.values()}
    names = {key: value[0] for key, value in rows("Item", [(9, 0, 12)]) if key in wanted}
    missing = wanted - names.keys()
    if missing:
        raise ValueError(f"Missing Item links: {sorted(missing)}")
    output = {sheet: [{"row": key, "item": item, "name": names[item]} for key,item in group.items()]
              for sheet, group in catalog.items()}
    land = Exh("HousingLandSet")
    output["landRows"] = [key for key, _ in rows("HousingLandSet", [])]
    out = HERE / "out"
    out.mkdir(exist_ok=True)
    (out / "catalog.json").write_text(json.dumps(output, ensure_ascii=False), "utf-8")
    sample = {sheet: {"headerRows": Exh(sheet).rows, "linked": len(group), "first": output[sheet][:2],
                      "exhSha256": hashlib.sha256((EXD / (sheet + ".exh")).read_bytes()).hexdigest()}
              for sheet, group in catalog.items()}
    sample["HousingLandSet"] = {"headerRows": land.rows, "rowIds": output["landRows"][:8]}
    print(json.dumps(sample, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    export()
