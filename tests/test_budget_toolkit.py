from __future__ import annotations

import ast
import os
from pathlib import Path
import subprocess

import pytest

from core.entities import CardDatabase, Rarity, Keyword, StatusEffect
from tools import budget_toolkit as adapter


def native_formulas():
    # Keep the optional simulator imports out of the formula test.
    path = Path(__file__).resolve().parents[1] / "core/balance.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    formulas, = (node for node in tree.body if isinstance(node, ast.ClassDef)
                 and node.name == "BalanceFormulas")
    scope = dict(Rarity=Rarity, Keyword=Keyword, StatusEffect=StatusEffect)
    exec(compile(ast.Module(body=[formulas], type_ignores=[]), str(path), "exec"), scope)
    return scope["BalanceFormulas"]


def test_catalogue_profile():
    db = CardDatabase()
    native = native_formulas()
    assert len(db.cards) == 90
    for key in db.cards:
        card = db.create_card(key)
        row = adapter.normalize(card)
        assert row["id"] == key
        assert adapter.PROFILE["budgets"][row["rarity"]] == native.validate_card(card)["budget"]
    for keyword in Keyword:
        assert adapter.PROFILE["modifier_weights"][keyword.name] == native.keyword_cost(keyword)


def test_missing_access():
    with pytest.raises((OSError, subprocess.CalledProcessError)):
        adapter.load_audit(__file__)


@pytest.mark.skipif(not os.getenv("AGENT_TOOLKIT_DIR"), reason="local toolkit needed")
def test_budget_parity():
    db = CardDatabase()
    native = native_formulas()
    audit = adapter.load_audit(os.environ["AGENT_TOOLKIT_DIR"])
    cards = [db.create_card(key) for key in db.cards]
    rows = [adapter.normalize(card) for card in cards]
    results = audit.audit_budgets(rows, adapter.PROFILE)["cards"]
    assert len(results) == len(cards)
    for result, card in zip(results, cards):
        expected = native.validate_card(card)
        assert result["id"] == card.id
        for key in ("budget", "valid", "recommendation"):
            assert result[key] == expected[key]
        for key in ("actual", "difference"):
            assert result[key] == pytest.approx(expected[key], abs=1e-12, rel=0)
    for invalid in (rows[:1] * 2, [dict(rows[0], cost=-1)]):
        with pytest.raises(ValueError):
            audit.audit_budgets(invalid, adapter.PROFILE)
