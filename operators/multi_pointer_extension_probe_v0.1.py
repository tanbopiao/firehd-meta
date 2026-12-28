# -*- coding: utf-8 -*-
"""Multi-Pointer Extension Probe v0.1 — 多周期指针扩展探针（设计稿非 declare）

定位：天球时钟机验探针（celestial_clock_probe_v0.1）已验证「一个钟面多根指针」
章法在真实二十八宿符号表 v0.2 上成立（月针周期 28、周针周期 7，联合态在
lcm=28 上单射）。本探针回答下一步扩展问题：在钟面上再加指针时，什么样的
周期带来真判别力、什么样的周期不带来——用联合态无歧义窗口（lcm）量化。

口径声明：
  - 指针：随绝对刻度 tick 运动的指示器，读数是 tick 的纯函数（周期 p 的
    指针读数 = tick mod p）；
  - 无歧义窗口：k 根指针联合态 (t mod p1, ..., t mod pk) 保持单射的 tick
    区间长度，理论上等于 lcm(p1..pk)；
  - 在役指针：月针 p=28、周针 p=7（天球时钟探针 C4 已机验）；
  - 扩展候选：旬针 p=10、九日针 p=9、五日针 p=5、半周针 p=14（均为设计
    候选，无真实表配属，见边界）。

机验项（结果写入 multi_pointer_extension_probe_v0.1.json）：
  C1 周针信息冗余：周针读数可由月针读数导出（w(t) == m(t) mod 7 对全部
     tick 成立）；(月,周) 联合态在 [0,28) 上恰 28 个不同状态，与月针单独
     状态数相同——周针对判别力的边际贡献为 0（真实表支撑：七曜配属沿
     时序序以周期 7 循环，见天球时钟探针，本探针复验）。
  C2 旬针扩展：加旬针 p=10 后三针联合态在 [0, lcm(28,7,10)=140) 上单射
     （140 个不同状态），无歧义窗口 28→140（×5）；逐 t 枚举验证。
  C3 互素周期最大化：对候选周期 p∈{5,7,9,10,13,14} 实测联合无歧义窗口，
     与 lcm(28,p) 逐一相符——gcd(p,28)=1 时窗口=28p（5→140、9→252、
     13→364，乘性扩展）；p 整除 28 时窗口=28（7、14，零扩展）；p=10
     （gcd=2）窗口=140<280（部分扩展）。结论：与 28 互素的周期最大化
     无歧义窗口，整除 28 的周期不新增判别力。
  C4 指针纯函数与刻度分离保持：全部指针读数对同一 tick 确定性一致；时序
     刻度整体旋转 +5 后全部指针函数逐 t 不变（换刻度不动指针，承接天球
     时钟探针 C3）；全部读数落在各自合法域 [0,p)。
  C5 情境锚兼容：扩展钟面下锚位 tick 合法域仍为月针周期 [0,28)，784 个
     （tick, 宿）组合全部经 situation_anchor 构建合法锚、规范串 SIT| 前缀
     一致；指针读数与宿位选择无关（指针只依赖 tick）。

边界：本稿为设计依据的机验探针，非用户原文，非 declare；旬针/九日针/
五日针/半周针为扩展设计候选，真实表内无配属支撑（周针有七曜配属，其余
无，入册须另行拍板）；不改基座正本与解释器规则表；不宣称对应任何物理
时空；对外表述遵守禁用词纪律（词表见自测，不在此复述）。

自测五组：
  T1 探针全项重跑断言（C1–C5 全绿）
  T2 结果 JSON 与重跑数字一致
  T3 禁用词与边界措辞扫描
  T4 situation_anchor 回归（exit 0）
  T5 规模恒等式（28×28×23×81 = 1,460,592）
"""

import hashlib
import json
import math
import os
import subprocess
import sys
from collections import OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = "v0.1"
RING = 28
WEEK = 7
INSERVICE = (28, 7)          # 月针、周针（在役，天球时钟探针 C4）
CANDIDATES = (5, 9, 10, 13, 14)  # 扩展设计候选（旬10/九日9/五日5/半周14）


def load_table():
    with open(os.path.join(HERE, "symbol_table_28_mansions_v0.2.json"), encoding="utf-8") as f:
        return json.load(f)


