"""Build the filtered knowledge-base CSV files from the archived PRTS pages."""

from __future__ import annotations

import csv
import html
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "stronghold-protocol-info" / "prts-wiki" / "卫戍协议·规程" / "PRTS盟约记录"
OUTPUT = ROOT / "knowledage-base" / "tables"

CORE_PACTS = {
    "炎",
    "萨尔贡",
    "维多利亚",
    "谢拉格",
    "阿戈尔",
    "叙拉古",
    "卡西米尔",
    "乌萨斯",
    "伊比利亚",
    "莱塔尼亚",
}

TIER_PRICE = {"Ⅰ": 2, "Ⅱ": 3, "Ⅲ": 3, "Ⅳ": 3, "Ⅴ": 4, "Ⅵ": 4}

EQUIPMENT_TIER_SOFT_CAP = {"1": 4, "2": 6, "3": 7, "4": 8, "5": 7, "6": 3}

EQUIPMENT_SOFT_CAP_OVERRIDES = {
    "简易通讯机": 5,
    "寻呼模块": 7,
    "蜂鸣器": 6,
    "动能单手弩": 6,
    "汲取者之喙": 6,
    "驱逐者警棍": 6,
    "不退者卫护系统": 0,
    "动能轰击弩": 0,
    "汲取者之镰": 0,
    "驱逐者防暴装备": 0,
    "天马之耀": 0,
    "终极维式重锤": 0,
}

EQUIPMENT_ALIASES = {
    "简易通讯机": "电话",
    "精打细算玩偶": "兔兔玩偶",
    "见钱眼开玩偶": "奸商玩偶",
    "盟约之币": "金币／一块钱",
    "源石溶剂": "老鼠药",
    "变形同构体": "魔丸／转职球",
}

TRANSFORM_ISOMORPH_PACTS = {
    "炎国短刀": "炎",
    "阿戈尔重刃": "阿戈尔",
    "萨尔贡浓茶": "萨尔贡",
    "伊比利亚骨刺刀": "伊比利亚",
    "莱塔尼亚小鼓": "莱塔尼亚",
    "谢拉格不融冰": "谢拉格",
    "乌萨斯呼吸器": "乌萨斯",
    "卡西米尔竞技旗": "卡西米尔",
    "叙拉古正装": "叙拉古",
    "精准狙击镜": "精准",
    "突袭手雷": "突袭",
    "坚守盾牌": "坚守",
    "不屈弹射器": "不屈",
    "迅捷作战粮": "迅捷",
    "灵巧涡轮手套": "灵巧",
    "奥术法阵": "奥术",
    "聚合急救箱": "聚合",
}


def extract_templates(text: str, prefix: str) -> list[str]:
    """Return balanced MediaWiki template blocks beginning with prefix."""
    blocks: list[str] = []
    cursor = 0
    while True:
        start = text.find(prefix, cursor)
        if start < 0:
            return blocks
        depth = 0
        i = start
        while i < len(text) - 1:
            pair = text[i : i + 2]
            if pair == "{{":
                depth += 1
                i += 2
                continue
            if pair == "}}":
                depth -= 1
                i += 2
                if depth == 0:
                    blocks.append(text[start:i])
                    cursor = i
                    break
                continue
            i += 1
        else:
            raise ValueError(f"Unclosed template starting at character {start}")


def split_top_level(text: str, delimiter: str = "|") -> list[str]:
    parts: list[str] = []
    start = 0
    braces = 0
    brackets = 0
    i = 0
    while i < len(text):
        pair = text[i : i + 2]
        if pair == "{{":
            braces += 1
            i += 2
            continue
        if pair == "}}":
            braces -= 1
            i += 2
            continue
        if pair == "[[":
            brackets += 1
            i += 2
            continue
        if pair == "]]":
            brackets -= 1
            i += 2
            continue
        if text[i] == delimiter and braces == 0 and brackets == 0:
            parts.append(text[start:i])
            start = i + 1
        i += 1
    parts.append(text[start:])
    return parts


