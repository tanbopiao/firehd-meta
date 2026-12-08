# -*- coding: utf-8 -*-
"""差分坐标编解码器 v0.2（二十八宿工程化映射·第二步升级）

v0.2 增量（依据：2026-12-01 用户指正「星宿应该是时序+空间坐标」）：
- 宿ID 升级为时空一体标识：一套 ID，两个投影——
    时序投影：宿序 index 即 28 槽环形周期的槽位（月一夜一宿，宿＝月的驿站/日历格）；
    空间投影：宿界分区＋宿内偏移（距星锚定，绝对经度占位换算）。
- 两轴可独立演化：宿序重排（时序轴）不动空间边界；宿界调整（空间轴）不动时序槽位。
  坐标串（宿ID＋偏移＋表版本）在两轴各自演化下均保持不变——换表不换值的时空版。

自测五组：
  T1  28 宿双投影解码一致（时序槽位＋空间偏移）
  T2  换表不换值·空间轴（宿界宽度调整，坐标串与时序槽位均不变）
  T3  换表不换值·时序轴（宿序重排，坐标串与空间绝对值不变，时序槽位按新表）
  T4  往返恒等 28/28
  T5  非法输入拒绝（fail-closed）
"""

import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
TABLE_V01 = os.path.join(HERE, "symbol_table_28_mansions_v0.1.json")
CYCLE = 28  # 月行周期槽位：一夜一宿


def load_table(path=TABLE_V01, version=None):
    with open(path, encoding="utf-8") as f:
        table = json.load(f)
    if version and table["version"] != version:
        raise ValueError(f"table version mismatch: {table['version']} != {version}")
    return table


def _mansions(table):
    return {x["id"]: x for x in table["mansions"]}


def encode(mansion_id, offset_deg, table):
    """编码为规范差分坐标串：xiu|<表版本>|<宿ID>|<偏移度>"""
    m = _mansions(table).get(mansion_id)
    if m is None:
        raise ValueError(f"unknown mansion: {mansion_id!r}")
    if not (0.0 <= offset_deg <= m["width_deg"]):
        raise ValueError(f"offset out of range for {mansion_id}: {offset_deg}")
    return f"xiu|{table['version']}|{mansion_id}|{offset_deg:+.2f}"


def decode_dual(code_str, table):
    """解码为时空双投影。返回 dict：
       时序：{槽位, 周期, 读数}；空间：{宿ID, 偏移, 绝对经度占位}。表版本不匹配即拒绝。"""
    parts = code_str.split("|")
    if len(parts) != 4 or parts[0] != "xiu":
        raise ValueError(f"not a xiu coordinate: {code_str!r}")
    version, mansion_id, off_s = parts[1], parts[2], parts[3]
    if version != table["version"]:
        raise ValueError(f"table version mismatch: coord={version}, table={table['version']}")
    mansions = _mansions(table)
    if mansion_id not in mansions:
        raise ValueError(f"unknown mansion: {mansion_id!r}")
    m = mansions[mansion_id]
    offset = float(off_s)
    if not (0.0 <= offset <= m["width_deg"]):
        raise ValueError(f"offset out of range for {mansion_id}: {offset}")
    absolute = sum(x["width_deg"] for x in table["mansions"] if x["index"] < m["index"]) + offset
    slot = m.get("temporal_slot", m["index"])
    return {
        "时序": {"槽位": slot, "周期": CYCLE, "读数": f"第{slot + 1}宿/28"},
        "空间": {"宿ID": mansion_id, "偏移": offset, "绝对经度占位": round(absolute, 4)},
    }


def _self_test():
    table = load_table()
    results = []

    # T1 双投影解码一致
    ok1 = True
    for x in table["mansions"]:
        code = encode(x["id"], x["width_deg"] / 2, table)
        d = decode_dual(code, table)
        if d["时序"]["槽位"] != x["index"] or d["空间"]["宿ID"] != x["id"]:
            ok1 = False
    results.append(("T1 双投影解码一致 28/28", ok1))

    # T2 空间轴演化：v0.2 改井宿宽度 → 坐标串宿ID+偏移不变、时序槽位不变
    table_v2 = json.loads(json.dumps(table))
    table_v2["version"] = "v0.2"
    for x in table_v2["mansions"]:
        if x["id"] == "井":
            x["width_deg"] = 20.0
    c1 = encode("鬼", 0.5, table)
    c2 = encode("鬼", 0.5, table_v2)
    d1, d2 = decode_dual(c1, table), decode_dual(c2, table_v2)
    ok2 = (c1.split("|")[2] == c2.split("|")[2]
           and d1["时序"]["槽位"] == d2["时序"]["槽位"]
           and d1["空间"]["绝对经度占位"] != d2["空间"]["绝对经度占位"])
    results.append(("T2 空间轴演化：坐标值与时序槽位不变，绝对值随表", ok2))

    # T3 时序轴演化：v0.3 仅重排 temporal_slot（角↔轸互换时序槽位）→ 坐标串不变、空间绝对值不变、时序读数按新表
    table_v3 = json.loads(json.dumps(table))
    table_v3["version"] = "v0.3"
    for x in table_v3["mansions"]:
        x.setdefault("temporal_slot", x["index"])
    slot_of = {x["id"]: x["temporal_slot"] for x in table_v3["mansions"]}
    for x in table_v3["mansions"]:
        if x["id"] == "角":
            x["temporal_slot"] = slot_of["轸"]
        elif x["id"] == "轸":
            x["temporal_slot"] = slot_of["角"]
    c3a, c3b = encode("角", 1.0, table), encode("角", 1.0, table_v3)
    d3a, d3b = decode_dual(c3a, table), decode_dual(c3b, table_v3)
    ok3 = (c3a.split("|")[2:] == c3b.split("|")[2:]
           and d3a["空间"]["绝对经度占位"] == d3b["空间"]["绝对经度占位"]
           and d3a["时序"]["槽位"] != d3b["时序"]["槽位"])
    results.append(("T3 时序轴演化：坐标值与空间绝对值不变，时序槽位按新表", ok3))

    # T4 往返恒等
    ok4 = True
    for x in table["mansions"]:
        code = encode(x["id"], x["width_deg"] / 2, table)
        d = decode_dual(code, table)
        code2 = encode(d["空间"]["宿ID"], d["空间"]["偏移"], table)
        if code2 != code:
            ok4 = False
    results.append(("T4 往返恒等 28/28", ok4))

    # T5 fail-closed
    rejected = 0
    for bad in [("不存在宿", 1.0), ("角", 99.0)]:
        try:
            encode(bad[0], bad[1], table)
        except ValueError:
            rejected += 1
    for bad_code in ["xiu|v9.9|角|1.00", "xiu|v0.1|猫|1.00"]:
        try:
            decode_dual(bad_code, table)
        except ValueError:
            rejected += 1
    results.append(("T5 非法输入拒绝 4/4", rejected == 4))

    print("=" * 44)
    all_ok = True
    for name, ok in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
        all_ok = all_ok and ok
    print("=" * 44)
    print("ALL_GREEN" if all_ok else "HAS_FAILURE")
    return all_ok


if __name__ == "__main__":
    raise SystemExit(0 if _self_test() else 1)
