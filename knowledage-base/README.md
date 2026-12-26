# 卫戍协议局内知识库

本知识库只关注开始模拟后的局内信息，并以隐秘核心为主要挑战目标。筛选与维护规范见项目根目录的 [`AGENTS.md`](../AGENTS.md)。

## 阅读顺序

1. [游戏术语](00-game-terms.md)
2. [局内流程](01-in-simulation-flow.md)
3. [干员](02-operators.md)
4. [盟约](03-pacts.md)
5. [策略](04-strategies.md)
6. [装备](05-equipment.md)
7. [机变阶段](07-contingency-stage.md)
8. [隐秘核心](08-hidden-core.md)

## 数据表

- [`game-terms.csv`](tables/game-terms.csv)
- [`round-funds.csv`](tables/round-funds.csv)
- [`dispatch-center-upgrades.csv`](tables/dispatch-center-upgrades.csv)
- [`dispatch-center-slots.csv`](tables/dispatch-center-slots.csv)
- [`operator-soft-caps.csv`](tables/operator-soft-caps.csv)
- [`operator-capacity.csv`](tables/operator-capacity.csv)
- [`ban-pool-expectations.csv`](tables/ban-pool-expectations.csv)
- [`equipment-soft-caps.csv`](tables/equipment-soft-caps.csv)
- [`operators.csv`](tables/operators.csv)
- [`pacts.csv`](tables/pacts.csv)
- [`strategies.csv`](tables/strategies.csv)
- [`equipment.csv`](tables/equipment.csv)
- [`contingency-stage-rounds.csv`](tables/contingency-stage-rounds.csv)

## 来源与生成

规则说明来自 `stronghold-protocol-info/official-guideline`、`stronghold-protocol-info/prts-wiki` 以及明确标注的 `stronghold-protocol-info/patch` 补充资料。

干员、盟约、策略和装备表由以下命令重新生成：

```powershell
python stronghold-protocol-info/scripts/build_knowledge_base.py
```

重新生成后应核对记录数：干员144、盟约26、策略61、装备70。

盟约随机禁用后的干员数与商店池大小期望由以下命令精确枚举生成：

```powershell
python stronghold-protocol-info/scripts/calculate_ban_pool_expectations.py
```
