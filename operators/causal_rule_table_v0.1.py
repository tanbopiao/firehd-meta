# -*- coding: utf-8 -*-
"""Causal Rule Table v0.1 — 因果规则表（二十八宿相位→建议动作注册表）

定位：情境锚回答「此时此地在哪里」，本算子回答「此时此地宜做什么」——
按宿位给出相位与建议动作的查表原语。建议仅是建议：动作执行仍由调用方
既有闸门裁决，本表不直接触发任何执行。

规则四元组 R = (触发读数, 相位, 建议动作, 依据)，v0.1 粒度＝按宿 28 条：
  相位映射：直接取符号编码表 xiang 字段（四象即四季宫，古典通说，
  非天文断言、非历史断言）——
    东方青龙 → 生；南方朱雀 → 长；西方白虎 → 收；北方玄武 → 藏。
  注意：宿序 0–27 与季节轮转不同构，季节相位由四象归属决定，
  钟面刻度不等于季节指针。

封闭动作集（4 个，双名并存，越界即拒绝）：
    生 → 耕（工程名：启动）
    长 → 耘（工程名：推进）
    收 → 收（工程名：收敛）
    藏 → 藏（工程名：归档）
  动作集扩展属注册表改写，不在表内临场新增。

因果单向性：相位转移序固定 生→长→收→藏→生，沿序单向不倒序；
时序可循环但因果不倒放；同相位宿位之间无因果边（并列非因果链）。

纪律：无规则即拒绝（fail-closed），零临场造规则；换表不换值——
相位/动作映射随编码表更新，情境锚与坐标语义不变。

自测五组：
  T1  覆盖性＋依据可溯（28 宿全覆盖，相位与表 xiang 字段一致，动作在封闭集）
  T2  相位转移单向性（沿序放行、逆边拒绝、同相位无因果边）
  T3  动作封闭（越界动作在装载与查询两层均被拒绝）
  T4  与定位原语衔接（情境锚 → 查表 → 规则四元组）
  T5  fail-closed（未知宿位拒绝并留痕）
"""

import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = "v0.1"
TABLE_FILE = "symbol_table_28_mansions_v0.2.json"

# 相位映射：四象 → 相位（依据＝编码表 xiang 字段，四象即四季宫，古典通说）
XIANG_TO_PHASE = {
    "东方青龙": "生",
    "南方朱雀": "长",
    "西方白虎": "收",
    "北方玄武": "藏",
}

# 封闭动作集：相位 → (古典名, 工程名)。_CANON 为封闭基准，ACTIONS 与其
# 逐项一致才可装载——动作集扩展属注册表改写，表内不可临场新增。
_CANON = {
    "生": ("耕", "启动"),
    "长": ("耘", "推进"),
    "收": ("收", "收敛"),
    "藏": ("藏", "归档"),
}
ACTIONS = dict(_CANON)

# 相位转移序：单向环 生→长→收→藏→生
PHASE_ORDER = ["生", "长", "收", "藏"]

_BASIS = "四象即四季宫（古典通说，非天文断言）；相位取自符号编码表 xiang 字段"


def _load_rules():
    """从编码表装载 28 条规则。换表不换值：映射随表更新。

    任一宿位 xiang 字段越出相位映射，或动作集偏离封闭基准，装载即失败
    （fail-closed），不带病服务。
    """
    if ACTIONS != _CANON:
        raise ValueError("规则装载拒绝: 动作集偏离封闭基准（4 相位 4 动作，扩展走注册表改写）")
    with open(os.path.join(HERE, TABLE_FILE), encoding="utf-8") as f:
        table = json.load(f)
    rules = {}
    for m in table["mansions"]:
        xiang = m["xiang"]
        if xiang not in XIANG_TO_PHASE:
            raise ValueError(f"规则装载拒绝: 宿位 {m['id']!r} 四象 {xiang!r} 不在相位映射内")
        phase = XIANG_TO_PHASE[xiang]
        if phase not in ACTIONS:
            raise ValueError(f"规则装载拒绝: 相位 {phase!r} 不在封闭动作集内")
        classical, engineering = ACTIONS[phase]
        rules[m["id"]] = {
            "mansion": m["id"],
            "phase": phase,
            "action_classical": classical,
            "action_engineering": engineering,
            "basis": _BASIS,
        }
    if len(rules) != 28:
        raise ValueError(f"规则装载拒绝: 覆盖 {len(rules)} 宿，v0.1 口径须 28 宿全覆盖")
    return rules


