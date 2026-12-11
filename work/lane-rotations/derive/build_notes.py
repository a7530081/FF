"""notes.md = notes-head.md + tables.md + differences-reasons.md (if present) + notes-tail.md"""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
parts = ["notes-head.md", "notes-v2.md", "tables.md", "differences-reasons.md", "notes-tail.md"]
txt = "\n".join(open(os.path.join(HERE, p), encoding="utf-8").read() for p in parts if os.path.exists(os.path.join(HERE, p)))
open(os.path.join(HERE, "notes.md"), "w", encoding="utf-8").write(txt)
print(len(txt))
