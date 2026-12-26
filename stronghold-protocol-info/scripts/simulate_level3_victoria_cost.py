"""Estimate the level-3 cost of finding Jessica and two Victoria units.

The model is intentionally explicit:

* other players start with no operators;
* by default, the player starts with three distinct tier-1 and one tier-2
  non-Victoria operators;
* Victoria is not disabled, while the other bans are sampled uniformly;
* a level-3 shop has four operator slots and only tiers 1-3;
* buying a third identical operator triggers the tier-4 special recruitment;
* special recruitment has three slots; choose Jessica first, then White Iron;
* an unneeded special-recruitment result and its non-Victoria elite source are
  immediately sold for one fund each;
* operator traits and strategies do not modify costs or probabilities;
* duplicate Victoria units count separately toward the three-unit activation;
* battlefield and preparation-area capacity is 18 operators in total;
* shop and special-recruitment slots use the same snapshot distribution and
  are sampled independently, matching the documented per-slot probability.

This is a Monte Carlo policy comparison, not a proof of the globally optimal
buying policy.  Policies differ by the highest fodder tier they buy and the
maximum number of unfinished non-Victoria sets held at once.
"""

from __future__ import annotations

import argparse
import csv
import math
import random
import statistics
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
TABLES = ROOT / "knowledage-base" / "tables"

TARGET = "涤火杰西卡"
WHITE_IRON = "白铁"
UNBANNABLE_ADDITIONAL_PACTS = {"投资人", "协防干员", "调和", "独行", "绝技"}
TIER_NUMBER = {"Ⅰ": 1, "Ⅱ": 2, "Ⅲ": 3, "Ⅳ": 4, "Ⅴ": 5, "Ⅵ": 6}


@dataclass(frozen=True)
class Operator:
    name: str
    core_pacts: frozenset[str]
    additional_pacts: frozenset[str]
    tier: int
    price: int
    soft_cap: int

    @property
    def is_victoria(self) -> bool:
        return "维多利亚" in self.core_pacts


@dataclass(frozen=True)
class Policy:
    max_fodder_tier: int
    max_open_sets: int

    @property
    def name(self) -> str:
        open_sets = "不限" if self.max_open_sets >= 999 else str(self.max_open_sets)
        return f"素材≤{self.max_fodder_tier}阶/活跃素材种类≤{open_sets}"


@dataclass
class TrialResult:
    shop_batches: int
    collisions: int
    purchase_cost: int
    sale_income: int

    @property
    def paid_refreshes_if_first_free(self) -> int:
        return max(0, self.shop_batches - 1)

    @property
    def net_cost_all_batches_paid(self) -> int:
        return self.shop_batches + self.purchase_cost - self.sale_income

    @property
    def net_cost_first_batch_free(self) -> int:
        return self.paid_refreshes_if_first_free + self.purchase_cost - self.sale_income


def read_csv(name: str) -> list[dict[str, str]]:
    with (TABLES / name).open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def split_pacts(value: str) -> frozenset[str]:
    return frozenset(pact for pact in value.split("、") if pact)


def load_data() -> tuple[list[Operator], list[str], list[str]]:
    pacts = read_csv("pacts.csv")
    core_pacts = sorted(row["盟约名"] for row in pacts if row["类型"] == "核心盟约")
    bannable_additional = sorted(
        row["盟约名"]
        for row in pacts
        if row["类型"] == "附加盟约"
        and row["盟约名"] not in UNBANNABLE_ADDITIONAL_PACTS
    )
    soft_caps = {
        TIER_NUMBER[row["干员阶级"]]: int(row["通常软上限（非单人）"])
        for row in read_csv("operator-soft-caps.csv")
    }
    operators = [
        Operator(
            name=row["干员代号"],
            core_pacts=split_pacts(row["核心盟约"]),
            additional_pacts=split_pacts(row["附加盟约"]),
            tier=TIER_NUMBER[row["阶级"]],
            price=int(row["售价"]),
            soft_cap=soft_caps[TIER_NUMBER[row["阶级"]]],
        )
        for row in read_csv("operators.csv")
    ]
    return operators, core_pacts, bannable_additional


def is_available(
    operator: Operator, disabled_core: set[str], disabled_additional: set[str]
) -> bool:
    if operator.core_pacts:
        return not operator.core_pacts.issubset(disabled_core)
    if operator.additional_pacts:
        return not operator.additional_pacts.issubset(disabled_additional)
    return True


def draw_batch(
    rng: random.Random,
    operators: list[Operator],
    held: dict[str, int],
    slots: int,
) -> list[Operator]:
    weighted: list[tuple[Operator, int]] = []
    total = 0
    for operator in operators:
        remaining = operator.soft_cap - held[operator.name]
        if remaining > 0:
            total += remaining
            weighted.append((operator, total))
    if total <= 0:
        raise RuntimeError("No operators remain in the candidate pool")

    result: list[Operator] = []
    for _ in range(slots):
        value = rng.randrange(total)
        for operator, cumulative in weighted:
            if value < cumulative:
                result.append(operator)
                break
    return result


