"""决策账本：每次判断都记一笔，季度回看它对了没有。"""
from __future__ import annotations

import hashlib
from datetime import datetime
from pathlib import Path

HEADER = "# 决策账本 · %s\n\n"


def _ledger_file(root: Path, when: datetime) -> Path:
    d = root / "decisions"
    d.mkdir(parents=True, exist_ok=True)
    return d / (when.strftime("%Y-%m") + ".md")


def make_id(question: str, when: datetime) -> str:
    return hashlib.sha256((question + when.isoformat()).encode()).hexdigest()[:6]


def log(root: Path, question: str, call: str, basis: str = "", boundary: str = "人批",
        when: datetime | None = None) -> dict:
    when = when or datetime.now()
    p = _ledger_file(root, when)
    if not p.exists():
        p.write_text(HEADER % when.strftime("%Y-%m"), encoding="utf-8")
    nid = make_id(question, when)
    line = "- [ ] %s｜#%s｜%s｜判断：%s｜依据：%s｜回看：待\n" % (
        when.strftime("%Y-%m-%d %H:%M"), nid, boundary, call, basis or "（未记）")
    with p.open("a", encoding="utf-8") as f:
        f.write(line)
    return {"id": nid, "path": str(p)}


def entries(root: Path) -> list[dict]:
    out = []
    d = root / "decisions"
    if not d.is_dir():
        return out
    for p in sorted(d.glob("*.md")):
        for ln in p.read_text(encoding="utf-8").splitlines():
            if not ln.startswith("- ["):
                continue
            parts = [x.strip() for x in ln[6:].split("｜")]
            if len(parts) < 3:
                continue
            out.append({
                "raw": ln,
                "done": ln.startswith("- [x]"),
                "when": parts[0],
                "id": parts[1].lstrip("#"),
                "boundary": parts[2],
                "call": parts[3].replace("判断：", "") if len(parts) > 3 else "",
                "basis": parts[4].replace("依据：", "") if len(parts) > 4 else "",
                "review": parts[5].replace("回看：", "") if len(parts) > 5 else "待",
            })
    return out


def pending(root: Path) -> list[dict]:
    return [e for e in entries(root) if not e["done"]]


def mark(root: Path, nid: str, verdict: str) -> bool:
    for e in entries(root):
        if e["id"] == nid:
            for p in (root / "decisions").glob("*.md"):
                lines = p.read_text(encoding="utf-8").splitlines()
                changed = False
                for i, ln in enumerate(lines):
                    if "#%s｜" % nid in ln:
                        lines[i] = ln.replace("- [ ] ", "- [x] ", 1).rstrip()
                        if "｜回看：待" in lines[i]:
                            lines[i] = lines[i].replace("｜回看：待", "｜回看：%s" % verdict)
                        changed = True
                if changed:
                    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
                    return True
    return False
