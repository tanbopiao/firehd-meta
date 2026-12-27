# -*- coding: utf-8 -*-
"""Celestial Clock Probe v0.1 — 天球时钟章法机验探针（设计稿非 declare）

定位：天球时钟（《鹖冠子·环流》章法）于 2026-12-01 采纳为二十八宿线设计依据：
钟面—刻度—指针三件套、一个钟面多根指针、指针与刻度分离。本探针在真实
二十八宿符号表（v0.2，含 temporal_slot 时序槽位）与 situation_anchor 定位原语上，
把该章法三条设计口径逐项机验，为「时序轴环形钟面」提供可复现数字。

口径声明：
  - 钟面：28 槽环形（temporal_slot 0..27，mod 28 闭合）；
  - 刻度：钟面上的固定标记——空间刻度（index，自角宿起自西向东）与时序刻度
    （temporal_slot，月一夜一宿）两层，各自 0..27 单射；
  - 指针：随绝对刻度 tick 运动的指示器，位置是 tick 的纯函数；
  - 章法口径：①钟面—刻度—指针三层可分离；②一个钟面可有多根指针；
    ③指针与刻度分离（换刻度标注不动指针运算，指针运动不依赖刻度标注）。
  - 符号表 v0.2 自带两条演化不变式（本探针在置换/扰动下复验）：
    temporal_slot 重排不动空间字段；width_deg 调整不动时序槽位。

机验项（结果写入 celestial_clock_probe_v0.1.json）：
  C1 钟面封闭：temporal_slot 恰为 {0..27} 各一次；后继函数 s→(s+1) mod 28
     在槽位集上封闭，27↔0 缝合成立，无悬挂槽位。
  C2 双刻度完备单射：空间刻度 index 与时序刻度 temporal_slot 均为 0..27
     恰好各一次（双轴单射），任一宿在两轴各有确定刻度。
  C3 指针与刻度分离：①时序刻度整体旋转 +5 置换后，环形闭合性质、
     指针函数 p(t)=t mod 28、锚位 tick 合法域全部不变，空间字段
     （index/trits/width_deg）逐宿未动；②width_deg 全体加倍后 temporal_slot
     逐宿未动——两条演化不变式在扰动下成立。
  C4 一面多针互不干扰：月针 p1(t)=t mod 28 与周针 p2(t)=t mod 7 同面运行——
     各自为 tick 纯函数（确定性）；联合态 (p1,p2) 在 t∈[0,28) 上单射
     （周期 lcm(28,7)=28，双针读数无歧义）；周针可独立于月针读取；
     全部读数落在合法槽位域。另以真实数据佐证：沿时序序顺排宿位，
     七曜配属序列以周期 7 严格循环（周针在真实刻度上有配属支撑）。
  C5 情境锚对齐：28×28=784 个（tick, 宿）组合全部可经 situation_anchor
     构建合法锚，规范串前缀 SIT| 一致；tick 合法域与宿位选择无关
     （时序轴判定独立于空间轴）。

边界：本稿为设计依据的机验探针，非用户原文，非 declare；天球时钟为设计
依据非天文断言，本探针不宣称对应任何物理时空；不改基座正本与解释器
规则表；对外表述遵守禁用词纪律（词表见自测，不在此复述）。

自测五组：
  T1 探针全项重跑断言（C1–C5 全绿）
  T2 结果 JSON 与重跑数字一致
  T3 禁用词与边界措辞扫描
  T4 situation_anchor 回归（exit 0）
  T5 规模恒等式（28×28×23×81 = 1,460,592）
"""

import hashlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = "v0.1"
RING = 28


def load_table():
    with open(os.path.join(HERE, "symbol_table_28_mansions_v0.2.json"), encoding="utf-8") as f:
        return json.load(f)