def parse_params(block: str) -> dict[str, str]:
    body = block[2:-2]
    parts = split_top_level(body)
    result: dict[str, str] = {"_template": parts[0].strip()}
    positional = 1
    for part in parts[1:]:
        if "=" in part:
            key, value = part.split("=", 1)
            result[key.strip()] = value.strip()
        else:
            result[str(positional)] = part.strip()
            positional += 1
    return result


def _replace_inner_template(match: re.Match[str]) -> str:
    body = match.group(1)
    parts = split_top_level(body)
    name = parts[0].strip().lower()
    args = [p.strip() for p in parts[1:]]
    positional = [p for p in args if "=" not in p]
    named = dict(p.split("=", 1) for p in args if "=" in p)

    if name == "color":
        return positional[1] if len(positional) > 1 else ""
    if name == "发光":
        return positional[1] if len(positional) > 1 else ""
    if name in {"修正lite", "异常效果", "特殊机制"}:
        return positional[0] if positional else ""
    if name == "术语":
        return positional[-1] if positional else ""
    if name == "popup":
        return named.get("内容", "")
    if name.startswith("#var") or name in {"mdi", "干员头像"}:
        return ""
    if positional:
        return positional[-1]
    return ""


def clean_wiki(value: str) -> str:
    value = re.sub(r"<!--[\s\S]*?-->", "", value)
    value = re.sub(r"<br\s*/?>", "；", value, flags=re.I)
    value = re.sub(r"<hr\s*/?>", "；备注：", value, flags=re.I)
    value = re.sub(r"</?(?:span|div|s|nowiki)[^>]*>", "", value, flags=re.I)
    value = re.sub(r"\[\[([^\]|]+)\|([^\]]+)\]\]", r"\2", value)
    value = re.sub(r"\[\[([^\]]+)\]\]", r"\1", value)
    # Repeatedly reduce innermost templates.
    previous = None
    while previous != value and "{{" in value:
        previous = value
        value = re.sub(r"\{\{([^{}]*)\}\}", _replace_inner_template, value)
    value = html.unescape(value)
    value = value.replace("'''", "").replace("''", "")
    value = re.sub(r"[ \t]*\n[ \t]*", "；", value)
    value = re.sub(r"；{2,}", "；", value)
    value = re.sub(r"\s+", " ", value)
    return value.strip(" ；")


