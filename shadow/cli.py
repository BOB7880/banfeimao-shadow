"""半半 · 命令行入口。"""
from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path

from . import engine
from . import ledger


def cmd_export(a):
    print(engine.export_prompt())
    return 0


def cmd_ask(a):
    card = engine.judgment_card(a.question)
    print(engine.render_card(card))
    return 0


def cmd_check(a):
    print(engine.check_boundary(a.text))
    return 0


def cmd_log(a):
    r = ledger.log(Path(a.root), a.question, a.call, a.basis, a.boundary)
    print("记下了 #%s → %s" % (r["id"], r["path"]))
    return 0


def cmd_review(a):
    rows = ledger.pending(Path(a.root))
    if not rows:
        print("账本干净，没有待回看的。")
        return 0
    print("待回看 %d 条：" % len(rows))
    for e in rows:
        print("  #%s %s｜%s｜判断：%s" % (e["id"], e["when"], e["boundary"], e["call"]))
    return 0


def cmd_mark(a):
    ok = ledger.mark(Path(a.root), a.id, a.verdict)
    print("标好了。" if ok else "没找到 #%s" % a.id)
    return 0 if ok else 1


def main(argv=None):
    p = argparse.ArgumentParser(prog="shadow", description="半半：半肥猫的另半个自己")
    p.add_argument("--root", default="vault", help="账本目录，默认 ./vault")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("export", help="导出可直接粘贴的系统提示词")
    s.set_defaults(fn=cmd_export)

    s = sub.add_parser("ask", help="给一个问题，出一张判断卡")
    s.add_argument("question")
    s.set_defaults(fn=cmd_ask)

    s = sub.add_parser("check", help="边界判定：绝不碰 / 人批 / 直出")
    s.add_argument("text")
    s.set_defaults(fn=cmd_check)

    s = sub.add_parser("log", help="记一笔决策")
    s.add_argument("question")
    s.add_argument("--call", required=True)
    s.add_argument("--basis", default="")
    s.add_argument("--boundary", default="人批")
    s.set_defaults(fn=cmd_log)

    s = sub.add_parser("review", help="列出待回看的决策")
    s.set_defaults(fn=cmd_review)

    s = sub.add_parser("mark", help="标一条的回看结果")
    s.add_argument("id")
    s.add_argument("--verdict", required=True)
    s.set_defaults(fn=cmd_mark)

    a = p.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    raise SystemExit(main())