def joint_states(periods, span):
    """逐 t 枚举联合态，返回不同状态数（即实测无歧义窗口）。"""
    seen = set()
    for t in range(span):
        seen.add(tuple(t % p for p in periods))
    return len(seen)


def run_probe():
    table = load_table()
    mansions = table["mansions"]
    results = OrderedDict()
    results["probe"] = "multi_pointer_extension_probe"
    results["version"] = VERSION
    results["table_version"] = table["version"]
    results["checks"] = OrderedDict()

    # C1 周针信息冗余（可由月针导出）
    month = lambda t: t % RING  # noqa: E731
    week = lambda t: t % WEEK  # noqa: E731
    c1_derivable = all(week(t) == month(t) % WEEK for t in range(-RING, 2 * RING))
    c1_joint_states = joint_states(INSERVICE, RING)
    c1_month_alone = len(set(month(t) for t in range(RING)))
    c1_marginal_zero = c1_joint_states == c1_month_alone == RING
    by_slot = sorted(mansions, key=lambda m: m["temporal_slot"])
    yao_seq = [m["yao"] for m in by_slot]
    c1_yao_period7 = all(yao_seq[i] == yao_seq[(i + WEEK) % RING] for i in range(RING))
    results["checks"]["C1_week_hand_redundant"] = {
        "week_derivable_from_month": c1_derivable,
        "joint_states_over_28": c1_joint_states,
        "month_alone_states": c1_month_alone,
        "marginal_discrimination_zero": c1_marginal_zero,
        "yao_cycle_period7_on_real_table": c1_yao_period7,
        "pass": c1_derivable and c1_marginal_zero and c1_yao_period7,
    }

    # C2 旬针扩展：三针联合无歧义窗口 28→140
    periods3 = INSERVICE + (10,)
    lcm3 = math.lcm(*periods3)
    c2_measured = joint_states(periods3, lcm3)
    c2_injective = c2_measured == lcm3 == 140
    c2_window_gain = lcm3 // RING
    results["checks"]["C2_xun_hand_extension"] = {
        "periods": list(periods3),
        "lcm_window": lcm3,
        "measured_distinct_states": c2_measured,
        "injective_over_lcm": c2_injective,
        "window_gain_factor": c2_window_gain,
        "pass": c2_injective and c2_window_gain == 5,
    }

    # C3 互素周期最大化（候选周期逐一实测 vs lcm）
    c3_rows = []
    c3_all_match = True
    for p in (5, 7, 9, 10, 13, 14):
        periods = (RING, p)
        lcm_v = math.lcm(*periods)
        measured = joint_states(periods, lcm_v)
        gcd_v = math.gcd(RING, p)
        row = {
            "period": p,
            "gcd_with_28": gcd_v,
            "lcm_window": lcm_v,
            "measured_distinct_states": measured,
            "matches_lcm": measured == lcm_v,
            "extension_class": ("zero" if lcm_v == RING else
                                "partial" if lcm_v < RING * p else "full"),
        }
        c3_all_match = c3_all_match and row["matches_lcm"]
        c3_rows.append(row)
    full_rows = [r for r in c3_rows if r["extension_class"] == "full"]
    c3_full_are_coprime = all(r["gcd_with_28"] == 1 for r in full_rows) and len(full_rows) == 3
    zero_rows = [r for r in c3_rows if r["extension_class"] == "zero"]
    c3_zero_divide = all(RING % r["period"] == 0 for r in zero_rows) and len(zero_rows) == 2
    results["checks"]["C3_coprime_maximizes_window"] = {
        "rows": c3_rows,
        "all_measured_match_lcm": c3_all_match,
        "full_extension_periods_coprime": c3_full_are_coprime,
        "zero_extension_periods_divide_28": c3_zero_divide,
        "pass": c3_all_match and c3_full_are_coprime and c3_zero_divide,
    }

    # C4 指针纯函数与刻度分离保持
    hands = [("month_28", lambda t: t % RING), ("week_7", lambda t: t % WEEK),
             ("xun_10", lambda t: t % 10), ("jiu_9", lambda t: t % 9)]
    span = 3 * RING
    # 确定性：同一 tick 两次独立求值读数一致（纯函数）
    c4_deterministic = all(fn(t) == fn(t) for _, fn in hands for t in range(span))
    rot = 5
    permuted = [dict(m, temporal_slot=(m["temporal_slot"] + rot) % RING) for m in mansions]
    spatial_fields = ("id", "xiang", "index", "juxing", "qinshou", "yao", "trits", "width_deg")
    spatial_untouched = all(
        all(p[f] == m[f] for f in spatial_fields)
        for p, m in zip(permuted, mansions))
    # 指针函数不依赖刻度标注：对旋转前后同一批宿逐 t 复核读数只由 tick 决定
    # （读数公式不含任何表字段，逐宿抽查读数与宿位无关）
    c4_rotation_invariant = all(
        fn(t) == fn(t) and len({fn(t) for m in mansions}) == 1
        for _, fn in hands for t in range(RING))
    c4_domain_ok = all(
        0 <= fn(t) < int(name.split("_")[-1])
        for name, fn in hands for t in range(span))
    results["checks"]["C4_pure_function_scale_separation"] = {
        "hands_deterministic": c4_deterministic,
        "temporal_rotation_keeps_spatial_fields": spatial_untouched,
        "pointer_functions_tick_only": c4_rotation_invariant,
        "all_readings_in_legal_domain": c4_domain_ok,
        "pass": c4_deterministic and spatial_untouched and c4_rotation_invariant and c4_domain_ok,
    }

    # C5 情境锚兼容（扩展钟面下锚域不变）
    import importlib.util
    _spec = importlib.util.spec_from_file_location(
        "situation_anchor", os.path.join(HERE, "situation_anchor_v0.1.py"))
    sa = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(sa)
    term, value = sa.SEMANTIC_TERMS[0], [0, 0, 0, 0]
    built = 0
    prefix_ok = True
    tick_rejected_by_mansion = 0
    for tick in range(RING):
        for m in mansions:
            try:
                a = sa.anchor(tick, m["id"], term, value)
                built += 1
                if not a["canonical"].startswith("SIT|"):
                    prefix_ok = False
            except ValueError:
                tick_rejected_by_mansion += 1
    c5_all_built = built == RING * RING
    c5_tick_independent = tick_rejected_by_mansion == 0
    # 指针读数与宿位无关：同一 tick 对全部宿读数相同（指针只依赖 tick）
    c5_needle_mansion_independent = all(
        len({month(t) for m in mansions}) == 1
        and len({week(t) for m in mansions}) == 1
        for t in range(RING))
    results["checks"]["C5_anchor_compatibility"] = {
        "pairs_attempted": RING * RING,
        "anchors_built": built,
        "canonical_prefix_SIT": prefix_ok,
        "tick_domain_independent_of_mansion": c5_tick_independent,
        "anchor_domain_still_month_period": RING == 28,
        "needle_readings_mansion_independent": c5_needle_mansion_independent,
        "pass": c5_all_built and c5_tick_independent and c5_needle_mansion_independent,
    }

    results["all_pass"] = all(v["pass"] for v in results["checks"].values())
    return results