RULES = _load_rules()


def query(mansion_id, stamp=None):
    """宿ID → 规则四元组（含留痕）。未知宿位拒绝（fail-closed）。

    stamp 为调用方提供的留痕标记（如读数序号）；本表不留墙钟时间，
    保持查表结果可复算。
    """
    if mansion_id not in RULES:
        raise ValueError(f"无规则宿位: {mansion_id!r}（v0.1 按宿 28 条，拒绝并留痕）")
    r = RULES[mansion_id]
    return {
        "version": VERSION,
        "reading": mansion_id,
        "phase": r["phase"],
        "action": {"classical": r["action_classical"], "engineering": r["action_engineering"]},
        "basis": r["basis"],
        "advisory_only": True,
        "trace": {"reading": mansion_id, "phase": r["phase"],
                  "basis": r["basis"], "stamp": stamp},
    }


def query_from_anchor(anchor, stamp=None):
    """情境锚 → 规则四元组。取锚的空间轴宿位查表。"""
    mansion = anchor.get("spatial", {}).get("mansion")
    return query(mansion, stamp=stamp)


def transition(from_phase, to_phase):
    """相位转移校验：仅沿 生→长→收→藏→生 单向环放行。

    逆边拒绝（因果不倒放）；同相位无因果边（并列非因果链），同样拒绝。
    """
    if from_phase not in PHASE_ORDER or to_phase not in PHASE_ORDER:
        raise ValueError(f"未知相位: {from_phase!r} → {to_phase!r}（合法相位 {PHASE_ORDER}）")
    if from_phase == to_phase:
        raise ValueError(f"同相位 {from_phase!r} 并列，无因果边（拒绝）")
    nxt = PHASE_ORDER[(PHASE_ORDER.index(from_phase) + 1) % 4]
    if to_phase != nxt:
        raise ValueError(f"因果不倒放: {from_phase!r}→{to_phase!r} 逆序（合法转移仅 {from_phase!r}→{nxt!r}）")
    return True


# ---------------- 自测 ----------------

def _self_test():
    results = []

    # T1 覆盖性＋依据可溯
    ok = len(RULES) == 28
    for m in RULES.values():
        ok = ok and m["phase"] in ACTIONS and m["basis"] == _BASIS
    results.append(("T1 覆盖性＋依据可溯（28 宿，相位/动作在册）", ok))

    # T2 相位转移单向性
    ok = True
    for i, p in enumerate(PHASE_ORDER):
        ok = ok and transition(p, PHASE_ORDER[(i + 1) % 4])
    for from_p, to_p in [("生", "收"), ("长", "生"), ("收", "长"), ("藏", "长"), ("生", "生")]:
        try:
            transition(from_p, to_p)
            ok = False
        except ValueError:
            pass
    results.append(("T2 相位转移单向性（沿序放行、逆边/同相拒绝）", ok))

    # T3 动作封闭：越界动作在装载层被拒（模拟换表注入非法动作）
    ok = True
    saved = dict(ACTIONS)
    try:
        ACTIONS["生"] = ("耕", "越界动作")
        try:
            _load_rules()
            ok = False  # 未拒绝即失败
        except ValueError:
            pass
    finally:
        ACTIONS.clear()
        ACTIONS.update(saved)
    results.append(("T3 动作封闭（越界动作装载即拒绝）", ok))

    # T4 与定位原语衔接
    ok = True
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "situation_anchor_crt", os.path.join(HERE, "situation_anchor_v0.1.py"))
    sa = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sa)
    a = sa.anchor(0, "角", "元道总根", (0, 0, 0, 0))
    r = query_from_anchor(a, stamp="T4")
    ok = r["phase"] == "生" and r["action"]["classical"] == "耕" \
        and r["action"]["engineering"] == "启动" and r["trace"]["stamp"] == "T4"
    results.append(("T4 与定位原语衔接（情境锚→查表→四元组）", ok))

    # T5 fail-closed
    ok = True
    for bad in ["未名宿", "", None, 28]:
        try:
            query(bad)
            ok = False
        except ValueError:
            pass
    results.append(("T5 fail-closed（未知宿位拒绝并留痕）", ok))

    return results


if __name__ == "__main__":
    all_green = True
    for name, ok in _self_test():
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
        all_green = all_green and ok
    print("ALL_GREEN" if all_green else "HAS_FAILURE")
    raise SystemExit(0 if all_green else 1)
