"""Adjust the lane's generator, checker and 99 source labels together."""
import re


def refresh(text, name):
    if name.endswith('.json'):
        return re.sub(r'("sheets": )"[^"]+/named_tables/exd"', r'\1"named_tables/exd"', text)
    text = re.sub(r'TC sheets under .*/named_tables/exd ', 'TC sheets under E27_EXD ', text)
    text = re.sub(r"^ROOT = Path\('[^']+'\)$",
                  "ROOT = Path(os.environ.get('E28_ARR_QB_ROOT') or Path(__file__).resolve().parents[3]).resolve()", text, flags=re.M)
    text = re.sub(r"^EXD = Path\('.*?/named_tables/exd'\)$",
                  lambda m: "EXD = Path(os.environ.get('E27_EXD') or ROOT.parent / 'FINAL FANTASY XIV TC/\u7d20\u6750\u63d0\u53d6/named_tables/exd')\nC.EXD = EXD", text, flags=re.M)
    text = re.sub(r"sheets=str\(EXD\).replace\(.*?\),", "sheets='named_tables/exd',", text)
    text = re.sub(r"    # sheet readers live.*?\n    sys.path.insert", """    # An isolated data tree can use the host's read-only sheet readers.
    root = os.environ.get('E28_ARR_QB_ROOT') or root
    sys.path.insert""", text, flags=re.S)
    text = text.replace("    from pathlib import Path\n", """    from pathlib import Path
    C.EXD = Path(os.environ.get('E27_EXD') or Path(root).resolve().parent / 'FINAL FANTASY XIV TC/\u7d20\u6750\u63d0\u53d6/named_tables/exd')
""")
    text = text.replace("    t = d.get('territory') or {}", """    if (d.get('sources') or {}).get('sheets') != 'named_tables/exd':
        bad.append(name + ': expected portable TC sheet label')
    t = d.get('territory') or {}""")
    return text