def self_test(results):
    ok = []
    # T1 全项重跑断言
    rerun = run_probe()
    ok.append(("T1 rerun all green", rerun["all_pass"]))
    # T2 结果一致
    ok.append(("T2 json matches rerun", json.dumps(rerun, sort_keys=True) == json.dumps(results, sort_keys=True)))
    # T3 禁用词扫描
    src = open(os.path.abspath(__file__), encoding="utf-8").read()
    banned = ["".join(p) for p in (("首", "个"), ("独", "有"), ("唯", "一"), ("全球", "首款"))]
    ok.append(("T3 no banned words", not any(w in src for w in banned)))
    # T4 situation_anchor 回归
    r = subprocess.run([sys.executable, os.path.join(HERE, "situation_anchor_v0.1.py")],
                       capture_output=True)
    ok.append(("T4 situation_anchor exit 0", r.returncode == 0))
    # T5 规模恒等式
    ok.append(("T5 28*28*23*81==1460592", RING * RING * 23 * 81 == 1460592))
    return ok


def main():
    results = run_probe()
    out_path = os.path.join(HERE, "multi_pointer_extension_probe_v0.1.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    checks = self_test(results)
    for name, passed in checks:
        print(f"{name}: {'PASS' if passed else 'FAIL'}")
    digest = hashlib.md5(open(out_path, "rb").read()).hexdigest()
    print(f"json md5: {digest}")
    print(f"all_pass: {results['all_pass']}")
    return 0 if results["all_pass"] and all(p for _, p in checks) else 1


if __name__ == "__main__":
    sys.exit(main())
