"""Shared helpers for the read-only project tools. Standard library only."""
from __future__ import annotations

import os
import re
import stat
import sys

# Windows user-folder paths in any of the spellings that show up in source files.
_USER_PATTERNS = [
    re.compile(r"(?i)([a-z]:(?:\\\\|\\|/)+users(?:\\\\|\\|/)+)([^\\/\s\"'<>|:*?]+)"),
    re.compile(r"(?i)(/(?:mnt/)?[a-z]/users/)([^\\/\s\"'<>|:*?]+)"),
]
USER_PLACEHOLDER = "<使用者>"

DEFAULT_SKIP_DIRS = {
    ".git", ".vs", ".venv", "venv", "node_modules", "__pycache__", "bin", "obj",
}
MAX_TEXT_BYTES = 2 * 1024 * 1024


def redact_user(text: str) -> str:
    """Replace the account name inside a Windows user-folder path."""
    for pat in _USER_PATTERNS:
        text = pat.sub(lambda m: m.group(1) + USER_PLACEHOLDER, text)
    return text


def has_user_path(text: str) -> bool:
    return any(p.search(text) for p in _USER_PATTERNS)


def is_reparse_point(path: str) -> bool:
    """True for symlinks and Windows junctions. Never follows the link."""
    try:
        st = os.lstat(path)
    except OSError:
        return False
    if stat.S_ISLNK(st.st_mode):
        return True
    attrs = getattr(st, "st_file_attributes", 0)
    return bool(attrs & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))


def link_target(path: str) -> str:
    try:
        return os.readlink(path)
    except OSError:
        return "(讀不到目標)"


def read_text(path: str, limit: int = MAX_TEXT_BYTES) -> str | None:
    """Return the file as text, or None for binary, oversized or unreadable files."""
    try:
        if os.path.getsize(path) > limit:
            return None
        with open(path, "rb") as fh:
            raw = fh.read()
    except OSError:
        return None
    if b"\x00" in raw[:8192]:
        # UTF-16 text files are common on Windows; anything else with NULs is binary.
        if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
            try:
                return raw.decode("utf-16")
            except UnicodeDecodeError:
                return None
        return None
    for enc in ("utf-8-sig", "cp950"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def tree_size(root: str) -> tuple[int, int, list[str]]:
    """Total bytes and file count under root, without entering reparse points.

    Returns (bytes, files, reparse_points_found).
    """
    total = 0
    files = 0
    links: list[str] = []
    stack = [root]
    while stack:
        cur = stack.pop()
        try:
            it = os.scandir(cur)
        except OSError:
            continue
        with it:
            for entry in it:
                p = entry.path
                if is_reparse_point(p):
                    links.append(p)
                    continue
                try:
                    if entry.is_dir(follow_symlinks=False):
                        stack.append(p)
                    else:
                        total += entry.stat(follow_symlinks=False).st_size
                        files += 1
                except OSError:
                    continue
    return total, files, links


def human(n: int) -> str:
    size = float(n)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024 or unit == "TB":
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024
    return f"{n} B"


def rel(path: str, root: str) -> str:
    return os.path.relpath(path, root).replace("\\", "/")


def emit(text: str, out: str | None) -> None:
    """Write the report as UTF-8 to a file, or to stdout when no file is given."""
    if out:
        os.makedirs(os.path.dirname(os.path.abspath(out)) or ".", exist_ok=True)
        with open(out, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        print(f"已寫入 {out}")
    else:
        try:
            sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        except (AttributeError, ValueError):
            pass
        sys.stdout.write(text)