def run_trial(
    rng: random.Random,
    all_operators: list[Operator],
    core_pacts: list[str],
    bannable_additional: list[str],
    policy: Policy,
    initial_tier1: int,
    initial_tier2: int,
    capacity: int,
) -> TrialResult:
    # Condition on Victoria being enabled: choose all five disabled core pacts
    # from the other nine.
    disabled_core = set(rng.sample([p for p in core_pacts if p != "维多利亚"], 5))
    disabled_additional = set(rng.sample(bannable_additional, 5))
    available = [
        operator
        for operator in all_operators
        if is_available(operator, disabled_core, disabled_additional)
    ]
    shop_pool = [operator for operator in available if operator.tier <= 3]
    special_pool = [operator for operator in available if operator.tier == 4]
    by_name = {operator.name: operator for operator in available}
    if TARGET not in by_name or WHITE_IRON not in by_name:
        raise RuntimeError("Victoria target unexpectedly unavailable")

    held: dict[str, int] = defaultdict(int)
    shop_batches = 0
    collisions = 0
    purchase_cost = 0
    sale_income = 0

    initial_tier1_candidates = [
        operator for operator in shop_pool if operator.tier == 1 and not operator.is_victoria
    ]
    initial_tier2_candidates = [
        operator for operator in shop_pool if operator.tier == 2 and not operator.is_victoria
    ]
    if initial_tier1 > len(initial_tier1_candidates) or initial_tier2 > len(initial_tier2_candidates):
        raise RuntimeError("Not enough eligible non-Victoria operators for the initial holdings")
    for operator in rng.sample(initial_tier1_candidates, initial_tier1):
        held[operator.name] = 1
    for operator in rng.sample(initial_tier2_candidates, initial_tier2):
        held[operator.name] += 1
    if sum(held.values()) > capacity:
        raise RuntimeError("Initial holdings exceed operator capacity")

    def victoria_companions() -> int:
        return sum(
            count
            for name, count in held.items()
            if name != TARGET and by_name[name].is_victoria
        )

    def goal_reached() -> bool:
        return held[TARGET] >= 1 and victoria_companions() >= 2

    def positions_used() -> int:
        # All retained operators are normal in this policy.  A third source
        # copy combines and is sold before the next purchase decision.
        return sum(held.values())

    def sell_fodder_to_make_space(exclude: str = "") -> bool:
        nonlocal sale_income
        candidates = [
            name
            for name, count in held.items()
            if count > 0 and name != exclude and not by_name[name].is_victoria
        ]
        if not candidates:
            return False
        # Preserve pairs before singles.  Among equally advanced sets, discard
        # the higher-tier material first because it costs more to complete.
        name = min(candidates, key=lambda item: (held[item], -by_name[item].tier, item))
        held[name] -= 1
        sale_income += 1
        return True

    while not goal_reached():
        shop_batches += 1
        if shop_batches > 10_000:
            raise RuntimeError(f"Policy did not converge: {policy.name}")

        # All four slots use the pre-purchase snapshot.
        shop = draw_batch(rng, shop_pool, held, 4)
        for operator in shop:
            if goal_reached():
                break

            if operator.is_victoria:
                # Jessica is tier 4 and cannot occur here.  Keep up to the two
                # companion units required by the goal.  Never buy a third
                # identical Victoria: automatic elite combination would turn
                # two useful units into one and is not used as fodder here.
                if victoria_companions() < 2 and held[operator.name] < 2:
                    if positions_used() >= capacity and not sell_fodder_to_make_space():
                        continue
                    held[operator.name] += 1
                    purchase_cost += operator.price
                continue

            # max_fodder_tier controls opening new sets.  Initial higher-tier
            # holdings may still be completed rather than discarded.
            if held[operator.name] == 0 and operator.tier > policy.max_fodder_tier:
                continue

            open_sets = sum(
                1
                for name, count in held.items()
                if count > 0 and not by_name[name].is_victoria
            )
            if held[operator.name] == 0 and open_sets >= policy.max_open_sets:
                continue

            if positions_used() >= capacity:
                # Do not discard an existing set merely to open a new one.  A
                # matching copy may replace a less advanced fodder holding.
                if held[operator.name] == 0:
                    continue
                if not sell_fodder_to_make_space(exclude=operator.name):
                    continue

            held[operator.name] += 1
            purchase_cost += operator.price
            if held[operator.name] < 3:
                continue

            collisions += 1
            candidates = draw_batch(rng, special_pool, held, 3)
            candidate_names = {candidate.name for candidate in candidates}
            if held[TARGET] == 0 and TARGET in candidate_names:
                held[TARGET] += 1
            elif victoria_companions() < 2 and WHITE_IRON in candidate_names:
                held[WHITE_IRON] += 1
            else:
                # The chosen special-recruitment result is free and is sold.
                sale_income += 1

            # The non-Victoria elite source still occupies three pool units
            # until sold; selling restores all three copies to the pool.
            sale_income += 1
            held[operator.name] = 0

    # Liquidate unfinished non-Victoria fodder.  The completed target formation
    # is retained, so its purchase cost remains part of the result.
    for name, count in list(held.items()):
        if count and not by_name[name].is_victoria:
            sale_income += count
            held[name] = 0

    return TrialResult(
        shop_batches=shop_batches,
        collisions=collisions,
        purchase_cost=purchase_cost,
        sale_income=sale_income,
    )


