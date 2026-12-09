# -*- coding: utf-8 -*-
"""Situation Anchor v0.1 — 四维立体坐标系定位原语（智能体「此时此地」情境锚）

定位：二十八宿「时空一体」映射的定位原语。差分坐标编解码器（diff_coord_codec）
解决「在哪里」，本原语解决「此时此地的情境整体归位」——为世界模型中的任一条
观察/记录打一个四维情境戳。

四轴定义（星·兽·曜三位一体 ＋ 三值真值，各轴独立注册表，均可换表不换值）：
  D1 时序轴（曜）：28 槽环形周期的槽位——现在处在周期第几格；
  D2 空间轴（星）：宿界分区＋宿内位置——处在哪个分区（宿ID）；
  D3 语义轴（兽）：基符刻度——这一情境以哪个基符命名（注册表 23 基符）；
  D4 真值轴（枢）：四维三值状态（81 首空间）——情境的三值真值取值。

情境空间规模：28 × 28 × 23 × 81 ＝ 1,460,592 个锚位，有限封闭、可枚举、可机验。
规范串：SIT|<原语版本>|t<槽位>|x<宿ID>|s<基符>|v<四位三值>
纪律：任一轴越界即拒绝（fail-closed），零临场造轴。

自测五组：
  T1  合法锚构建＋规范串往返恒等
  T2  四轴各自 fail-closed（5 类非法输入全拒绝）
  T3  情境空间有限封闭（规模 = 1,460,592）
  T4  打戳往返恒等（打戳→解析→再打戳）
  T5  星兽曜三视图与宿位注册表对齐
"""

import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = "v0.1"
CYCLE = 28
TRITS = {0, 1, 2}
VALUE_LEN = 4  # 四维三值（81 首）

# 语义轴注册表：23 基符（转译闭环词表口径，与符号编码表三值坐标同源推演）
SEMANTIC_TERMS = [
    "元道总根", "升维", "升维算子", "叠加态", "场域扩散", "场锚定点",
    "太极", "存在基元", "态坍缩", "意识相干", "无极", "本源基频",
    "空间折叠", "维度原点", "能符转化", "自我指涉", "觉知", "觉知基元",
    "谐波共振", "边界湮灭", "降维", "降维算子", "非局域联结",
]
TERMS = set(SEMANTIC_TERMS)


def load_table():
    with open(os.path.join(HERE, "symbol_table_28_mansions_v0.2.json"), encoding="utf-8") as f:
        return json.load(f)


_TABLE = load_table()
_XIU = {x["id"]: x for x in _TABLE["mansions"]}
_XIU_SLOTS = sorted({x["temporal_slot"] for x in _TABLE["mansions"]})


def anchor(tick, mansion_id, term, value):
    """构建情境锚。返回 dict（含规范串）。任一轴非法即 ValueError。"""
    if tick not in _XIU_SLOTS:
        raise ValueError(f"D1 时序轴越界: {tick!r}（合法槽位 0..27）")
    if mansion_id not in _XIU:
        raise ValueError(f"D2 空间轴越界: {mansion_id!r}（非在册宿位）")
    if term not in TERMS:
        raise ValueError(f"D3 语义轴越界: {term!r}（非在册基符）")
    if (not isinstance(value, (tuple, list)) or len(value) != VALUE_LEN
            or any(v not in TRITS for v in value)):
        raise ValueError(f"D4 真值轴越界: {value!r}（须为 {VALUE_LEN} 位三值）")
    return {
        "version": VERSION,
        "temporal": {"slot": tick, "cycle": CYCLE, "reading": f"slot {tick + 1}/28"},
        "spatial": {"mansion": mansion_id, "juxing": _XIU[mansion_id]["juxing"]},
        "semantic": {"term": term, "qinshou": _XIU[mansion_id]["qinshou"],
                     "yao": _XIU[mansion_id]["yao"]},
        "truth": tuple(value),
        "canonical": f"SIT|{VERSION}|t{tick:02d}|x{mansion_id}|s{term}|v{''.join(map(str, value))}",
    }


def from_canonical(code):
    """规范串 → 情境锚（校验后重建）。"""
    parts = code.split("|")
    if len(parts) != 6 or parts[0] != "SIT" or parts[1] != VERSION:
        raise ValueError(f"not a situation anchor code: {code!r}")
    tick = int(parts[2][1:])
    mansion_id = parts[3][1:]
    term = parts[4][1:]
    value = tuple(int(c) for c in parts[5][1:])
    return anchor(tick, mansion_id, term, value)


def space_size():
    """情境空间规模（有限封闭性核验）。"""
    return len(_XIU_SLOTS) * len(_XIU) * len(TERMS) * (3 ** VALUE_LEN)


def stamp(text, tick, mansion_id, term, value):
    """世界模型打戳：一条观察/记录以情境锚归位。"""
    a = anchor(tick, mansion_id, term, value)
    return {"anchor": a["canonical"], "record": text,
            "reading": f"{a['temporal']['reading']} | {a['spatial']['mansion']} | "
                       f"{a['semantic']['term']} | truth {a['truth']}"}


def _self_test():
    results = []

    # T1 合法锚构建 + 规范串往返
    a = anchor(0, "角", "太极", (1, 0, 2, 1))
    b = from_canonical(a["canonical"])
    results.append(("T1 canonical round-trip", b["canonical"] == a["canonical"]
                    and b["truth"] == (1, 0, 2, 1)))

    # T2 四轴各自 fail-closed
    rejected = 0
    for bad in [(28, "角", "太极", (1, 0, 2, 1)),      # 时序越界
                (0, "猫", "太极", (1, 0, 2, 1)),        # 空间越界
                (0, "角", "量子猫", (1, 0, 2, 1)),      # 语义越界
                (0, "角", "太极", (1, 0, 2, 3)),        # 真值越界（非三值）
                (0, "角", "太极", (1, 0, 2))]:          # 真值维数不足
        try:
            anchor(*bad)
        except ValueError:
            rejected += 1
    results.append(("T2 fail-closed 5/5", rejected == 5))

    # T3 情境空间有限封闭
    results.append(("T3 space size = 1,460,592", space_size() == 28 * 28 * 23 * 81))

    # T4 打戳往返：打戳 → 解析 → 再打戳，恒等
    s1 = stamp("observation: field diffusion", 6, "箕", "场域扩散", (2, 1, 0, 0))
    a2 = from_canonical(s1["anchor"])
    s2 = stamp(s1["record"], a2["temporal"]["slot"], a2["spatial"]["mansion"],
               a2["semantic"]["term"], a2["truth"])
    results.append(("T4 stamp round-trip", s1["anchor"] == s2["anchor"]
                    and s1["reading"] == s2["reading"]))

    # T5 三读数齐备（星兽曜对齐宿位注册表）
    a3 = anchor(11, "虚", "觉知", (0, 0, 0, 0))
    results.append(("T5 star/beast/yao alignment", a3["semantic"]["qinshou"] == "鼠"
                    and a3["semantic"]["yao"] == "日" and a3["spatial"]["juxing"] == "β Aqr"))

    print("=" * 48)
    all_ok = True
    for name, ok in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
        all_ok = all_ok and ok
    print("=" * 48)
    print("ALL_GREEN" if all_ok else "HAS_FAILURE")
    return all_ok


if __name__ == "__main__":
    raise SystemExit(0 if _self_test() else 1)
