from datetime import datetime
from pathlib import Path

from shadow import engine, ledger


def test_export_has_all_layers():
    p = engine.export_prompt()
    for k in ["半半", "二十四年", "80 / 15 / 5", "IF 没有判断标准"]:
        assert k in p


def test_load_rules_parsed():
    rules = engine.load_rules()
    assert len(rules) >= 8
    assert all("if" in r and "then" in r for r in rules)


def test_boundary_never():
    for t in ["给他打钱", "签合同", "定报价底线", "替他决定"]:
        assert engine.check_boundary(t) == "绝不碰", t


def test_boundary_ask():
    for t in ["要不要接这单", "这个战略取舍怎么做", "内容定调"]:
        assert engine.check_boundary(t) == "人批", t


def test_boundary_direct():
    assert engine.check_boundary("帮我算一下这笔账") == "直出"


def test_card_has_three_parts():
    card = engine.judgment_card("要不要加量投流")
    assert card["must_answer"]
    assert card["rules"]
    text = engine.render_card(card)
    assert "最可能错在哪" in text and "验证动作" in text


def test_ledger_log_and_review(tmp_path):
    r = ledger.log(tmp_path, "要不要接这单", "先算账再接", "去年同类单毛利算过", "人批",
                   when=datetime(2026, 12, 18, 16, 0))
    assert len(r["id"]) == 6
    assert len(ledger.pending(tmp_path)) == 1
    assert ledger.mark(tmp_path, r["id"], "对了") is True
    assert ledger.pending(tmp_path) == []


def test_ledger_mark_missing_is_safe(tmp_path):
    assert ledger.mark(tmp_path, "zzzzzz", "对了") is False
