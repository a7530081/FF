"""Keep the 2.1-2.3 checker relocatable. The shared ignore rule is managed separately."""
import re


def refresh(text, name):
    if name.endswith('.py'):
        text = re.sub(r'^EXD = Path\(os.environ.get\(.*?/named_tables/exd"\)\)$',
                      lambda m: 'EXD = Path(os.environ.get("E27_EXD") or REPO.parent / "FINAL FANTASY XIV TC/\u7d20\u6750\u63d0\u53d6/named_tables/exd")',
                      text, flags=re.M)
    return text