def mean_ci95(values: list[float]) -> tuple[float, float]:
    mean = statistics.fmean(values)
    if len(values) < 2:
        return mean, 0.0
    half_width = 1.96 * statistics.stdev(values) / math.sqrt(len(values))
    return mean, half_width


def evaluate_policy(
    policy: Policy,
    trials: int,
    seed: int,
    operators: list[Operator],
    core_pacts: list[str],
    bannable_additional: list[str],
    initial_tier1: int,
    initial_tier2: int,
    capacity: int,
) -> dict[str, float | str]:
    rng = random.Random(seed)
    results = [
        run_trial(
            rng,
            operators,
            core_pacts,
            bannable_additional,
            policy,
            initial_tier1,
            initial_tier2,
            capacity,
        )
        for _ in range(trials)
    ]
    net_free, net_free_ci = mean_ci95([r.net_cost_first_batch_free for r in results])
    net_paid, net_paid_ci = mean_ci95([r.net_cost_all_batches_paid for r in results])
    refreshes, refreshes_ci = mean_ci95([r.shop_batches for r in results])
    collisions, collisions_ci = mean_ci95([r.collisions for r in results])
    purchases, _ = mean_ci95([r.purchase_cost for r in results])
    sales, _ = mean_ci95([r.sale_income for r in results])
    return {
        "策略": policy.name,
        "样本数": trials,
        "初始Ⅰ阶非维多利亚": initial_tier1,
        "初始Ⅱ阶非维多利亚": initial_tier2,
        "位置容量": capacity,
        "商店批次": refreshes,
        "商店批次95%半宽": refreshes_ci,
        "碰牌次数": collisions,
        "碰牌次数95%半宽": collisions_ci,
        "购买支出": purchases,
        "售出收入": sales,
        "净成本_首批免费": net_free,
        "净成本_首批免费95%半宽": net_free_ci,
        "净成本_全部付费": net_paid,
        "净成本_全部付费95%半宽": net_paid_ci,
    }


def policies_from_args(args: argparse.Namespace) -> list[Policy]:
    if not args.grid:
        return [Policy(args.max_fodder_tier, args.max_open_sets)]
    return [
        Policy(max_tier, max_open)
        for max_tier in (1, 2, 3)
        for max_open in (2, 4, 8, 999)
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=int, default=20_000, help="trials per policy")
    parser.add_argument("--seed", type=int, default=20261213)
    parser.add_argument("--grid", action="store_true", help="compare a policy grid")
    parser.add_argument("--max-fodder-tier", type=int, choices=(1, 2, 3), default=1)
    parser.add_argument("--max-open-sets", type=int, default=8)
    parser.add_argument("--initial-tier1", type=int, default=3)
    parser.add_argument("--initial-tier2", type=int, default=1)
    parser.add_argument("--capacity", type=int, default=18)
    args = parser.parse_args()
    if args.trials <= 0 or args.max_open_sets <= 0 or args.capacity <= 0:
        parser.error("trials, max-open-sets, and capacity must be positive")
    if args.initial_tier1 < 0 or args.initial_tier2 < 0:
        parser.error("initial holdings cannot be negative")

    operators, core_pacts, bannable_additional = load_data()
    rows = []
    for index, policy in enumerate(policies_from_args(args)):
        rows.append(
            evaluate_policy(
                policy,
                args.trials,
                args.seed + index * 1_000_003,
                operators,
                core_pacts,
                bannable_additional,
                args.initial_tier1,
                args.initial_tier2,
                args.capacity,
            )
        )
    rows.sort(key=lambda row: float(row["净成本_首批免费"]))

    fieldnames = list(rows[0])
    writer = csv.DictWriter(__import__("sys").stdout, fieldnames=fieldnames)
    writer.writeheader()
    for row in rows:
        writer.writerow(
            {
                key: f"{value:.6f}" if isinstance(value, float) else value
                for key, value in row.items()
            }
        )


if __name__ == "__main__":
    main()
