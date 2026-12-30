# -*- coding: utf-8 -*-
"""Back-Translator Coverage Probe v0.1 — 回译分解器悬枢覆盖测量探针（测量非 declare）

定位：回译分解器（back_translator_v0.1）在 28 宿符号表 v0.2 上覆盖 28/81，
其余 53 首未覆盖一律 fail-closed（不临场造名），即「悬枢待名」。81 首耦合
规则是否入册属待拍板事项；本探针不裁决、不命名，只把 81 首全空间的覆盖
现状逐坐标实测成数：28 命中、53 fail-closed 零泄漏、未覆盖坐标的结构画像
（逐维分布与到已名坐标的汉明距离画像），为耦合规则拍板提供可复现的测量
底座。

口径声明：
  - 测量探针非 declare：不做命名裁决、不改悬枢待名纪律、不提任何
    耦合规则候选；基座正本（back_translator_v0.1 / ternary_space_v0.1 /
    symbol_table_28_mansions_v0.2.json）只读未被修改；
  - 覆盖口径：resolve 命中即覆盖、ValueError 即未覆盖，二分穷尽 81 首；
  - 画像口径：逐维 0/1/2 计数、到已名坐标最小汉明距离分布，均为描述
    统计，不构成任何分配建议。

机验项（结果写入 back_translator_coverage_probe_v0.1.json）：
  C1 全空间二分：81 首逐坐标 resolve 实测——恰 28 命中、53 ValueError
    fail-closed，命中集合与符号表坐标集逐点一致，零泄漏零误伤。
  C2 逐宿对拍：28 个命中坐标的回译链与符号表 id 逐宿一致，规范句
    「结果为X」与链一致，canonical 往返恒等。
  C3 未覆盖画像：53 首逐维 0/1/2 计数分布、到已名坐标最小汉明距离
    分布（距离 1..4 计数），并给出逐维对照（已名 28 vs 未名 53）。
  C4 ternary_space 不变量回归：81 首 canonical/from_canonical/index/
    from_index 往返恒等；未覆盖坐标经 resolve_canonical 同样 fail-closed。
  C5 覆盖率恒等式：covered + uncovered == 81，且与 coverage() 返回
    逐项一致（28 + 53 = 81）。

边界：本件为测量探针，非用户原文，非 declare；不宣称对应任何物理时空；
对外表述遵守禁用词纪律（词表见自测，不在此复述）。

自测五组：
  T1 探针全项重跑断言（C1–C5 全绿）
  T2 结果 JSON 与重跑数字一致
  T3 禁用词与边界措辞扫描
  T4 ternary_space 回归（exit 0）
  T5 规模恒等式（28×28×23×81 = 1,460,592）
"""

import hashlib
import importlib.util
import json
import os
import subprocess
import sys
from collections import OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = "v0.1"
DIM = 4
SIZE = 81
COVERED_EXPECT = 28


