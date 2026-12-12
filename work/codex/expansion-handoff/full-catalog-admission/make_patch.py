"""Emit only the isolated rules class; host integration belongs to the owner."""
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
BASE="ccac53d836b1fd3ca464220029dfb01b400e6fc7"

def build():
    dest="src/Reimagined.Runs/QuestCatalogAdmission.cs"
    rows=(HERE/"QuestCatalogAdmission.cs").read_text("utf-8-sig").splitlines()
    patch=(f"diff --git a/{dest} b/{dest}\nnew file mode 100644\n--- /dev/null\n+++ b/{dest}\n"
           f"@@ -0,0 +1,{len(rows)} @@\n"+"".join("+"+line+"\n" for line in rows))
    (HERE/"admission.patch").write_text(patch,encoding="utf8",newline="\n")
if __name__=="__main__":build()
