# -*- coding: utf-8 -*-
"""Pattern Modes v0.1 — 五大转译模式的可计算化（封闭模式集 + 句式识别 + 迁移声明）

定位：模式层的公开算子化。语义转译基座 V1.0 模式层五大转译模式
（2026-11-27 用户确认复核，转正式）由三典试编码高频归纳而来，本算子把
五模式做成封闭集合：句式触发识别、迁移声明读取、未知输入 fail-closed，
全部纯标准库、可机验，为「自然语言句式 → 转译模式」的公开判定提供底座。

五模式（口径逐字取自基座，零临场造规则）：
  M1 敛算子     「不X／无X」句式＝标准敛算子，显态收敛归藏（基座未declare数值迁移）
  M2 对冲共存枢象 「X而不Y」＝对冲共存，经枢而立（基座未declare数值迁移）
  M3 显发自耗   「物壮则老」＝2→0 显发自耗律
  M4 溯源归藏   「先于X／万物之宗」＝0→2 溯源归藏模式
  M5 以敛得枢   「受国之垢／后其身」＝0→1 以敛得枢

识别优先级（具体先行）：M2 先于 M1——「X而不Y」内含「不Y」，基座以
句式结构区分两者（独立敛算子 vs 对冲共存）；M3/M4/M5 固定短语先于
M1 宽句式——如「物壮则老，谓之不道」内含「不道」，须归 M3 不归 M1。

纪律：迁移声明只收录基座显式给出的数值对（M3/M4/M5）；M1/M2 基座仅
定性描述，本算子不代为补数（返回 None 而非编造）。任一未知输入
fail-closed。

自测五组：
  T1  封闭集（恰 5 模式、id 连续、无多余键）
  T2  每模式至少一条正例命中；M2/M1 优先级（「为而不争」归 M2 不归 M1）
  T3  迁移声明逐字核对（M3=(2,0) M4=(0,2) M5=(0,1)；M1/M2 为 None）
  T4  fail-closed 抽样（不匹配句式返回 None；未知模式 id 拒绝）
  T5  非法输入全拒（非字符串、空串）
"""

import re

VERSION = "v0.1"

# 封闭模式集：id → 定义。除 MODES 外不设任何模式来源。
MODES = {
    "M1": {
        "name": "敛算子",
        "trigger": r"(?<!而)不[\u4e00-\u9fff]|无[\u4e00-\u9fff]",
        "effect": "显态收敛归藏",
        "transition": None,
    },
    "M2": {
        "name": "对冲共存枢象",
        "trigger": r"[\u4e00-\u9fff]而不[\u4e00-\u9fff]",
        "effect": "对冲共存，经枢而立",
        "transition": None,
    },
    "M3": {
        "name": "显发自耗",
        "trigger": r"物壮则老",
        "effect": "2→0 显发自耗律",
        "transition": (2, 0),
    },
    "M4": {
        "name": "溯源归藏",
        "trigger": r"先于[\u4e00-\u9fff]|万物之宗",
        "effect": "0→2 溯源归藏模式",
        "transition": (0, 2),
    },
    "M5": {
        "name": "以敛得枢",
        "trigger": r"受国之垢|后其身",
        "effect": "0→1 以敛得枢",
        "transition": (0, 1),
    },
}

# 识别顺序（具体先行）：M2 结构句式 → M3/M4/M5 固定短语 → M1 宽句式。
_MATCH_ORDER = ("M2", "M3", "M4", "M5", "M1")

_COMPILED = {mid: re.compile(m["trigger"]) for mid, m in MODES.items()}


def _check_mode_id(mode_id):
    if mode_id not in MODES:
        raise ValueError(f"未知模式 id: {mode_id!r}（封闭集仅 {sorted(MODES)}）")
    return mode_id


def match(text):
    """句式 → 模式 id。无命中或非法输入返回 None（fail-closed，不抛错）。"""
    if not isinstance(text, str) or not text:
        return None
    for mid in _MATCH_ORDER:
        if _COMPILED[mid].search(text):
            return mid
    return None


def transition(mode_id):
    """模式 id → 基座显式declare的数值迁移 (from, to)；未declare返回 None。"""
    _check_mode_id(mode_id)
    return MODES[mode_id]["transition"]


def describe(mode_id):
    """模式 id → 只读定义快照（name / trigger / effect / transition）。"""
    _check_mode_id(mode_id)
    m = MODES[mode_id]
    return {
        "id": mode_id,
        "name": m["name"],
        "trigger": m["trigger"],
        "effect": m["effect"],
        "transition": m["transition"],
    }


# ---------------------------------------------------------------------------
# 自测（T1–T5），python pattern_modes_v0.1.py 直接运行。
# ---------------------------------------------------------------------------

_POSITIVE = {
    "M1": ["不争", "无为", "无不为"],  # 「不X／无X」类（基座：道德经「不争」「无为」系列）
    "M2": ["为而不争", "为而不恃"],
    "M3": ["物壮则老", "物壮则老，谓之不道"],
    "M4": ["道冲，先于天地", "渊兮似万物之宗"],
    "M5": ["受国之垢，是谓社稷主", "后其身而身先"],
}


def _run_selftest():
    failures = []

    # T1 封闭集：恰 5 模式、id 连续、键固定
    expect_keys = {"name", "trigger", "effect", "transition"}
    ok = sorted(MODES) == ["M1", "M2", "M3", "M4", "M5"] and all(
        set(m) == expect_keys for m in MODES.values()
    )
    if not ok:
        failures.append("T1 封闭集不符")

    # T2 正例命中 + M2/M1 优先级
    for mid, samples in _POSITIVE.items():
        for s in samples:
            got = match(s)
            if got != mid:
                failures.append(f"T2 {s!r} 期望 {mid} 实得 {got}")
    if match("为而不争") != "M2":  # 内含「不争」，须归 M2 而非 M1
        failures.append("T2 优先级失效：为而不争未归 M2")

    # T3 迁移声明逐字核对
    expect_tr = {"M1": None, "M2": None, "M3": (2, 0), "M4": (0, 2), "M5": (0, 1)}
    for mid, tr in expect_tr.items():
        if transition(mid) != tr:
            failures.append(f"T3 {mid} 迁移 {transition(mid)!r} ≠ {tr!r}")

    # T4 fail-closed 抽样：不匹配句式返回 None
    for s in ["上善若水", "千里之行始于足下", "知人者智"]:
        if match(s) is not None:
            failures.append(f"T4 {s!r} 误判为 {match(s)!r}")

    # T5 非法输入全拒
    for bad in [None, 42, ["不争"], "", "  "]:
        if match(bad) is not None:
            failures.append(f"T5 非法输入 {bad!r} 未拒绝")
    for bad_id in ["M0", "M6", "m1", None]:
        try:
            transition(bad_id)
            failures.append(f"T5 未知模式 id {bad_id!r} 未拒绝")
        except ValueError:
            pass

    if failures:
        for f in failures:
            print("FAIL:", f)
        raise SystemExit(1)
    print(f"ALL_GREEN pattern_modes {VERSION}: T1-T5 passed, modes={sorted(MODES)}")


if __name__ == "__main__":
    _run_selftest()