def load_back_translator():
    spec = importlib.util.spec_from_file_location(
        "back_translator", os.path.join(HERE, "back_translator_v0.1.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_ternary_space():
    spec = importlib.util.spec_from_file_location(
        "ternary_space", os.path.join(HERE, "ternary_space_v0.1.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_probe():
    bt = load_back_translator()
    ts = load_ternary_space()
    with open(os.path.join(HERE, "symbol_table_28_mansions_v0.2.json"),
              encoding="utf-8") as f:
        table = json.load(f)
    table_trits = {m["id"]: tuple(m["trits"]) for m in table["mansions"]}

    results = OrderedDict()
    results["probe"] = "back_translator_coverage_measurement"
    results["version"] = VERSION
    results["table_version"] = table["version"]
    results["checks"] = OrderedDict()

    all_states = ts.enumerate_all()
    hits, misses = {}, []
    for v in all_states:
        try:
            hits[v] = bt.resolve(v)
        except ValueError:
            misses.append(v)

    # C1 全空间二分：28 命中 + 53 fail-closed，零泄漏零误伤
    table_coord_set = set(table_trits.values())
    hit_set = set(hits)
    c1 = (len(all_states) == SIZE
          and len(hits) == COVERED_EXPECT
          and len(misses) == SIZE - COVERED_EXPECT
          and hit_set == table_coord_set
          and len(hit_set | set(misses)) == SIZE)
    results["checks"]["C1_full_space_binary_split"] = {
        "enumerated": len(all_states),
        "resolved_hits": len(hits),
        "fail_closed_misses": len(misses),
        "hit_set_equals_table_coords": hit_set == table_coord_set,
        "no_leak_no_false_reject": c1,
        "pass": c1,
    }

    # C2 逐宿对拍：回译链/规范句/canonical 往返与符号表一致
    c2_chain_ok, c2_sentence_ok, c2_roundtrip_ok = True, True, True
    for v, r in hits.items():
        expected_id = next(mid for mid, tv in table_trits.items() if tv == v)
        if r["chain"] != [expected_id]:
            c2_chain_ok = False
        if r["sentence"] != "结果为" + expected_id:
            c2_sentence_ok = False
        if bt.resolve_canonical(r["canonical"]) != r:
            c2_roundtrip_ok = False
    c2 = c2_chain_ok and c2_sentence_ok and c2_roundtrip_ok
    results["checks"]["C2_per_mansion_crosscheck"] = {
        "chain_matches_table_id": c2_chain_ok,
        "sentence_format_ok": c2_sentence_ok,
        "canonical_roundtrip_identity": c2_roundtrip_ok,
        "pass": c2,
    }

    # C3 未覆盖画像：逐维分布 + 到已名坐标最小汉明距离分布
    def dim_profile(coords):
        prof = {d: {str(x): 0 for x in range(3)} for d in range(DIM)}
        for v in coords:
            for d in range(DIM):
                prof[d][str(v[d])] += 1
        return prof

    covered_coords = sorted(hit_set)
    uncovered_coords = sorted(misses)
    min_dist = {}
    for v in uncovered_coords:
        min_dist[ts.canonical(v)] = min(ts.hamming(v, c) for c in covered_coords)
    dist_hist = OrderedDict(
        (str(k), sum(1 for d in min_dist.values() if d == k)) for k in range(1, DIM + 1))
    c3 = (sum(dist_hist.values()) == len(uncovered_coords)
          and all(1 <= d <= DIM for d in min_dist.values()))
    results["checks"]["C3_uncovered_profile"] = {
        "uncovered_count": len(uncovered_coords),
        "covered_dim_profile": dim_profile(covered_coords),
        "uncovered_dim_profile": dim_profile(uncovered_coords),
        "min_hamming_to_covered_hist": dist_hist,
        "uncovered_canonical_list": [ts.canonical(v) for v in uncovered_coords],
        "hist_sums_to_uncovered": c3,
        "pass": c3,
    }

    # C4 ternary_space 不变量回归 + 未覆盖 canonical 亦 fail-closed
    inv_ok = all(
        ts.from_canonical(ts.canonical(v)) == v
        and ts.from_index(ts.index(v)) == v
        and ts.index(ts.from_index(ts.index(v))) == ts.index(v)
        for v in all_states)
    uncovered_fc_ok = True
    for v in misses:
        try:
            bt.resolve_canonical(ts.canonical(v))
        except ValueError:
            pass
        else:
            uncovered_fc_ok = False
    c4 = inv_ok and uncovered_fc_ok
    results["checks"]["C4_ternary_space_invariants"] = {
        "canonical_index_roundtrip_81": inv_ok,
        "uncovered_canonical_fail_closed": uncovered_fc_ok,
        "pass": c4,
    }

    # C5 覆盖率恒等式：covered + uncovered == 81 且与 coverage() 一致
    cov = bt.coverage()
    c5 = (cov["covered"] + cov["uncovered"] == cov["total"] == SIZE
          and cov["covered"] == len(hits)
          and cov["uncovered"] == len(misses))
    results["checks"]["C5_coverage_identity"] = {
        "coverage_report": cov,
        "covered_plus_uncovered_eq_total": c5,
        "pass": c5,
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
    r = subprocess.run([sys.executable, os.path.join(HERE, "ternary_space_v0.1.py")],
                       capture_output=True)
    ok.append(("T4 ternary_space exit 0", r.returncode == 0))
    ok.append(("T5 28*28*23*81==1460592", 28 * 28 * 23 * SIZE == 1460592))
    return ok


def main():
    results = run_probe()
    out_path = os.path.join(HERE, "back_translator_coverage_probe_v0.1.json")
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