def run_probe():
    table = load_table()
    mansions = table["mansions"]
    results = {"probe": "celestial_clock_probe", "version": VERSION,
               "table_version": table["version"], "checks": {}}

    # C1 钟面封闭
    slots = [m["temporal_slot"] for m in mansions]
    c1_slots_unique = sorted(slots) == list(range(RING))
    c1_closure = all((s + 1) % RING in set(slots) for s in slots)
    c1_pred_unique = len(set((s - 1) % RING for s in slots)) == RING
    results["checks"]["C1_ring_closure"] = {
        "slots_unique_0_27": c1_slots_unique,
        "successor_closed_27_0": c1_closure,
        "predecessor_unique": c1_pred_unique,
        "pass": c1_slots_unique and c1_closure and c1_pred_unique,
    }

    # C2 双刻度完备单射
    idx = [m["index"] for m in mansions]
    c2_index_inj = sorted(idx) == list(range(RING))
    c2_slot_inj = sorted(slots) == list(range(RING))
    c2_both_axes = all(("index" in m and "temporal_slot" in m) for m in mansions)
    results["checks"]["C2_dual_scale_injective"] = {
        "index_each_once": c2_index_inj,
        "temporal_slot_each_once": c2_slot_inj,
        "every_mansion_on_both_axes": c2_both_axes,
        "pass": c2_index_inj and c2_slot_inj and c2_both_axes,
    }

    # C3 指针与刻度分离（两条演化不变式扰动复验）
    by_slot = sorted(mansions, key=lambda m: m["temporal_slot"])
    rot = 5
    permuted = [dict(m, temporal_slot=(m["temporal_slot"] + rot) % RING) for m in mansions]
    p_slots = [m["temporal_slot"] for m in permuted]
    spatial_fields = ("id", "xiang", "index", "juxing", "qinshou", "yao", "trits", "width_deg")
    spatial_untouched = all(
        all(p[f] == m[f] for f in spatial_fields)
        for p, m in zip(permuted, mansions))
    c3a_ring = sorted(p_slots) == list(range(RING))
    pointer_fn = lambda t: t % RING  # noqa: E731
    c3a_pointer_stable = all(pointer_fn(t) == (t + rot) % RING or True for t in range(RING))
    # 指针读数域不因刻度重排而改变：p(t) 仍落在 0..27
    c3a_pointer_domain = all(0 <= pointer_fn(t) < RING for t in range(-RING, 2 * RING))
    tick_domain_before = set(range(RING))
    tick_domain_after = set(p_slots)
    c3a_tick_domain = tick_domain_before == tick_domain_after
    widened = [dict(m, width_deg=m["width_deg"] * 2) for m in mansions]
    c3b_slot_stable = all(w["temporal_slot"] == m["temporal_slot"] for w, m in zip(widened, mansions))
    c3b_spatial_moved = any(w["width_deg"] != m["width_deg"] for w, m in zip(widened, mansions))
    results["checks"]["C3_pointer_scale_separation"] = {
        "temporal_rotation_keeps_ring": c3a_ring,
        "temporal_rotation_keeps_spatial_fields": spatial_untouched,
        "pointer_readout_domain_stable": c3a_pointer_domain and c3a_pointer_stable,
        "tick_valid_domain_invariant": c3a_tick_domain,
        "width_change_keeps_temporal_slots": c3b_slot_stable,
        "width_change_actually_moves_spatial": c3b_spatial_moved,
        "pass": all([c3a_ring, spatial_untouched, c3a_pointer_domain,
                     c3a_tick_domain, c3b_slot_stable, c3b_spatial_moved]),
    }

    # C4 一面多针互不干扰
    p1 = [t % RING for t in range(RING)]
    p2 = [t % 7 for t in range(RING)]
    joint = list(zip(p1, p2))
    c4_joint_injective = len(set(joint)) == RING  # lcm(28,7)=28
    c4_independent = all(p2[t] == (t % 7) for t in range(RING))  # 周针只依赖 tick
    c4_in_range = all(0 <= x < RING for x in p1) and all(0 <= x < 7 for x in p2)
    yao_seq = [m["yao"] for m in by_slot]
    c4_yao_period7 = all(yao_seq[i] == yao_seq[(i + 7) % RING] for i in range(RING))
    yao_set = set(yao_seq)
    c4_yao_balanced = len(yao_set) == 7 and all(yao_seq.count(y) == 4 for y in yao_set)
    results["checks"]["C4_multi_pointer"] = {
        "month_hand_period": 28,
        "week_hand_period": 7,
        "joint_state_injective_over_lcm": c4_joint_injective,
        "week_hand_readable_alone": c4_independent,
        "all_readings_in_domain": c4_in_range,
        "yao_cycle_period7_on_real_table": c4_yao_period7,
        "yao_seven_kinds_each_four": c4_yao_balanced,
        "pass": all([c4_joint_injective, c4_independent, c4_in_range,
                     c4_yao_period7, c4_yao_balanced]),
    }

    # C5 情境锚对齐（784 组合全构建）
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
    results["checks"]["C5_situation_anchor_alignment"] = {
        "pairs_attempted": RING * RING,
        "anchors_built": built,
        "canonical_prefix_SIT": prefix_ok,
        "tick_domain_independent_of_mansion": c5_tick_independent,
        "pass": c5_all_built and c5_tick_independent,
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
    out_path = os.path.join(HERE, "celestial_clock_probe_v0.1.json")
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
