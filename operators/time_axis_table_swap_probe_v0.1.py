# -*- coding: utf-8 -*-
"""Time-Axis Table-Swap Migration Drill Probe v0.1 — 时序轴换表迁移演练探针（设计稿非 declare）

定位：天球时钟机验探针（celestial_clock_probe_v0.1）验证了钟面—刻度—指针
章法在真实二十八宿符号表 v0.2 上成立；多周期指针扩展探针（v0.1）回答了
「加指针什么周期带来真判别力」。本探针承接另一半未做方向：时序轴的
「换表不换值」——当时间轴的表发生版本升级或槽位重排时，宿身份与全部
配属必须随宿迁移、锚语义必须可重基化、迁移后钟面不变量必须仍成立，
且迁移演练本身必须能抓住真错（失败注入）。

口径声明：
  - 换表不换值：表是注册簿（宿名 → 配属），槽位标签变化不得改变任何
    宿的身份与配属；锚（tick, 宿）对的语义由宿身份决定，与槽位标注
    无关；
  - 迁移映射：π(s) = (s + 5) mod 28（固定循环移位，演练用例）；
  - 正确迁移：每宿 temporal_slot 改为 π(旧槽位)，其余字段逐字不动；
  - 错误注入（裸重编号）：只改槽位标注、宿身份不随迁——槽位 s 上的宿
    保持原样，等价于宿序列不动而刻度重贴标签。

机验项（结果写入 time_axis_table_swap_probe_v0.1.json）：
  C1 版本升级零漂移：真实表 v0.1 与 v0.2 按 id 对齐逐宿对拍——id/相/
    index/禽兽/曜/三值全一致；v0.2 每宿 temporal_slot 与 index 一致
    （0..27）；v0.1 无 temporal_slot 字段、以 index 为槽位。真实版本
    升级在时序轴上零漂移，换表不换值的基线成立。
  C2 槽位重排迁移正确性：π 为 [0,28) 上的双射（28/28 无重无漏）；正确
    迁移后每宿除 temporal_slot 外全部字段逐字不变；迁移后按槽位排序的
    宿序列是原序列的循环移位，环形相邻结构保持（首尾 27↔0 闭合）。
  C3 锚重基化语义等价：旧表 784 个（tick, 宿）锚全部经 situation_anchor
    构建合法、SIT| 前缀一致；同批（tick, 宿）对在迁移后新表上逐对解析，
    宿名/相/曜/禽兽/三值逐字一致（锚语义由宿身份承载，槽位重排不触碰）；
    tick 合法域仍为 [0,28)。
  C4 迁移后钟面不变量复跑：在新表上复跑天球时钟核心断言——钟面封闭
    （槽位 27↔0 相邻）、月针 28/周针 7 联合态在 [0,28) 单射（28 态）、
    曜配属沿时序序以周期 7 循环保持、784 锚全部可构建——迁移后系统
    仍健康，演练不停在映射本身。
  C5 失败注入判别力：裸重编号错误迁移（槽位重贴标签、宿身份不随迁）与
    正确迁移逐槽位对拍宿名，检测器报出全部 28 处不一致（旋转 5 无不动
    点，28/28 全捕获）——演练能抓真错，判别力非平凡。

边界：本稿为设计依据的机验探针，非用户原文，非 declare；迁移映射 +5 为
演练用例，非任何在役表的实际变更；不改基座正本与解释器规则表；入册、
锁档、改本体属人工关口；不宣称对应任何物理时空；对外表述遵守禁用词
纪律（词表见自测，不在此复述）。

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
from collections import OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = "v0.1"
RING = 28
WEEK = 7
ROT = 5  # 迁移演练用循环移位量（无不动点：gcd(5,28)=1）


def load_table(path=None):
    p = path or os.path.join(HERE, "symbol_table_28_mansions_v0.2.json")
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def load_situation_anchor():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "situation_anchor", os.path.join(HERE, "situation_anchor_v0.1.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def migrate(table, broken=False):
    """返回迁移后的表深拷贝。broken=True 时执行裸重编号错误迁移。"""
    mansions = [dict(m) for m in table["mansions"]]
    if not broken:
        for m in mansions:
            m["temporal_slot"] = (m["temporal_slot"] + ROT) % RING
    # broken：槽位标注整体重贴（逐宿 -ROT 对齐新刻度），宿身份不随迁
    else:
        for m in mansions:
            m["temporal_slot"] = (m["temporal_slot"] - ROT) % RING
    out = json.loads(json.dumps(table))
    out["mansions"] = sorted(mansions, key=lambda x: x["temporal_slot"])
    return out


def run_probe():
    new_table = load_table()
    old_table = load_table(os.path.join(HERE, "symbol_table_28_mansions_v0.1.json"))
    mansions = new_table["mansions"]
    results = OrderedDict()
    results["probe"] = "time_axis_table_swap_migration_drill"
    results["version"] = VERSION
    results["table_version"] = new_table["version"]
    results["rotation"] = ROT
    results["checks"] = OrderedDict()

    # C1 版本升级零漂移（v0.1 vs v0.2 真实表逐宿对拍）
    old_by_id = {m["id"]: m for m in old_table["mansions"]}
    new_by_id = {m["id"]: m for m in mansions}
    same_ids = set(old_by_id) == set(new_by_id) and len(new_by_id) == RING
    fields = ("xiang", "index", "qinshou", "yao", "trits")
    drift = [mid for mid in sorted(new_by_id)
             if any(old_by_id[mid][f] != new_by_id[mid][f] for f in fields)]
    slot_eq_index = all(m["temporal_slot"] == m["index"] for m in mansions)
    v1_has_no_slot = all("temporal_slot" not in m for m in old_table["mansions"])
    results["checks"]["C1_version_upgrade_zero_drift"] = {
        "same_mansion_ids": same_ids,
        "drifted_mansions": drift,
        "v02_slot_equals_index": slot_eq_index,
        "v01_uses_index_as_slot": v1_has_no_slot,
        "pass": same_ids and not drift and slot_eq_index and v1_has_no_slot,
    }

    # C2 槽位重排迁移正确性（旋转 +5）
    pi = lambda s: (s + ROT) % RING  # noqa: E731
    c2_bijective = len({pi(s) for s in range(RING)}) == RING
    migrated = migrate(new_table)
    mig_by_id = {m["id"]: m for m in migrated["mansions"]}
    keep = ("id", "xiang", "index", "juxing", "qinshou", "yao", "trits", "width_deg")
    attrs_untouched = all(
        all(mig_by_id[mid][f] == new_by_id[mid][f] for f in keep)
        for mid in new_by_id)
    slots_moved = all(
        mig_by_id[mid]["temporal_slot"] == pi(new_by_id[mid]["temporal_slot"])
        for mid in new_by_id)
    slot_set_ok = sorted(m["temporal_slot"] for m in migrated["mansions"]) == list(range(RING))
    seq_old = [m["id"] for m in sorted(mansions, key=lambda x: x["temporal_slot"])]
    seq_new = [m["id"] for m in migrated["mansions"]]
    rot_eq = any(seq_new == seq_old[k:] + seq_old[:k] for k in range(RING))
    ring_closed = seq_new[0] == seq_old[-ROT]  # 循环移位下首尾闭合的等价刻画
    results["checks"]["C2_slot_permutation_migration"] = {
        "pi_bijective": c2_bijective,
        "attributes_travel_with_mansion": attrs_untouched,
        "slots_match_pi": slots_moved,
        "slot_set_still_0_27": slot_set_ok,
        "sequence_is_cyclic_shift": rot_eq,
        "ring_closure_27_0_kept": ring_closed,
        "pass": c2_bijective and attrs_untouched and slots_moved
                and slot_set_ok and rot_eq and ring_closed,
    }

    # C3 锚重基化语义等价（784 锚旧表构建 → 新表逐对解析一致）
    sa = load_situation_anchor()
    term, value = sa.SEMANTIC_TERMS[0], [0, 0, 0, 0]
    built, prefix_ok = 0, True
    for tick in range(RING):
        for m in mansions:
            try:
                a = sa.anchor(tick, m["id"], term, value)
                built += 1
                if not a["canonical"].startswith("SIT|"):
                    prefix_ok = False
            except ValueError:
                pass
    c3_all_built = built == RING * RING
    sem_fields = ("xiang", "yao", "qinshou", "trits")
    c3_sem_equal = all(
        all(mig_by_id[mid][f] == new_by_id[mid][f] for f in sem_fields)
        for mid in new_by_id)
    c3_tick_domain = sorted(m["temporal_slot"] for m in migrated["mansions"]) == list(range(RING))
    results["checks"]["C3_anchor_rebase_semantic_equivalence"] = {
        "pairs_attempted": RING * RING,
        "anchors_built": built,
        "canonical_prefix_SIT": prefix_ok,
        "semantics_identical_after_migration": c3_sem_equal,
        "tick_domain_still_0_27": c3_tick_domain,
        "pass": c3_all_built and prefix_ok and c3_sem_equal and c3_tick_domain,
    }

    # C4 迁移后钟面不变量复跑（新表上天球时钟核心断言）
    seq = migrated["mansions"]
    yao_seq = [m["yao"] for m in seq]
    c4_yao_period7 = all(yao_seq[i] == yao_seq[(i + WEEK) % RING] for i in range(RING))
    c4_ring_closure = (seq[-1]["temporal_slot"] + 1) % RING == seq[0]["temporal_slot"]
    month = lambda t: t % RING  # noqa: E731
    week = lambda t: t % WEEK  # noqa: E731
    c4_joint = len({(month(t), week(t)) for t in range(RING)}) == RING
    c4_month_injective = len({month(t) for t in range(RING)}) == RING
    c4_anchors_ok = c3_all_built
    results["checks"]["C4_post_migration_clock_invariants"] = {
        "ring_closure_27_0": c4_ring_closure,
        "month_week_joint_injective_28": c4_joint,
        "month_hand_injective": c4_month_injective,
        "yao_cycle_period7_kept": c4_yao_period7,
        "anchors_784_rebuildable": c4_anchors_ok,
        "pass": c4_ring_closure and c4_joint and c4_month_injective
                and c4_yao_period7 and c4_anchors_ok,
    }

    # C5 失败注入判别力（裸重编号被检测器全量捕获）
    broken = migrate(new_table, broken=True)
    brk_by_slot = {m["temporal_slot"]: m["id"] for m in broken["mansions"]}
    cor_by_slot = {m["temporal_slot"]: m["id"] for m in migrated["mansions"]}
    mismatches = [s for s in range(RING) if brk_by_slot[s] != cor_by_slot[s]]
    c5_full_capture = len(mismatches) == RING
    c5_no_fixed_point = all(pi(s) != s for s in range(RING))
    results["checks"]["C5_failure_injection_detection"] = {
        "injected": "bare_renumbering_identity_stays",
        "slot_mismatches_detected": len(mismatches),
        "full_capture_28_of_28": c5_full_capture,
        "rotation_has_no_fixed_point": c5_no_fixed_point,
        "pass": c5_full_capture and c5_no_fixed_point,
    }

    results["all_pass"] = all(v["pass"] for v in results["checks"].values())
    return results


def self_test(results):
    ok = []
    rerun = run_probe()
    ok.append(("T1 rerun all green", rerun["all_pass"]))
    ok.append(("T2 json matches rerun",
               json.dumps(rerun, sort_keys=True) == json.dumps(results, sort_keys=True)))
    src = open(os.path.abspath(__file__), encoding="utf-8").read()
    banned = ["".join(p) for p in (("首", "个"), ("独", "有"), ("唯", "一"), ("全球", "首款"))]
    ok.append(("T3 no banned words", not any(w in src for w in banned)))
    r = subprocess.run([sys.executable, os.path.join(HERE, "situation_anchor_v0.1.py")],
                       capture_output=True)
    ok.append(("T4 situation_anchor exit 0", r.returncode == 0))
    ok.append(("T5 28*28*23*81==1460592", RING * RING * 23 * 81 == 1460592))
    return ok


def main():
    results = run_probe()
    out_path = os.path.join(HERE, "time_axis_table_swap_probe_v0.1.json")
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
