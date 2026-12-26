"""Calculate exact operator-pool expectations after random pact bans."""

from __future__ import annotations

import csv
from itertools import combinations
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
TABLES = ROOT / "knowledage-base" / "tables"
OUTPUT = TABLES / "ban-pool-expectations.csv"

UNBANNABLE_ADDITIONAL_PACTS = {"投资人", "协防干员", "调和", "独行", "绝技"}
TIER_NUMBER = {"Ⅰ": 1, "Ⅱ": 2, "Ⅲ": 3, "Ⅳ": 4, "Ⅴ": 5, "Ⅵ": 6}


def read_csv(name: str) -> list[dict[str, str]]:
    with (TABLES / name).open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def split_pacts(value: str) -> frozenset[str]:
    return frozenset(pact for pact in value.split("、") if pact)


def is_available(
    operator: dict[str, object], disabled_core: frozenset[str], disabled_additional: frozenset[str]
) -> bool:
    core_pacts = operator["核心盟约"]
    additional_pacts = operator["附加盟约"]
    if core_pacts:
        return not core_pacts.issubset(disabled_core)
    if additional_pacts:
        return not additional_pacts.issubset(disabled_additional)
    return True


def format_expectation(total: int, cases: int) -> str:
    return f"{total / cases:.6f}"


def main() -> None:
    pacts = read_csv("pacts.csv")
    core_pacts = sorted(row["盟约名"] for row in pacts if row["类型"] == "核心盟约")
    additional_pacts = {row["盟约名"] for row in pacts if row["类型"] == "附加盟约"}
    bannable_additional = sorted(additional_pacts - UNBANNABLE_ADDITIONAL_PACTS)

    if len(core_pacts) != 10 or len(bannable_additional) != 11:
        raise SystemExit(
            f"Unexpected pact counts: {len(core_pacts)} core, "
            f"{len(bannable_additional)} bannable additional"
        )

    soft_caps = {
        TIER_NUMBER[row["干员阶级"]]: {
            "通常": int(row["通常软上限（非单人）"]),
            "单人": int(row["单人模拟软上限"]),
        }
        for row in read_csv("operator-soft-caps.csv")
    }
    operators: list[dict[str, object]] = []
    for row in read_csv("operators.csv"):
        operators.append(
            {
                "干员代号": row["干员代号"],
                "核心盟约": split_pacts(row["核心盟约"]),
                "附加盟约": split_pacts(row["附加盟约"]),
                "阶级": TIER_NUMBER[row["阶级"]],
            }
        )

    core_choices = [frozenset(choice) for choice in combinations(core_pacts, 5)]
    additional_choices = [frozenset(choice) for choice in combinations(bannable_additional, 5)]
    cases = len(core_choices) * len(additional_choices)

    totals = {
        level: {"可用干员数": 0, "通常池大小": 0, "单人池大小": 0}
        for level in range(1, 7)
    }
    for disabled_core in core_choices:
        for disabled_additional in additional_choices:
            available = [
                operator
                for operator in operators
                if is_available(operator, disabled_core, disabled_additional)
            ]
            for level in range(1, 7):
                eligible = [operator for operator in available if operator["阶级"] <= level]
                totals[level]["可用干员数"] += len(eligible)
                totals[level]["通常池大小"] += sum(
                    soft_caps[operator["阶级"]]["通常"] for operator in eligible
                )
                totals[level]["单人池大小"] += sum(
                    soft_caps[operator["阶级"]]["单人"] for operator in eligible
                )

    fieldnames = [
        "调度中心等级",
        "未禁用时干员数",
        "期望可用干员数",
        "未禁用时通常池大小",
        "期望通常池大小",
        "未禁用时单人池大小",
        "期望单人池大小",
    ]
    with OUTPUT.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for level in range(1, 7):
            eligible_before_bans = [operator for operator in operators if operator["阶级"] <= level]
            writer.writerow(
                {
                    "调度中心等级": level,
                    "未禁用时干员数": len(eligible_before_bans),
                    "期望可用干员数": format_expectation(totals[level]["可用干员数"], cases),
                    "未禁用时通常池大小": sum(
                        soft_caps[operator["阶级"]]["通常"] for operator in eligible_before_bans
                    ),
                    "期望通常池大小": format_expectation(totals[level]["通常池大小"], cases),
                    "未禁用时单人池大小": sum(
                        soft_caps[operator["阶级"]]["单人"] for operator in eligible_before_bans
                    ),
                    "期望单人池大小": format_expectation(totals[level]["单人池大小"], cases),
                }
            )

    print(f"core pacts: {len(core_pacts)}; bannable additional pacts: {len(bannable_additional)}")
    print(f"exact ban combinations: {cases}")
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
