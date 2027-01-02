# -*- coding: utf-8 -*-
"""Back-Translator Adjacency Census Probe v0.1 — 回译邻接图全图分类普查探针（测量非 declare）

定位：摄动边逐边展开全册探针（perturbation_edge_atlas_v0.1）已把「未名端→已名端」
的 60 条摄动边逐边落册；回译摄动可达性测量探针（back_translator_reach_probe_v0.1）
实测 53 个未名首全部可达。本探针把视野扩展到 81 首汉明邻接全图：无向边共
81×8/2 = 324 条，按两端点的已名/未名状态三分——已名-已名、已名-未名、未名-
未名——逐类落册，并给出未名子图连通分量与已名子图度数分布的描述统计。
81 首耦合规则是否入册属待拍板事项；本探针不裁决、不命名、不提候选，只把全图
邻接结构测成数。

口径声明：
  - 测量探针非 declare：边分类为结构事实非分配方案，不做命名裁决、不改
    悬枢待名纪律；基座正本（back_translator_v0.1 / ternary_space_v0.1 /
    symbol_table_28_mansions_v0.2.json）只读未被修改；
  - 边口径：无向汉明邻接边按端点 canonical 串排序去重，每条边计入恰一个
    分类（已名-已名 / 已名-未名 / 未名-未名）；
  - 已名-未名类与可达性探针的摄动边册做逐边交叉回归（同一三元组口径），
    属回归核对非重新裁决；
  - 子图度数为描述统计非建议。

机验项（结果写入 adjacency_census_probe_v0.1.json）：
  C1 边总数守恒：全图无向边枚举去重后恰为 324 = 81×8/2，与逐点邻接表
    计数口径一致。
  C2 三分类完备：三类边数求和 = 324；已名-未名边集与按可达性探针同口径
    重算的摄动边三元组逐边一致（60 条），且与在案可达性探针 JSON 的边总数
    回归吻合。
  C3 层组合分布：每条边按两端 d3 层组合（无序对）落册，六种组合计数
    求和 = 324。
  C4 未名子图结构：53 节点未名子图的连通分量数量与分量大小落册，分量内
    边数求和 = 未名-未名类边数（守恒）。
  C5 已名子图度数：28 宿在已名-已名子图内的度数分布落册，度数求和 =
    2 × 已名-已名边数（握手守恒），轸宿度数单列描述。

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
TOTAL_EDGES_EXPECT = SIZE * 8 // 2
REACH_JSON = "back_translator_reach_probe_v0.1.json"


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
    named, unnamed = set(), []
    for v in all_states:
        try:
            bt.resolve(v)
            named.add(v)
        except ValueError:
            unnamed.append(v)

    results = OrderedDict()
    results["probe"] = "back_translator_adjacency_census"
    results["version"] = VERSION
    results["table_version"] = table["version"]
    results["checks"] = OrderedDict()

    # 全图无向边枚举：按端点 canonical 串排序去重
    edges = set()
    adj_count = 0
    for v in all_states:
        for u in ts.neighbors(v):
            adj_count += 1
            a, b = sorted((ts.canonical(v), ts.canonical(u)))
            edges.add((a, b))
    c1 = (len(edges) == TOTAL_EDGES_EXPECT and adj_count == SIZE * 8)
    results["checks"]["C1_edge_total"] = {
        "undirected_edges": len(edges),
        "expected_total": TOTAL_EDGES_EXPECT,
        "directed_neighbor_count": adj_count,
        "total_conserved": c1,
        "pass": c1,
    }

    # 三分类：已名-已名 / 已名-未名 / 未名-未名
    named_canon = {ts.canonical(v) for v in named}
    nn_edges, nu_edges, uu_edges = [], [], []
    for a, b in sorted(edges):
        if a in named_canon and b in named_canon:
            nn_edges.append((a, b))
        elif a in named_canon or b in named_canon:
            nu_edges.append((a, b))
        else:
            uu_edges.append((a, b))

    # 与可达性探针同口径重算摄动边三元组（未名端→已名端）
    reach_triples = []
    for v in unnamed:
        for pos in range(DIM):
            for d in range(3):
                if d == v[pos]:
                    continue
                u = v[:pos] + (d,) + v[pos + 1:]
                if u in named:
                    reach_triples.append((
                        ts.canonical(v), pos, v[pos], d, ts.canonical(u)))
    reach_triples.sort()
    nu_triples = []
    for a, b in nu_edges:
        va, vb = ts.from_canonical(a), ts.from_canonical(b)
        unc, cov = (a, b) if a not in named_canon else (b, a)
        vu, vc = (va, vb) if a not in named_canon else (vb, va)
        pos = next(i for i in range(DIM) if vu[i] != vc[i])
        nu_triples.append((unc, pos, vu[pos], vc[pos], cov))
    nu_triples.sort()
    with open(os.path.join(HERE, REACH_JSON), encoding="utf-8") as f:
        reach_json = json.load(f)
    reach_total = reach_json["checks"]["C2_edge_census"]["total_edges"]
    c2 = (len(nn_edges) + len(nu_edges) + len(uu_edges) == len(edges)
          and nu_triples == reach_triples
          and len(nu_edges) == reach_total == 60)
    results["checks"]["C2_class_partition"] = {
        "named_named": len(nn_edges),
        "named_unnamed": len(nu_edges),
        "unnamed_unnamed": len(uu_edges),
        "classes_sum_to_total": len(nn_edges) + len(nu_edges) + len(uu_edges),
        "reach_regression_triples_match": nu_triples == reach_triples,
        "reach_json_total_edges": reach_total,
        "pass": c2,
    }

    # C3 按 d3 层组合（无序对）分布
    layer_combo = OrderedDict()
    for a, b in sorted(edges):
        da = ts.from_canonical(a)[DIM - 1]
        db = ts.from_canonical(b)[DIM - 1]
        key = "d%d-d%d" % tuple(sorted((da, db)))
        layer_combo[key] = layer_combo.get(key, 0) + 1
    layer_combo = OrderedDict(sorted(layer_combo.items()))
    c3 = sum(layer_combo.values()) == len(edges)
    results["checks"]["C3_layer_combo"] = {
        "edges_by_layer_combo": layer_combo,
        "distributions_sum_to_total": sum(layer_combo.values()),
        "pass": c3,
    }

    # C4 未名子图连通分量（BFS）与分量内边数守恒
    unnamed_canon = {ts.canonical(v) for v in unnamed}
    uu_set = set(uu_edges)
    adj_unnamed = {u: set() for u in unnamed_canon}
    for a, b in uu_edges:
        adj_unnamed[a].add(b)
        adj_unnamed[b].add(a)
    seen, components = set(), []
    for s in sorted(unnamed_canon):
        if s in seen:
            continue
        stack, comp = [s], set()
        while stack:
            x = stack.pop()
            if x in comp:
                continue
            comp.add(x)
            stack.extend(adj_unnamed[x] - comp)
        seen |= comp
        internal = sum(1 for a, b in uu_edges if a in comp and b in comp)
        components.append({"size": len(comp), "internal_edges": internal})
    components.sort(key=lambda c: (-c["size"],))
    c4 = (sum(c["size"] for c in components) == len(unnamed_canon)
          and sum(c["internal_edges"] for c in components) == len(uu_edges))
    results["checks"]["C4_unnamed_subgraph"] = {
        "unnamed_nodes": len(unnamed_canon),
        "component_count": len(components),
        "components": components,
        "internal_edges_sum": sum(c["internal_edges"] for c in components),
        "unnamed_unnamed_edges": len(uu_edges),
        "edge_conservation": sum(c["internal_edges"] for c in components)
                            == len(uu_edges),
        "pass": c4,
    }

    # C5 已名子图度数分布（握手守恒）
    degree = {m: 0 for m in named_canon}
    for a, b in nn_edges:
        degree[a] += 1
        degree[b] += 1
    zhen_trits = table_trits["轸"]
    zhen_canon = ts.canonical(zhen_trits)
    degree_sorted = OrderedDict(
        sorted(degree.items(), key=lambda kv: (-kv[1], kv[0])))
    c5 = (sum(degree.values()) == 2 * len(nn_edges)
          and all(dg >= 0 for dg in degree.values()))
    results["checks"]["C5_named_subgraph_degree"] = {
        "named_nodes": len(named_canon),
        "named_named_edges": len(nn_edges),
        "degree_sum": sum(degree.values()),
        "handshake_sum_equals_2e": sum(degree.values()) == 2 * len(nn_edges),
        "degree_distribution": OrderedDict(
            (k, v) for k, v in sorted(
                OrderedDict(
                    (str(dg), list(degree.values()).count(dg))
                    for dg in sorted(set(degree.values()))).items())),
        "degree_by_mansion_top": OrderedDict(
            list(degree_sorted.items())[:8]),
        "zhen_degree": degree[zhen_canon],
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
    out_path = os.path.join(HERE, "adjacency_census_probe_v0.1.json")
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
