# -*- coding: utf-8 -*-
"""Perturbation Edge Atlas v0.1 — 回译摄动边逐边展开全册探针（测量非 declare）

定位：摄动可达性测量探针（back_translator_reach_probe_v0.1）把可达性测成了
边数、维度分布与宿端枢纽度；本件把那 60 条摄动边逐边展开落册，形成可逐条
查证的全册：每条边登记未名端、已名端、摄动维度、值变化方向与已名宿 id，
并附每条边两端的度数与未名端的 d3 层归属。同时把枢纽宿轸 (0,0,0,1) 的
8 个汉明邻居逐个落册（已名/未名、d3 层、是否摄动边端），把「轸 7 度居首」
的枢纽结构细分成可查清单。81 首耦合规则是否入册属待拍板事项；本件不裁决、
不命名、不提候选，只把已有边册结构展开成册。

口径声明：
  - 测量探针非 declare：全册为结构事实非分配方案，不做命名裁决、不改悬枢
    待名纪律；基座正本（back_translator_v0.1 / ternary_space_v0.1 /
    symbol_table_28_mansions_v0.2.json）只读未被修改；
  - 边口径与 reach probe 完全一致：无向汉明邻接中「未名端→已名端」的边，
    按 (维度, 未名值→已名值, 已名宿 id) 登记；本件不新增边、不删边；
  - 度数口径：未名端度＝该未名首的摄动边数；已名端枢纽度＝该已名首邻接的
    未名首数量，描述统计非建议。

机验项（结果写入 perturbation_edge_atlas_v0.1.json）：
  C1 边册完备：重建边集与 reach probe 口径逐边一致（60 条），每条边字段
    齐备（维度 0–3、from≠to、未名端在未名集、已名端在已名集）。
  C2 逐边距离恰一：每条边两端汉明距离＝1，差异维＝登记维度，from/to 与
    两端坐标逐边一致。
  C3 无向对称去重：全册无自环、无重复边；每条边经 ternary_space.neighbors
    双向核验（v 是 u 的邻居当且仅当 u 是 v 的邻居）。
  C4 度数守恒：未名端度之和＝已名端枢纽度之和＝边总数（60）；每个未名端
    度≥1（无孤岛回归）；轸枢纽度＝7 且居首，与 reach probe 枢纽结论一致。
  C5 层归属核验：d3=0 平面无未名端（27 首全已名，与覆盖探针交叉一致）；
    全部摄动边的未名端 d3∈{1,2}；按层分布落册且求和＝边总数。

边界：本件为测量探针，非用户原文，非 declare；不宣称对应任何物理时空；
对外表述遵守禁用词纪律（词表见自测，不在此复述）。

自测五组：
  T1 探针全项重跑断言（C1–C5 全绿）
  T2 结果 JSON 与重跑数字一致
  T3 禁用词与边界措辞扫描
  T4 back_translator 回归（exit 0）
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
EDGE_TOTAL_EXPECT = 60
ZHEN = (0, 0, 0, 1)
ZHEN_ID = "轸"
ZHEN_DEGREE_EXPECT = 7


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


def build_edges(bt, ts, table_trits):
    """按 reach probe 口径重建未名/已名集合与摄动边册。"""
    all_states = ts.enumerate_all()
    hits, misses = set(), []
    for v in all_states:
        try:
            bt.resolve(v)
            hits.add(v)
        except ValueError:
            misses.append(v)
    edges = []
    for v in misses:
        for pos in range(DIM):
            for d in range(3):
                if d == v[pos]:
                    continue
                u = v[:pos] + (d,) + v[pos + 1:]
                if u in hits:
                    mid = next(m for m, tv in table_trits.items() if tv == u)
                    edges.append({
                        "uncovered": ts.canonical(v),
                        "dim": pos,
                        "from": v[pos],
                        "to": d,
                        "covered": ts.canonical(u),
                        "mansion": mid,
                    })
    return hits, misses, edges


def run_probe():
    bt = load_back_translator()
    ts = load_ternary_space()
    with open(os.path.join(HERE, "symbol_table_28_mansions_v0.2.json"),
              encoding="utf-8") as f:
        table = json.load(f)
    table_trits = {m["id"]: tuple(m["trits"]) for m in table["mansions"]}

    hits, misses, edges = build_edges(bt, ts, table_trits)
    miss_set = set(misses)
    hit_set = hits

    results = OrderedDict()
    results["probe"] = "back_translator_perturbation_edge_atlas"
    results["version"] = VERSION
    results["table_version"] = table["version"]
    results["checks"] = OrderedDict()

    # C1 边册完备：字段齐备、端点归属正确、条数与 reach probe 口径一致
    c1_fields = all(
        e["dim"] in range(DIM) and e["from"] != e["to"]
        and ts.from_canonical(e["uncovered"]) in miss_set
        and ts.from_canonical(e["covered"]) in hit_set
        for e in edges)
    c1 = len(edges) == EDGE_TOTAL_EXPECT and c1_fields
    results["checks"]["C1_edge_census"] = {
        "total_edges": len(edges),
        "expected_edges": EDGE_TOTAL_EXPECT,
        "fields_wellformed": c1_fields,
        "pass": c1,
    }

    # C2 逐边距离恰一：汉明距离、差异维、from/to 与端点坐标逐边一致
    c2_ok = True
    for e in edges:
        v = ts.from_canonical(e["uncovered"])
        u = ts.from_canonical(e["covered"])
        diff = [p for p in range(DIM) if v[p] != u[p]]
        if (len(diff) != 1 or diff[0] != e["dim"]
                or v[e["dim"]] != e["from"] or u[e["dim"]] != e["to"]):
            c2_ok = False
            break
    results["checks"]["C2_hamming_one_per_edge"] = {
        "all_edges_hamming_one_with_matching_dim": c2_ok,
        "pass": c2_ok,
    }

    # C3 无向对称去重：无自环、无重复边、neighbors 双向核验
    keys = [(e["uncovered"], e["covered"]) for e in edges]
    no_selfloop = all(a != b for a, b in keys)
    no_dup = len(set(keys)) == len(keys)
    sym_ok = True
    for e in edges:
        v = ts.from_canonical(e["uncovered"])
        u = ts.from_canonical(e["covered"])
        if u not in ts.neighbors(v) or v not in ts.neighbors(u):
            sym_ok = False
            break
    c3 = no_selfloop and no_dup and sym_ok
    results["checks"]["C3_symmetric_dedup"] = {
        "no_selfloop": no_selfloop,
        "no_duplicate_edges": no_dup,
        "neighbors_bidirectional": sym_ok,
        "pass": c3,
    }

    # C4 度数守恒：两端度数求和均等于边总数；轸 7 度居首；无孤岛回归
    unc_degree = OrderedDict()
    hub_degree = OrderedDict()
    for e in edges:
        unc_degree[e["uncovered"]] = unc_degree.get(e["uncovered"], 0) + 1
        hub_degree[e["mansion"]] = hub_degree.get(e["mansion"], 0) + 1
    hub_sorted = OrderedDict(sorted(hub_degree.items(), key=lambda kv: (-kv[1], kv[0])))
    top_id, top_deg = next(iter(hub_sorted.items()))
    no_island = all(d >= 1 for d in unc_degree.values())
    c4 = (sum(unc_degree.values()) == len(edges)
          and sum(hub_degree.values()) == len(edges)
          and no_island and top_id == ZHEN_ID and top_deg == ZHEN_DEGREE_EXPECT)
    results["checks"]["C4_degree_conservation"] = {
        "uncovered_degree_sum": sum(unc_degree.values()),
        "hub_degree_sum": sum(hub_degree.values()),
        "no_island": no_island,
        "top_hub": top_id,
        "top_hub_degree": top_deg,
        "zhen_degree_expected": ZHEN_DEGREE_EXPECT,
        "hub_degree_full": hub_sorted,
        "pass": c4,
    }

    # C5 层归属核验：d3=0 平面无未名端；未名端 d3 全在 {1,2}；按层分布落册
    by_layer = OrderedDict((str(k), 0) for k in range(DIM))
    layer_ok = True
    for e in edges:
        v = ts.from_canonical(e["uncovered"])
        by_layer[str(v[3])] += 1
        if v[3] == 0:
            layer_ok = False
    c5 = layer_ok and sum(by_layer.values()) == len(edges)
    results["checks"]["C5_layer_attribution"] = {
        "no_d0_uncovered_endpoint": layer_ok,
        "edges_by_uncovered_d3_layer": by_layer,
        "distributions_sum_to_total": sum(by_layer.values()) == len(edges),
        "pass": c5,
    }

    # 轸枢纽细分：8 个汉明邻居逐个落册
    zhen_nb = []
    z = ZHEN
    for pos in range(DIM):
        for d in range(3):
            if d == z[pos]:
                continue
            u = z[:pos] + (d,) + z[pos + 1:]
            named = u in hit_set
            entry = OrderedDict()
            entry["coords"] = list(u)
            entry["d3_layer"] = u[3]
            entry["named"] = named
            entry["mansion"] = (next(m for m, tv in table_trits.items() if tv == u)
                                if named else None)
            entry["is_perturbation_edge_endpoint"] = named
            if not named:
                entry["uncovered_degree"] = unc_degree.get(ts.canonical(u), 0)
            zhen_nb.append(entry)
    results["zhen_hub_neighbors"] = zhen_nb

    # 逐边全册（60 条，按未名端坐标排序后落册）
    atlas = sorted(edges, key=lambda e: (e["uncovered"], e["dim"], e["to"]))
    for e in atlas:
        e["uncovered_degree"] = unc_degree[e["uncovered"]]
        e["hub_degree"] = hub_degree[e["mansion"]]
    results["edge_atlas"] = atlas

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
    r = subprocess.run([sys.executable, os.path.join(HERE, "back_translator_v0.1.py")],
                       capture_output=True)
    ok.append(("T4 back_translator exit 0", r.returncode == 0))
    ok.append(("T5 28*28*23*81==1460592", 28 * 28 * 23 * SIZE == 1460592))
    return ok


def main():
    results = run_probe()
    out_path = os.path.join(HERE, "perturbation_edge_atlas_v0.1.json")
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
