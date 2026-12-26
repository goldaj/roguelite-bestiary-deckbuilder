"""Report theoretical budgets without loading the simulator or modifying cards."""
import argparse
import json
import os
import subprocess
import sys
from types import ModuleType

from core.entities import CardDatabase

REVISION = "523e0e49f1f8b31658f267d4bbf9733318e4a02c"
ENTRY = "tools/game-development/balancing/card_audit.py"


def load_audit(toolkit):
    """Read only the reviewed Git objects, even when another branch is checked out."""
    def blob(path):
        return subprocess.check_output(
            ["git", "--no-replace-objects", "-C", str(toolkit), "cat-file", "blob", REVISION + ":" + path],
            env={**os.environ, "GIT_ALLOW_PROTOCOL": "", "GIT_NO_LAZY_FETCH": "1"},
            stderr=subprocess.PIPE,
        )

    catalog = json.loads(blob("catalog/capabilities.json"))
    if not any(item["id"] == "game-balance-tooling" and item["status"] == "available"
               and ENTRY in item["entrypoints"] for item in catalog["capabilities"]):
        raise ValueError("Pinned capability unavailable")
    common = ModuleType("common")
    audit = ModuleType("toolkit_audit")
    exec(compile(blob(ENTRY.rsplit("/", 1)[0] + "/common.py"), "common.py", "exec"), common.__dict__)
    previous = sys.modules.get("common")
    try:
        sys.modules["common"] = common
        exec(compile(blob(ENTRY), ENTRY, "exec"), audit.__dict__)
    finally:
        if previous is None:
            del sys.modules["common"]
        else:
            sys.modules["common"] = previous
    return audit


PROFILE = {
    "stat_weights": {"base_atk": 1, "base_dur": 0.8, "base_spd": 0.5},
    "stat_offsets": {"base_spd": -1},
    "modifier_field": "keywords",
    "modifier_weights": {
        "TIRAILLEUR": 0.5, "GARDE": 0.5, "VOL": 0.5,
        "PERCEE": 1, "BOND": 1, "CARAPACE": 1, "ETHEREE": 1,
    },
    "unknown_modifier_weight": 0.5, "cost_penalty": 0.5,
    "budgets": {"COMMON": 5, "UNCOMMON": 7, "RARE": 9, "EPIC": 11, "LEGENDARY": 13},
    "default_budget": 5, "tolerance": 1,
}


def normalize(card):
    return {
        "id": card.id, "cost": card.cost, "rarity": card.rarity.name,
        "base_atk": card.base_atk, "base_dur": card.base_dur, "base_spd": card.base_spd,
        "keywords": sorted(keyword.name for keyword in card.keywords),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--toolkit", required=True)
    args = parser.parse_args()
    try:
        db = CardDatabase()
        cards = [normalize(db.create_card(key)) for key in db.cards]
        report = load_audit(args.toolkit).audit_budgets(cards, PROFILE)
        print(json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2))
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
