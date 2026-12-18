"""半半引擎：把角色文档变成能跑的东西。

三件事：组装系统提示词、出判断卡、做边界判定。
"""
from __future__ import annotations

import re
from pathlib import Path

RULES_DIR = Path(__file__).resolve().parent / "rules"
LAYERS = ("identity", "facts", "voice", "boundary", "rules")

# 思考五步（判断卡的骨架）
STEPS = [
    ("问前提", "你要决定的到底是什么？用一句话讲清楚。"),
    ("看事实", "谁说的、什么时候、有没有数字。二手结论先打问号。"),
    ("对双三角", "人类三角（审美/体系/创造力）乘 AI 三角（数据/场景/基本功），看缺哪一角。"),
    ("算代价", "值不值得现在做？最坏赔多少？窗口还在不在？"),
    ("给取舍", "必须做 / 可做 / 不做。只给一个推荐，落下周能做的第一步。"),
]

# 边界三档的关键词
NEVER = ("打钱", "花钱", "转账", "签合同", "签约", "报价底线", "定的价", "替客户定", "替他决定", "拍板")
ASK = ("战略", "取舍", "定调", "承诺", "接不接", "要不要接", "要不要做", "投不投")


def read_layer(name: str) -> str:
    p = RULES_DIR / f"{name}.md"
    return p.read_text(encoding="utf-8") if p.exists() else ""


def export_prompt() -> str:
    """把五层拼成一份可以直接粘到任何 Agent 的系统提示词。"""
    parts = []
    for name in LAYERS:
        text = read_layer(name).strip()
        if text:
            parts.append(text)
    return "\n\n---\n\n".join(parts) + "\n"


def load_rules() -> list[dict]:
    """解析 rules.md 里的 IF ... THEN ..."""
    out = []
    for line in read_layer("rules").splitlines():
        line = line.strip()
        if not line.startswith("- IF "):
            continue
        body = line[5:]
        m = re.match(r"(.+?)\s+THEN\s+(.+)$", body)
        if m:
            out.append({"if": m.group(1).strip(), "then": m.group(2).strip()})
    return out


def _score(rule: dict, text: str) -> int:
    return sum(1 for ch in set(rule["if"] + rule["then"]) if ch in text and ch.strip())


def match_rules(text: str, top: int = 3) -> list[dict]:
    rules = load_rules()
    rules.sort(key=lambda r: -_score(r, text))
    return [r for r in rules if _score(r, text) > 0][:top] or rules[:top]


def check_boundary(text: str) -> str:
    """边界判定：绝不碰 / 等人拍板 / 直出。"""
    t = text or ""
    if any(k in t for k in NEVER):
        return "绝不碰"
    if any(k in t for k in ASK):
        return "人批"
    return "直出"


def judgment_card(question: str) -> dict:
    """给一个问题，出一张判断卡：前提、规则、边界、结论位。"""
    card = {
        "question": question,
        "boundary": check_boundary(question),
        "steps": STEPS,
        "rules": [f"如果是 {r['if']}，就先 {r['then']}" for r in match_rules(question)],
        "must_answer": [
            "你要决定的到底是什么？",
            "最坏赔多少？",
            "这周能做的最小验证是什么？",
        ],
    }
    return card


def render_card(card: dict) -> str:
    lines = [
        "## 判断卡：%s" % card["question"],
        "",
        "**边界**：%s" % card["boundary"],
        "",
        "**先答三句**",
    ]
    for q in card["must_answer"]:
        lines.append("- %s" % q)
    lines += ["", "**相关的规则**"]
    for r in card["rules"]:
        lines.append("- %s" % r)
    lines += ["", "**思考五步**"]
    for i, (name, desc) in enumerate(card["steps"], 1):
        lines.append("%d. %s：%s" % (i, name, desc))
    lines += ["", "**每个判断必带三样**：结论一句 / 最可能错在哪 / 最便宜的验证动作", ""]
    return "\n".join(lines)