def write_csv(name: str, fieldnames: list[str], rows: list[dict[str, object]]) -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    path = OUTPUT / name
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def build_operators() -> int:
    priorities: dict[str, str] = {}
    existing_table = OUTPUT / "operators.csv"
    if existing_table.exists():
        with existing_table.open(encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                priorities[row["干员代号"]] = (row.get("优先级") or "").strip() or "0"

    text = (SOURCE / "干员数据库.txt").read_text(encoding="utf-8")
    token_re = re.compile(r"===(?P<tier>[ⅠⅡⅢⅣⅤⅥ])阶干员===|(?P<entry>\{\{卫戍协议/参战干员\|)")
    tier = ""
    rows: list[dict[str, object]] = []
    for token in token_re.finditer(text):
        if token.group("tier"):
            tier = token.group("tier")
            continue
        block = extract_templates(text[token.start() :], "{{卫戍协议/参战干员|")[0]
        data = parse_params(block)
        pacts = [data.get(f"盟约{i}", "") for i in range(1, 4)]
        pacts = [p for p in pacts if p]
        trait = clean_wiki(data.get("特质1", ""))
        elite_trait = clean_wiki(data.get("特质2", "")) or trait
        rows.append(
            {
                "干员代号": data["干员"],
                "核心盟约": "、".join(p for p in pacts if p in CORE_PACTS),
                "附加盟约": "、".join(p for p in pacts if p not in CORE_PACTS),
                "阶级": tier,
                "售价": TIER_PRICE[tier],
                "特质类型": data.get("特质类型", ""),
                "特质": trait,
                "精锐特质": elite_trait,
                "优先级": priorities.get(data["干员"], "0"),
            }
        )
    write_csv(
        "operators.csv",
        ["干员代号", "核心盟约", "附加盟约", "阶级", "售价", "特质类型", "特质", "精锐特质", "优先级"],
        rows,
    )
    return len(rows)


def build_pacts() -> int:
    text = (SOURCE / "盟约报告.txt").read_text(encoding="utf-8")
    markers = list(re.finditer(r"===(?:\s*)(核心盟约|附加盟约)(?:\s*)===|\{\{卫戍协议/盟约", text))
    pact_type = ""
    rows: list[dict[str, object]] = []
    for marker in markers:
        if marker.group(1):
            pact_type = marker.group(1)
            continue
        block = extract_templates(text[marker.start() :], "{{卫戍协议/盟约")[0]
        data = parse_params(block)
        effect = clean_wiki(data.get("效果", ""))
        if "备注：" in effect:
            relationship, notes = effect.split("备注：", 1)
        else:
            relationship, notes = effect, ""
        rows.append(
            {
                "盟约名": data["盟约"],
                "类型": pact_type,
                "激活所需人数": data.get("人数", ""),
                "效果与层数关系": relationship.strip("；"),
                "机制备注": notes.strip("；"),
            }
        )
    write_csv("pacts.csv", ["盟约名", "类型", "激活所需人数", "效果与层数关系", "机制备注"], rows)
    return len(rows)


def build_strategies() -> int:
    text = (SOURCE / "策略报告.txt").read_text(encoding="utf-8")
    rows: list[dict[str, object]] = []
    for block in extract_templates(text, "{{:卫戍协议/策略"):
        data = parse_params(block)
        rows.append(
            {
                "发起人": data.get("发起人", ""),
                "策略名": data.get("策略", ""),
                "初始目标生命值": data.get("血量", ""),
                "策略效果": clean_wiki(data.get("效果", "")),
            }
        )
    write_csv("strategies.csv", ["发起人", "策略名", "初始目标生命值", "策略效果"], rows)
    return len(rows)


def split_equipment_effect(effect: str) -> tuple[str, str]:
    effect = clean_wiki(effect)
    if "【基础&进阶】" in effect:
        shared = effect.replace("【基础&进阶】", "", 1).strip()
        return shared, shared
    if "【基础】" in effect and "【进阶】" in effect:
        basic, advanced = effect.split("【进阶】", 1)
        return basic.replace("【基础】", "", 1).strip("； "), advanced.strip("； ")
    return effect, effect


def build_equipment() -> int:
    text = (SOURCE / "装备数据库.txt").read_text(encoding="utf-8")
    rows: list[dict[str, object]] = []
    for block in extract_templates(text, "{{:卫戍协议/道具"):
        data = parse_params(block)
        basic, advanced = split_equipment_effect(data.get("效果", ""))
        name = data.get("名称", "")
        tier = data.get("等阶", "")
        transform_pact = "维多利亚" if "维式重锤" in name else TRANSFORM_ISOMORPH_PACTS.get(name, "")
        rows.append(
            {
                "装备名": name,
                "俗称": EQUIPMENT_ALIASES.get(name, ""),
                "阶级": tier,
                "售价": data.get("售价", ""),
                "软上限": EQUIPMENT_SOFT_CAP_OVERRIDES.get(name, EQUIPMENT_TIER_SOFT_CAP[tier]),
                "变形同构体额外盟约": transform_pact,
                "基础效果": basic,
                "进阶效果": advanced,
                "说明": clean_wiki(data.get("备注", "")),
            }
        )
    write_csv(
        "equipment.csv",
        ["装备名", "俗称", "阶级", "售价", "软上限", "变形同构体额外盟约", "基础效果", "进阶效果", "说明"],
        rows,
    )
    return len(rows)


def main() -> None:
    counts = {
        "operators": build_operators(),
        "pacts": build_pacts(),
        "strategies": build_strategies(),
        "equipment": build_equipment(),
    }
    expected = {"operators": 144, "pacts": 26, "strategies": 61, "equipment": 70}
    if counts != expected:
        raise SystemExit(f"Unexpected row counts: {counts}; expected {expected}")
    print(counts)


if __name__ == "__main__":
    main()
