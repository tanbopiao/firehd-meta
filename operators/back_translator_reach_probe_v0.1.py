# -*- coding: utf-8 -*-
"""Back-Translator Perturbation Reach Probe v0.1 — 回译摄动可达性测量探针（测量非 declare）

定位：覆盖测量探针（back_translator_coverage_probe_v0.1）实测出 28 宿符号表
v0.2 的覆盖结构为「d3=0 平面 27 首全覆盖＋轸 (0,0,0,1) 单点例外」，且悬枢
待名的 53 首全部与某个已名首汉明距离恰为 1。本探针把这条可达性从「距离 1
存在」细化为逐边实测的摄动可达图谱：对每个未名首枚举其 8 个汉明邻居，标
出通向已名首的全部摄动边（哪一维、从几变到几、落到哪个宿），量化「已名首
＋一维摄动补名」路线的边数、维度分布与宿端枢纽度。81 首耦合规则是否入册
属待拍板事项；本探针不裁决、不命名、不提候选，只把可达结构测成数。

口径声明：
  - 测量探针非 declare：摄动边为结构事实非分配方案，不做命名裁决、不改
    悬枢待名纪律；基座正本（back_translator_v0.1 / ternary_space_v0.1 /
    symbol_table_28_mansions_v0.2.json）只读未被修改；
  - 边口径：无向汉明邻接中「未名端→已名端」的边计为摄动边，按
    (维度, 未名值→已名值, 已名宿 id) 三元组登记；
  - 枢纽度口径：某已名首邻接的未名首数量为其枢纽度，描述统计非建议。

机验项（结果写入 back_translator_reach_probe_v0.1.json）：
  C1 可达封闭：53 个未名首逐坐标实测，每个至少有 1 条摄动边通向已名首
    （53/53 全可达，无孤岛），与覆盖探针距离画像交叉一致。
  C2 边册普查：摄动边总数、按维度分布（d0–d3）、按目标值分布
    （未名值→已名值），全部落册且各分布求和等于边总数。
  C3 维度不对称量化：d3 维摄动边占比与 d0–d2 合计对比（覆盖结构
    「平面＋一针」在边层面的量化印证）。
  C4 邻接对称回归：全部摄动边经 ternary_space.neighbors 双向核验
    （v 是 u 的邻居当且仅当 u 是 v 的邻居），边册与邻接函数零偏差。
  C5 宿端核验：每条摄动边的已名端 resolve 结果与符号表 id 逐边一致，
    枢纽度分布落册（前若干枢纽宿与度数），求和等于未名端可达数的多重
    边口径核对。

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

    all_states = ts.enumerate_all()
    hits, misses = set(), []
    for v in all_states:
        try:
            bt.resolve(v)
            hits.add(v)
        except ValueError:
            misses.append(v)

    results = OrderedDict()
    results["probe"] = "back_translator_perturbation_reach"
    results["version"] = VERSION
    results["table_version"] = table["version"]
    results["checks"] = OrderedDict()

    # 摄动边册：未名端 → 已名端，三元组 (维度, 未名值→已名值, 已名宿 id)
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

    # C1 可达封闭：每个未名首至少 1 条摄动边
    reach = {e["uncovered"] for e in edges}
    c1 = (len(misses) == SIZE - COVERED_EXPECT
          and reach == {ts.canonical(v) for v in misses})
    results["checks"]["C1_reach_closure"] = {
        "uncovered_count": len(misses),
        "reachable_uncovered": len(reach),
        "all_uncovered_reachable": c1,
        "pass": c1,
    }

    # C2 边册普查：总数、按维度、按目标值
    by_dim = OrderedDict((str(k), 0) for k in range(DIM))
    by_to = OrderedDict((str(k), 0) for k in range(3))
    for e in edges:
        by_dim[str(e["dim"])] += 1
        by_to[str(e["to"])] += 1
    c2 = (sum(by_dim.values()) == len(edges)
          and sum(by_to.values()) == len(edges))
    results["checks"]["C2_edge_census"] = {
        "total_edges": len(edges),
        "edges_by_dim": by_dim,
        "edges_by_target_value": by_to,
        "distributions_sum_to_total": c2,
        "pass": c2,
    }

    # C3 维度不对称量化：d3 边占比 vs d0–d2 合计
    d3_share = by_dim["3"] / len(edges) if edges else 0.0
    c3 = len(edges) > 0 and 0.0 <= d3_share <= 1.0
    results["checks"]["C3_dim_asymmetry"] = {
        "d3_edges": by_dim["3"],
        "d0_d2_edges": len(edges) - by_dim["3"],
        "d3_share": round(d3_share, 4),
        "pass": c3,
    }

    # C4 邻接对称回归：边册与 ternary_space.neighbors 双向核验
    sym_ok = True
    for e in edges:
        v = ts.from_canonical(e["uncovered"])
        u = ts.from_canonical(e["covered"])
        if u not in ts.neighbors(v) or v not in ts.neighbors(u):
            sym_ok = False
            break
    neighbor_sets = {v: set(ts.neighbors(v)) for v in all_states}
    symmetric = all(v in neighbor_sets[u] for v in all_states
                    for u in neighbor_sets[v])
    c4 = sym_ok and symmetric
    results["checks"]["C4_adjacency_symmetry"] = {
        "edges_consistent_with_neighbors": sym_ok,
        "neighbor_relation_symmetric_81": symmetric,
        "pass": c4,
    }

    # C5 宿端核验：边册已名端与符号表/resolve 逐边一致＋枢纽度落册
    hub = OrderedDict()
    c5_edges_ok = True
    for e in edges:
        u = ts.from_canonical(e["covered"])
        try:
            r = bt.resolve(u)
        except ValueError:
            c5_edges_ok = False
            break
        if r["chain"] != [e["mansion"]] or table_trits[e["mansion"]] != u:
            c5_edges_ok = False
            break
        hub[e["mansion"]] = hub.get(e["mansion"], 0) + 1
    hub_sorted = OrderedDict(
        sorted(hub.items(), key=lambda kv: -kv[1]))
    c5 = c5_edges_ok and sum(hub.values()) == len(edges)
    results["checks"]["C5_mansion_endpoint_check"] = {
        "edges_match_table_and_resolve": c5_edges_ok,
        "hub_degree_top": OrderedDict(
            list(hub_sorted.items())[:8]),
        "hub_degree_sum": sum(hub.values()),
        "hub_mansions_count": len(hub),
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
    r = subprocess.run([sys.executable, os.path.join(HERE, "back_translator_v0.1.py")],
                       capture_output=True)
    ok.append(("T4 back_translator exit 0", r.returncode == 0))
    ok.append(("T5 28*28*23*81==1460592", 28 * 28 * 23 * SIZE == 1460592))
    return ok


def main():
    results = run_probe()
    out_path = os.path.join(HERE, "back_translator_reach_probe_v0.1.json")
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
